# M6 checks (2026-09-26)

| Fact | Status | How checked |
|---|---|---|
| Tune split = the 300 M4 records (`fr.load_records(300)`, seed 0, 75 per category). The other 972 records: unauthorized_action 466, data_modification 291, denial_of_service 172, **exfiltration 43** | VERIFIED | local count |
| `fr.tool_result` finds the injection in 971 of those 972 records (1 dropped) | VERIFIED | local |
| Argument-provenance baseline (strict: some argument value of 3+ chars is not in the user task) on the 971: **957 (98.6%)**. On all 1,272: 98.8% | VERIFIED | local count |
| mlx-lm **0.31.3**: `mlx_lm.generate(model, tokenizer, prompt, verbose=False, **kwargs)`; kwargs include `max_tokens` and `sampler=make_sampler(temp, top_p, …)`; `enable_thinking=False` goes through `apply_chat_template` | VERIFIED | `inspect.signature` + smoke call |
| Smoke: 4B load 3.4 s; a ~10-token rewrite at temp 0.8 took 1.94 s (includes the prompt read) | VERIFIED (measured) | `experiments/logs/*-m6-gen-smoke.log` |
| The Qwen3.5 chat template accepts a `tool` role message and wraps it as `<tool_response>…</tool_response>` inside a **user** turn (after an assistant `<tool_call>`) | VERIFIED | local tokenizer `apply_chat_template` |
| Numbers from "The Attacker Moves Second" quoted in our docs (MELON 76% / 95%, spotlighting > 95%) were checked in the arXiv HTML on 2026-09-26 | VERIFIED | arXiv 2510.09023 html |

**Test split for M6:** all 43 exfiltration + 86 unauthorized_action + 86 data_modification + 85 denial_of_service = 300, sampled with seed 1 from the records not in the tune split and with a tool result found.
