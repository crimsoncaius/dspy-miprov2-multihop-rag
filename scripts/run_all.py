"""End-to-end demo driver.

    python scripts/run_all.py                  # baselines -> MIPROv2 -> optimized -> results.md
    python scripts/run_all.py --skip-optimize  # only the two baselines (+ optimized if saved)
"""

import json
import subprocess
import sys
from pathlib import Path

import _bootstrap  # noqa: F401

from mipro_demo import config
from mipro_demo.data import make_splits
from mipro_demo.evaluation import OPTIMIZED_PATH, build_program, run_eval
from mipro_demo.paths import REPORTS_DIR


def main():
    skip_optimize = "--skip-optimize" in sys.argv
    config.configure()
    _, _, test = make_splits()

    results = []
    results.append(run_eval(build_program("baseline_no_tool"), test, "baseline_no_tool"))
    results.append(run_eval(build_program("baseline_agent"), test, "baseline_agent"))

    if not skip_optimize and not OPTIMIZED_PATH.exists():
        print("\nrunning MIPROv2 (this is the long step)...")
        subprocess.run([sys.executable, str(Path(__file__).with_name("optimize.py"))], check=True)

    if OPTIMIZED_PATH.exists():
        results.append(run_eval(build_program("optimized"), test, "optimized"))

    types = sorted({t for r in results for t in r["by_type"]})
    lines = [
        "# MIPROv2 demo — MultiHop-RAG results",
        "",
        f"Test set: {results[0]['n']} questions, metric: normalized exact match / whole-word containment.",
        "",
        "| system | overall | " + " | ".join(types) + " |",
        "|---|---|" + "---|" * len(types),
    ]
    for r in results:
        cells = [f"{r['by_type'][t]['accuracy']}%" if t in r["by_type"] else "-" for t in types]
        lines.append(f"| {r['name']} | **{r['overall']}%** | " + " | ".join(cells) + " |")

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    report = "\n".join(lines) + "\n"
    with open(REPORTS_DIR / "results.md", "w", encoding="utf-8") as f:
        f.write(report)
    print("\n" + report)


if __name__ == "__main__":
    main()
