"""Ingest the MultiHop-RAG news corpus into a persistent ChromaDB collection.

- ~200-word chunks with 40-word overlap, article title prepended to each chunk
- metadata carries published_ts (unix int) so the search tool can apply
  numeric date-range filters
- embeddings: Chroma's default local embedding function (all-MiniLM-L6-v2)
- idempotent: skipped when the collection already holds the expected count
"""

import json
from datetime import datetime

import chromadb

import _bootstrap  # noqa: F401

from mipro_demo.paths import CHROMA_DIR, DATA_DIR
from mipro_demo.retrieval import COLLECTION

DB_PATH = CHROMA_DIR
CORPUS_PATH = DATA_DIR / "corpus.json"
CHUNK_WORDS = 200
OVERLAP_WORDS = 40


def get_collection():
    client = chromadb.PersistentClient(path=str(DB_PATH))
    return client.get_or_create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})


def parse_ts(published_at):
    try:
        return int(datetime.fromisoformat(published_at).timestamp())
    except (ValueError, TypeError):
        return 0


def build_chunks(corpus):
    ids, docs, metas = [], [], []
    step = CHUNK_WORDS - OVERLAP_WORDS
    for i, art in enumerate(corpus):
        title = art.get("title") or ""
        words = (art.get("body") or "").split()
        pub = art.get("published_at") or ""
        meta = {
            "title": title,
            "source": art.get("source") or "",
            "category": art.get("category") or "",
            "published_at": pub,
            "published_ts": parse_ts(pub),
        }
        start, j = 0, 0
        while True:
            piece = " ".join(words[start : start + CHUNK_WORDS])
            ids.append(f"doc{i}-c{j}")
            docs.append(f"{title}. {piece}" if title else piece)
            metas.append(dict(meta))
            j += 1
            if start + CHUNK_WORDS >= len(words):
                break
            start += step
    return ids, docs, metas


def main():
    with open(CORPUS_PATH, encoding="utf-8") as f:
        corpus = json.load(f)
    print(f"corpus: {len(corpus)} articles")

    ids, docs, metas = build_chunks(corpus)
    print(f"chunks: {len(ids)}")

    coll = get_collection()
    if coll.count() == len(ids):
        print("collection already ingested, skipping")
        return
    if coll.count() > 0:
        print(f"collection has stale count {coll.count()}, rebuilding")
        chromadb.PersistentClient(path=str(DB_PATH)).delete_collection(COLLECTION)
        coll = get_collection()

    batch = 500
    for s in range(0, len(ids), batch):
        coll.add(ids=ids[s : s + batch], documents=docs[s : s + batch], metadatas=metas[s : s + batch])
        print(f"  added {min(s + batch, len(ids))}/{len(ids)}")
    print(f"done, collection count = {coll.count()}")


if __name__ == "__main__":
    main()
