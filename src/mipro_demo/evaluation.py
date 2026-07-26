"""Evaluate a program on the test split with a per-question-type breakdown.

Usage:
    python scripts/evaluate.py baseline_no_tool
    python scripts/evaluate.py baseline_agent
    python scripts/evaluate.py optimized
    python scripts/evaluate.py all            # everything available
"""

import json
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

from .metrics import answer_match
from .paths import EVALUATIONS_DIR, OPTIMIZED_PROGRAM_PATH
from .programs import BaselineNoTool, MultiHopAgent

NUM_THREADS = 8
OPTIMIZED_PATH = OPTIMIZED_PROGRAM_PATH


def build_program(name):
    if name == "baseline_no_tool":
        return BaselineNoTool()
    if name == "baseline_agent":
        return MultiHopAgent()
    if name == "optimized":
        agent = MultiHopAgent()
        agent.load(str(OPTIMIZED_PATH))
        return agent
    raise ValueError(f"unknown program: {name}")


def run_eval(program, dataset, name, num_threads=NUM_THREADS):
    def run_one(ex):
        try:
            pred = program(question=ex.question)
            answer = getattr(pred, "answer", "")
            score = bool(answer_match(ex, pred))
            searches = getattr(pred, "num_searches", 0)
        except Exception as e:  # count hard failures as wrong, keep going
            answer, score, searches = f"<error: {e}>", False, 0
        return {
            "question": ex.question,
            "question_type": ex.question_type,
            "gold": ex.answer,
            "predicted": answer,
            "correct": score,
            "num_searches": searches,
        }

    with ThreadPoolExecutor(max_workers=num_threads) as pool:
        records = list(pool.map(run_one, dataset))

    by_type = defaultdict(lambda: [0, 0])
    for r in records:
        by_type[r["question_type"]][0] += r["correct"]
        by_type[r["question_type"]][1] += 1
    overall = sum(r["correct"] for r in records) / len(records) * 100

    EVALUATIONS_DIR.mkdir(parents=True, exist_ok=True)
    result = {
        "name": name,
        "overall": round(overall, 1),
        "n": len(records),
        "by_type": {
            t: {"accuracy": round(c / n * 100, 1), "n": n}
            for t, (c, n) in sorted(by_type.items())
        },
    }
    with open(EVALUATIONS_DIR / f"{name}.json", "w", encoding="utf-8") as f:
        json.dump({"summary": result, "records": records}, f, indent=2, ensure_ascii=False)

    print(f"\n{name}: {result['overall']}% overall ({result['n']} questions)")
    for t, s in result["by_type"].items():
        print(f"  {t:20s} {s['accuracy']:5.1f}%  (n={s['n']})")
    return result
