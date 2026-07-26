"""Compile MultiHopAgent with MIPROv2.

Task model:   deepseek-v4-flash (thinking off) — runs the program.
Prompt model: deepseek-v4-pro (thinking on)   — proposes instruction candidates.

Optimizes instructions + few-shot demos for all three predictors
(decide / gen_query / generate_answer). Saves to artifacts/models/optimized_agent.json.
"""

import sys

import dspy
from dspy.teleprompt import MIPROv2

import _bootstrap  # noqa: F401

# DSPy prints demo/trajectory text that contains non-Latin1 chars (e.g. names
# like "Jō"); Windows' default cp1252 stdout would crash on them.
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

from mipro_demo import config
from mipro_demo.data import make_splits
from mipro_demo.metrics import answer_match
from mipro_demo.paths import OPTIMIZED_PROGRAM_PATH
from mipro_demo.programs import MultiHopAgent

OUT_PATH = OPTIMIZED_PROGRAM_PATH
NUM_THREADS = 8


def show_instructions(program, label):
    print(f"\n===== {label} =====")
    for name, predictor in program.named_predictors():
        print(f"\n--- {name} ---")
        print(predictor.signature.instructions)


def main():
    config.configure()
    prompt_lm = config.get_prompt_lm()
    train, val, _ = make_splits()
    print(f"train={len(train)} val={len(val)}")

    agent = MultiHopAgent()
    show_instructions(agent, "instructions BEFORE optimization")

    optimizer = MIPROv2(
        metric=answer_match,
        prompt_model=prompt_lm,
        task_model=config.get_task_lm(),
        auto="medium",
        num_threads=NUM_THREADS,
        max_errors=200,  # tolerate transient network blips across thousands of calls
        verbose=False,  # skip dumping full demo trajectories; we log instructions ourselves
    )
    try:
        optimized = optimizer.compile(
            agent, trainset=train, valset=val, requires_permission_to_run=False
        )
    except TypeError:  # kwarg removed in newer dspy versions
        optimized = optimizer.compile(agent, trainset=train, valset=val)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    optimized.save(str(OUT_PATH))
    show_instructions(optimized, "instructions AFTER optimization")
    print(f"\nsaved optimized program to {OUT_PATH}")


if __name__ == "__main__":
    main()
