# Claude Code — hands-on assignment exercises

These activities are to be performed by the learner. This guide is not evidence that they have already been completed. Do not rerun or modify the three frozen benchmark experiments.

## 1. Start a protected development session

From PowerShell in your project root, check installation:

```powershell
claude --version
```

If not installed, use the official [Claude Code setup guide](https://code.claude.com/docs/en/overview). Windows users can install with `winget install Anthropic.ClaudeCode` if WinGet is available. Open a new terminal afterward if necessary and authenticate using your own authorized account. Claude Code access/billing is separate from the RuleSmith OpenAI API key.

Copy `CLAUDE.md` into the repository root before starting Claude. Prefer a separate practice workspace containing only the allowed source and public task materials: exclude `eval/check/`, `_private/`, historical score files, secrets and original experiment outputs. Do not give the coding assistant access to hidden evaluations. In that workspace start:

```powershell
claude
```

In the interactive session use `/plan` (or select Plan mode in the UI), then ask:

> Read CLAUDE.md and the permitted agent source only. Explain RuleSmith's purpose, the five graph nodes, what is appended to state, and the evaluation boundary. Do not edit or execute any files. Do not access check/private material.

Check that the plan respects the boundary. Do not approve unsafe requests or bypass permissions.

## 2. Plan each of the three core nodes separately

For each exercise, start with Plan mode. Have Claude explain the requirements and review your own implementation; write the nodes yourself in a disposable practice file. Use mocked API calls to avoid extra OpenAI usage.

| Exercise | Prompt to give Claude Code | What you should implement/explain |
|---|---|---|
| Generate | “Plan a minimal generate node using a mock LLM. Explain state inputs and outputs, but don't write the solution.” | Read specification, include all lessons on retry, return candidate code and increment logical call count. |
| Evaluate | “Plan a visible-only evaluator with a mocked runner and a fixed set of accepted self-tests. Explain the attempt record and append reducer.” | Call the permitted evaluator, record results and append one attempt. |
| Reflect | “Plan a reflection node for a failed development test. Explain how to append one lesson and return to generate.” | Build a specification-grounded correction prompt, append the lesson, increment call count and route back. |

After typing each node, ask Claude to review only your scratch file. Explain the node back in your own words. Do not ask it to change V3 or tune prompts against the check suite.

## 3. One-node LangGraph exercise

Build a tiny chatbot in a scratch file: define a `TypedDict` state with a message list, add a node that returns a canned assistant reply, connect START to that node and then END, compile and invoke it with a sample input. Add an append reducer to preserve the input and reply. First use a canned reply rather than an API. Then explain how this graph differs from RuleSmith's conditional retry loop.

Ask Claude in Plan mode for a checklist, implement it yourself, and use Claude to review the code. Record whether the scratch graph executed correctly. Do not add the practice file to the frozen V3 source snapshot.

## 4. Turn on and inspect Claude Code auto memory

In the interactive Claude Code session use `/memory` to inspect loaded instructions and auto-memory settings. Enable auto memory if disabled and permitted for your installation. Ask it to retain only a generic coding convention, for example: “Use Decimal for financial amounts; do not access check tests.” Check the saved entry using `/memory` and note whether it matches your request. Never save secrets or check data. Refer to the official [memory documentation](https://code.claude.com/docs/en/memory) and [interactive commands](https://code.claude.com/docs/en/commands) if your installed version differs.

**Important distinction:** Claude Code auto memory helps the developer across coding sessions. RuleSmith lessons are per-task runtime state used by its own LangGraph workflow. They are separate mechanisms; enabling one does not enable the other.

## 5. Record your evidence

Complete this table yourself after doing the exercises. Include screenshots or short sanitized notes if your instructor requires evidence. Avoid API keys, private files and check results in screenshots.

| Activity | Date / evidence / outcome |
|---|---|
| Claude Code installed and launched | Pending |
| `CLAUDE.md` loaded and understood | Pending |
| Plan mode used for generate | Pending |
| Generate node written by learner | Pending |
| Plan mode used for evaluate | Pending |
| Evaluate node written by learner | Pending |
| Plan mode used for reflect | Pending |
| Reflect node written by learner | Pending |
| One-node chatbot executed | Pending |
| Auto memory enabled and saved content reviewed | Pending |

The benchmark uses `gpt-4o-mini`; Claude Code is a development assistant only. Do not imply that Claude Code was the benchmark model or claim these exercises were part of the original three runs.
