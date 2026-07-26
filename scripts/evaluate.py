"""Evaluate one or all demo programs on the held-out test split."""

import sys

import _bootstrap  # noqa: F401

from mipro_demo import config
from mipro_demo.data import make_splits
from mipro_demo.evaluation import OPTIMIZED_PATH, build_program, run_eval


def main() -> None:
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    config.configure()
    _, _, test = make_splits()
    names = ["baseline_no_tool", "baseline_agent", "optimized"] if which == "all" else [which]
    for name in names:
        if name == "optimized" and not OPTIMIZED_PATH.exists():
            print(f"skipping optimized ({OPTIMIZED_PATH} not found — run scripts/optimize.py first)")
            continue
        run_eval(build_program(name), test, name)


if __name__ == "__main__":
    main()

