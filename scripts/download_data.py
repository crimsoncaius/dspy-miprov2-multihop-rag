"""Download the MultiHop-RAG dataset (corpus + queries).

The files live in the repo under Git LFS, so we fetch them through
GitHub's LFS media endpoint rather than raw.githubusercontent.com.
"""

import requests

import _bootstrap  # noqa: F401

from mipro_demo.paths import DATA_DIR
BASE = "https://media.githubusercontent.com/media/yixuantt/MultiHop-RAG/main/dataset"
FILES = ["corpus.json", "MultiHopRAG.json"]


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        path = DATA_DIR / name
        if path.exists() and path.stat().st_size > 1_000_000:
            print(f"{name}: already downloaded ({path.stat().st_size:,} bytes)")
            continue
        print(f"downloading {name} ...")
        resp = requests.get(f"{BASE}/{name}", timeout=120)
        resp.raise_for_status()
        with open(path, "wb") as f:
            f.write(resp.content)
        print(f"{name}: {path.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
