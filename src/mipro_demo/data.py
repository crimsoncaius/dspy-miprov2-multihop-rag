"""Load MultiHop-RAG queries and produce seeded, stratified, disjoint splits."""

import json
import random
from collections import defaultdict

import dspy

from .paths import DATA_DIR

QUERIES_PATH = DATA_DIR / "MultiHopRAG.json"
SEED = 42
SPLIT_SIZES = (200, 100, 200)  # train, val, test


def load_raw():
    with open(QUERIES_PATH, encoding="utf-8") as f:
        return json.load(f)


def to_example(item):
    return dspy.Example(
        question=item["query"],
        answer=item["answer"],
        question_type=item["question_type"],
    ).with_inputs("question")


def make_splits(seed=SEED, sizes=SPLIT_SIZES):
    """Stratified by question_type; per-type slices are disjoint by construction."""
    raw = load_raw()
    rng = random.Random(seed)
    by_type = defaultdict(list)
    for item in raw:
        by_type[item["question_type"]].append(item)

    total = len(raw)
    splits = [[] for _ in sizes]
    for qtype in sorted(by_type):
        items = by_type[qtype]
        rng.shuffle(items)
        offset = 0
        for i, size in enumerate(sizes):
            n = round(size * len(items) / total)
            splits[i].extend(items[offset : offset + n])
            offset += n

    out = []
    for i, size in enumerate(sizes):
        rng.shuffle(splits[i])
        out.append([to_example(x) for x in splits[i][:size]])
    return out  # train, val, test


if __name__ == "__main__":
    train, val, test = make_splits()
    for name, split in [("train", train), ("val", val), ("test", test)]:
        counts = defaultdict(int)
        for ex in split:
            counts[ex.question_type] += 1
        print(f"{name}: {len(split)} — {dict(sorted(counts.items()))}")
