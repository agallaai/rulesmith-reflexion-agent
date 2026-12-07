\# RuleSmith V3 — Experiment Configuration



\## Model and Framework



| Parameter | Configuration |

|---|---|

| LLM | gpt-4o-mini |

| Agent framework | LangGraph |

| API interface | OpenAI Chat Completions |

| Programming language | Python |

| Execution environment | Windows |

| Benchmark | RuleSmith banking business rules |



\## Agent Configuration



| Parameter | Value |

|---|---|

| Number of banking tasks | 20 |

| Experiment repetitions | 3 |

| Maximum generation attempts per task | 4 |

| Maximum logical LLM calls per task | 9 |

| Maximum proposed self-tests | 6 |

| Self-test response format | JSON |

| Reflection memory | Append-based state |

| Test validation | Schema, specification references and LLM review |

| Candidate selection | Best-so-far selection prioritizing visible tests |

| Cross-task lesson sharing | Disabled |



\## Evaluation Configuration



The agent uses official visible tests and accepted self-generated tests during its learning and repair workflow.



The check-test suite is used for external benchmark evaluation and is not supplied as feedback to the agent.



\## Experimental Results



| Run | One-shot | Reflexion V3 | V3 LLM calls |

|---|---:|---:|---:|

| Run 1 | 14/20 | 19/20 | 144 |

| Run 2 | 12/20 | 15/20 | 129 |

| Run 3 | 12/20 | 18/20 | 140 |

| Average accuracy | 63.33% | 86.67% | 137.67 per run |



\## Configuration Preservation



The submission includes the current source code, SHA-256 source fingerprints, Python version, installed package versions, operating system information and model configuration.



Original execution traces and scoring results were retained from the three experiment runs.



The configuration snapshot was captured retrospectively after the experiments. Historical configuration equivalence cannot be independently established unless contemporaneous snapshots or version-control records are available.



LLM responses are probabilistic; identical configuration settings do not guarantee identical results in future executions.

