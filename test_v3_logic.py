"""No API calls. Run in project root: python -m unittest test_v3_logic -v"""
import json
import unittest
from unittest.mock import patch
from starter import reflexion_graph_v3 as rg
from starter.selftest_runner import validate_case, run_self_tests

SPEC = 'Return a Decimal with exactly two decimal places. Round halves up.'
CASE = {'id':'rounding','args':[{'$type':'Decimal','value':'0.50'}],'kwargs':{},'expected':{'$type':'Decimal','value':'0.02'},'decimal_places':2,'rule_quote':'Round halves up.','reason':'0.50 times 0.03 is 0.015; rounds to 0.02.'}
GOOD = 'from decimal import Decimal, ROUND_HALF_UP\ndef fee(amount): return (amount * Decimal("0.03")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)'
BAD = 'from decimal import Decimal\ndef fee(amount): return Decimal("0.01")'
DECISION = {'decisions':[{'id':'rounding','accept':True,'rule_quote':'Round halves up.','reason':'0.015 rounds to 0.02.'}]}

class TestSelfRunner(unittest.TestCase):
    def test_correct(self):
        validate_case(CASE, SPEC)
        self.assertTrue(run_self_tests('mock','fee',GOOD,[CASE])['all_passed'])
    def test_wrong(self):
        self.assertFalse(run_self_tests('mock','fee',BAD,[CASE])['all_passed'])
    def test_scale(self):
        code = 'from decimal import Decimal\ndef fee(amount): return Decimal("0.020")'
        self.assertFalse(run_self_tests('mock','fee',code,[CASE])['all_passed'])
    def test_reject_unsupported_quote(self):
        with self.assertRaises(ValueError):
            validate_case(dict(CASE, rule_quote='invented rule'), SPEC)
    def test_empty(self):
        self.assertEqual(run_self_tests('mock','fee',GOOD,[])['status'],'no_accepted_tests')
    def test_timeout(self):
        result = run_self_tests('mock','fee','def fee(x):\n    while True: pass',[CASE],timeout=0.3)
        self.assertFalse(result['all_passed'])
        self.assertIn('Timed out',result['failures'][0]['message'])

class TestGraph(unittest.TestCase):
    def state(self):
        return {'task_id':'mock','spec':SPEC,'code':'','test_report':{},'lessons':[],'attempts':[],'llm_calls':0,'proposed_tests':[],'accepted_tests':[],'test_decisions':[]}
    def test_retry_after_visible_pass(self):
        visible = {'passed':3,'total':3,'all_passed':True,'error':None,'failures':[]}
        with patch.object(rg,'TASKS',{'mock':{'func':'fee'}}), patch.object(rg,'run_tests',return_value=visible) as official, patch.object(rg,'extract_code',side_effect=lambda x:x), patch.object(rg,'ask_llm',side_effect=[json.dumps({'tests':[CASE]}),json.dumps(DECISION),BAD,'Round halves up.',GOOD]):
            final = rg.build_graph().invoke(self.state())
        self.assertEqual(final['llm_calls'],5)
        self.assertEqual(len(final['attempts']),2)
        self.assertEqual(len(final['lessons']),1)
        self.assertEqual(rg.stop_reason(final),'all_visible_and_self_passed')
        self.assertEqual(rg.make_trace(final)['selected_attempt'],2)
        self.assertTrue(all(c.kwargs['suite']=='visible' for c in official.call_args_list))
    def test_invalid_validator_output_rejects_case(self):
        state = self.state()
        state['proposed_tests']=[CASE]
        with patch.object(rg,'ask_llm',return_value='not JSON'):
            self.assertEqual(rg.validate_tests(state)['accepted_tests'],[])
    def test_visible_priority(self):
        a={'n':1,'all_passed':True,'error':None,'passed':3,'self_passed':0}
        b={'n':2,'all_passed':False,'error':None,'passed':2,'self_passed':6}
        self.assertEqual(rg.best_attempt([a,b])['n'],1)

if __name__ == '__main__':
    unittest.main()
