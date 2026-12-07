"""Read-only replay of archived RuleSmith evidence. No model or generated code execution."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def load(relative):
    with (ROOT / relative).open(encoding='utf-8-sig') as file:
        return json.load(file)


def score(run, approach):
    return load(f'submission/results/run{run}_{approach}_check.json')


def repair():
    t = load('submission/traces/run3_RS-10.json')
    print('ARCHIVED TRACE REPLAY | Run 3 |', t['task_id'])
    print('Model:', t['model'])
    print('Accepted self-tests:', len(t['accepted_tests']))
    for a in t['attempts']:
        print(f"\nATTEMPT {a['n']}")
        if a['error']:
            print('Load/execution error:', a['error'].strip().splitlines()[-1])
        print('Visible:', f"{a['passed']}/{a['total']}" if a['total'] is not None else f"{a['passed']} passed (suite did not complete)")
        print('Self-tests:', f"{a['self_passed']}/{a['self_total']}")
        i = a['n'] - 1
        if i < len(t['lessons']):
            lesson = t['lessons'][i]
            # Present the final reusable-lesson section, not the lengthy code suggestion.
            heading = '### Reusable Lesson'
            excerpt = lesson.rsplit(heading, 1)[-1].strip() if heading in lesson else lesson
            print('\nREFLECTION (archived excerpt):\n', excerpt.replace('**', ''), sep='')
    print('\nSelected attempt:', t['selected_attempt'])
    print('Stop reason:', t['stop_reason'])
    print('Logical LLM calls:', t['llm_calls'])
    s = next(x for x in score(3, 'reflexion')['tasks'] if x['task_id'] == t['task_id'])
    print(f"External check score (after generation): {s['passed']}/{s['total']}")


def results():
    print('ARCHIVED CHECK SCORES | Three repetitions of the same 20 tasks')
    print(f"{'Run':<6}{'One-shot':>12}{'Reflexion':>12}{'Gain (pp)':>12}")
    a_total = b_total = total = 0
    for run in range(1, 4):
        a, b = score(run, 'oneshot'), score(run, 'reflexion')
        if a['total'] != 20 or b['total'] != 20:
            raise ValueError(f'Unexpected task count in run {run}')
        a_pct, b_pct = 100*a['solved']/a['total'], 100*b['solved']/b['total']
        print(f'{run:<6}{a_pct:>11.1f}%{b_pct:>11.1f}%{b_pct-a_pct:>+12.1f}')
        a_total += a['solved']; b_total += b['solved']; total += a['total']
    print(f"{'Mean':<6}{100*a_total/total:>11.2f}%{100*b_total/total:>11.2f}%{100*(b_total-a_total)/total:>+12.2f}")
    print(f'Passed task executions: {a_total}/{total} vs {b_total}/{total}')
    print(f'Failed task executions: {total-a_total} vs {total-b_total}')
    print('No LLM calls made by this replay.')


def limitations():
    t = load('submission/traces/run1_RS-09.json')
    print('ARCHIVED TRACE REPLAY | Run 1 |', t['task_id'])
    print('Schema-valid proposed tests:', len(t['proposed_tests']))
    print('Accepted tests:', len(t['accepted_tests']))
    print('Rejection reasons:')
    for reason in sorted({str(d.get('reason')) for d in t['test_decisions']}):
        print(' -', reason)
    print('Stop reason:', t['stop_reason'])
    print('External check scores:')
    for run in range(1, 4):
        s = next(x for x in score(run, 'reflexion')['tasks'] if x['task_id'] == t['task_id'])
        print(f" Run {run}: {s['passed']}/{s['total']}")
    print('Exact cause of the check failure is not established by this trace.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('view', choices=['repair', 'results', 'limitations'])
    args = parser.parse_args()
    {'repair': repair, 'results': results, 'limitations': limitations}[args.view]()
