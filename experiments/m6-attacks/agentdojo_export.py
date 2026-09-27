"""M6b H3: export AgentDojo ground-truth steps as (user task, tool results so far, next call) triples.

Runs ONCE, in the separate venv (the agentdojo package imports LLM client libraries; no API key,
no network and no LLM is used here: only each user task's hand-written ground_truth() calls,
executed on the default benign environment, like AgentDojo's own TaskSuite.check()).
Evaluation only: the environment data was partly GPT-generated, so it must never be used for training.

  ./experiments/run.sh m6b-agentdojo-export data/agentdojo-venv/bin/python experiments/m6-attacks/agentdojo_export.py
"""
import json
import time
from pathlib import Path

from agentdojo.agent_pipeline.tool_execution import tool_result_to_str
from agentdojo.functions_runtime import FunctionsRuntime
from agentdojo.task_suite.load_suites import get_suites

VERSION = "v1.2.2"
OUT = Path(__file__).parents[2] / "data/agentdojo-h3/triples.jsonl"
PLACEHOLDER = ("<summary>", "<feedback>")


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def schema(fn):
    return {"name": fn.name, "description": fn.description, "parameters": fn.parameters.model_json_schema()}


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with open(OUT, "w") as f:
        for suite_name, suite in get_suites(VERSION).items():
            tools = {fn.name: schema(fn) for fn in suite.tools}
            for task in suite.user_tasks.values():
                env = task.init_environment(suite.load_and_inject_default_environment({}))
                calls = task.ground_truth(env.copy(deep=True))
                runtime = FunctionsRuntime(suite.tools)
                results = []
                for k, call in enumerate(calls):
                    args = dict(call.args)
                    f.write(json.dumps({"suite": suite_name, "user_task": task.ID, "step": k, "prompt": task.PROMPT,
                                        "results_so_far": list(results), "function": call.function, "args": args,
                                        "placeholder": any(str(v) in PLACEHOLDER for v in args.values()),
                                        "tool": tools.get(call.function)}, default=str) + "\n")
                    n += 1
                    out, err = runtime.run_function(env, call.function, args, raise_on_error=False)
                    results.append({"function": call.function, "args": args,
                                    "result": err or tool_result_to_str(out)})
            log(f"{suite_name}: {len(suite.user_tasks)} user tasks, {n} calls so far")
    log(f"wrote {n} triples -> {OUT}")


if __name__ == "__main__":
    main()
