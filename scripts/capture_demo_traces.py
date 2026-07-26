"""Capture a few authentic before/after agent traces for the visual replay.

This is intentionally a small, explicit evaluation pass. It does not rerun
MIPROv2 and it does not influence optimization or aggregate test scores.
"""

from __future__ import annotations

import json

import dspy

import _bootstrap  # noqa: F401

from mipro_demo import config
from mipro_demo.evaluation import build_program
from mipro_demo.metrics import answer_match
from mipro_demo.paths import EVALUATIONS_DIR, TRACES_DIR


OUTPUT = TRACES_DIR / "demo_traces.json"

# Short, interpretable examples selected from baseline-wrong/optimized-correct
# transitions in the latest held-out evaluation.
QUESTIONS = [
    "Which institution, mentioned in articles from both 'The Age' and 'The Sydney Morning Herald', is responsible for setting a main interest rate that reached its peak since 2001 and has also indicated that its future decisions regarding this rate will be determined by new economic data?",
    "Did Engadget report a discount on the 13.6-inch MacBook Air before The Verge reported a discount on Samsung Galaxy Buds 2?",
    "Does the TechCrunch article on Israel's tech employees suggest a different scale of impact from the war on workforce mobilization compared to the TechCrunch article on GitLab's workforce reduction?",
]


def compact_hops(hops: list[dict]) -> list[dict]:
    """Keep enough retrieval detail to tell the story without bloating HTML."""
    result = []
    for hop in hops:
        result.append(
            {
                "query": hop.get("query", ""),
                "start_date": hop.get("start_date", ""),
                "end_date": hop.get("end_date", ""),
                "source_hint": hop.get("source_hint", ""),
                "chunks": [
                    {
                        "source": chunk.get("source", ""),
                        "title": chunk.get("title", ""),
                        "published_at": chunk.get("published_at", ""),
                        "excerpt": chunk.get("text", "")[:420],
                    }
                    for chunk in hop.get("chunks", [])[:3]
                ],
            }
        )
    return result


def compact_events(events: list[dict]) -> list[dict]:
    """Preserve the executed event order while keeping retrievals compact."""
    result = []
    for event in events:
        kind = event.get("type")
        if kind == "decision":
            result.append({
                "type": "decision",
                "action": event.get("action", ""),
                "hops_remaining": event.get("hops_remaining"),
            })
        elif kind == "query":
            result.append({
                "type": "query",
                "query": event.get("query", ""),
                "start_date": event.get("start_date", ""),
                "end_date": event.get("end_date", ""),
                "source_hint": event.get("source_hint", ""),
            })
        elif kind == "retrieval":
            result.append({
                "type": "retrieval",
                "resolved": event.get("resolved", []),
                "boosted": event.get("boosted", 0),
                "skipped": event.get("skipped", 0),
                "chunks": [
                    {
                        "source": chunk.get("source", ""),
                        "title": chunk.get("title", ""),
                        "published_at": chunk.get("published_at", ""),
                        "excerpt": chunk.get("text", "")[:420],
                    }
                    for chunk in event.get("chunks", [])[:3]
                ],
            })
        elif kind == "answer":
            result.append({"type": "answer", "answer": event.get("answer", "")})
    return result


def main() -> None:
    config.configure()
    eval_payload = json.loads((EVALUATIONS_DIR / "optimized.json").read_text(encoding="utf-8"))
    records = {record["question"]: record for record in eval_payload["records"]}

    baseline = build_program("baseline_agent")
    optimized = build_program("optimized")
    captured = []
    for question in QUESTIONS:
        record = records[question]
        example = dspy.Example(question=question, answer=record["gold"]).with_inputs("question")
        systems = {}
        for name, program in (("baseline", baseline), ("optimized", optimized)):
            prediction = program(question=question)
            systems[name] = {
                "answer": prediction.answer,
                "correct": bool(answer_match(example, prediction)),
                "num_searches": prediction.num_searches,
                "hops": compact_hops(prediction.search_hops),
                "events": compact_events(prediction.events),
            }
            print(
                f"{name:9s} searches={prediction.num_searches} "
                f"correct={systems[name]['correct']} answer={prediction.answer}"
            )
        captured.append(
            {
                "question": question,
                "question_type": record["question_type"],
                "gold": record["gold"],
                "systems": systems,
            }
        )

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(captured, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
