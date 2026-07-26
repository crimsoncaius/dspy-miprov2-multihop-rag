"""Search execution over the ChromaDB corpus.

A SearchSession is created per question. It remembers every search performed
for that question (queries, date filters, and the chunks returned), dedupes
chunks across searches, and renders the whole history so each LLM call sees
the full context of previous searches.
"""

import re
import threading
import time
from datetime import datetime, timezone

import chromadb

from ingest import COLLECTION, DB_PATH

TOP_K = 5
OVERFETCH = 15
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

_collection = None
_lock = threading.Lock()


def get_collection():
    # Double-checked locking: under parallel evaluation, many threads call this
    # at once on first use. Without the lock they race to build the
    # PersistentClient and Chroma's SQLite backend throws
    # "Could not connect to tenant default_tenant". Build it exactly once.
    global _collection
    if _collection is None:
        with _lock:
            if _collection is None:
                client = chromadb.PersistentClient(path=DB_PATH)
                _collection = client.get_collection(COLLECTION)
    return _collection


def _query_with_retry(coll, **kwargs):
    for attempt in range(5):
        try:
            return coll.query(**kwargs)
        except Exception:
            if attempt == 4:
                raise
            time.sleep(0.3 * (attempt + 1))


def _clean_date(s):
    s = (s or "").strip().strip("\"'")
    if not s or s.lower() in ("none", "null", "n/a", "na"):
        return ""
    return s if DATE_RE.match(s) else ""


def _to_ts(date_str, end_of_day=False):
    dt = datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    ts = int(dt.timestamp())
    return ts + 86399 if end_of_day else ts


def _build_where(start_date, end_date):
    clauses = []
    if start_date:
        clauses.append({"published_ts": {"$gte": _to_ts(start_date)}})
    if end_date:
        clauses.append({"published_ts": {"$lte": _to_ts(end_date, end_of_day=True)}})
    if not clauses:
        return None
    return clauses[0] if len(clauses) == 1 else {"$and": clauses}


class SearchSession:
    def __init__(self, top_k=TOP_K, overfetch=OVERFETCH):
        self.top_k = top_k
        self.overfetch = overfetch
        self.hops = []
        self.seen_ids = set()

    def search(self, query, start_date="", end_date=""):
        start_date, end_date = _clean_date(start_date), _clean_date(end_date)
        res = _query_with_retry(
            get_collection(),
            query_texts=[query],
            n_results=self.overfetch,
            where=_build_where(start_date, end_date),
        )
        chunks, skipped = [], 0
        for cid, doc, meta in zip(res["ids"][0], res["documents"][0], res["metadatas"][0]):
            if cid in self.seen_ids:
                skipped += 1
                continue
            if len(chunks) < self.top_k:
                self.seen_ids.add(cid)
                chunks.append({
                    "id": cid,
                    "text": doc,
                    "source": meta.get("source", ""),
                    "title": meta.get("title", ""),
                    "published_at": (meta.get("published_at") or "")[:10],
                })
        self.hops.append({
            "query": query,
            "start_date": start_date,
            "end_date": end_date,
            "chunks": chunks,
            "skipped": skipped,
        })
        return chunks

    def render_history(self):
        if not self.hops:
            return "No searches performed yet."
        lines = []
        for i, hop in enumerate(self.hops, 1):
            filt = ""
            if hop["start_date"] or hop["end_date"]:
                filt = f" [date filter: {hop['start_date'] or 'any'} to {hop['end_date'] or 'any'}]"
            lines.append(f"=== Search {i}: \"{hop['query']}\"{filt} ===")
            if hop["skipped"]:
                lines.append(f"({hop['skipped']} result(s) already retrieved by earlier searches were skipped)")
            if not hop["chunks"]:
                lines.append("(no new results — consider a different query or looser date filter)")
            for c in hop["chunks"]:
                lines.append(f"[{c['source']} | {c['title']} | published {c['published_at'] or 'unknown'}]")
                lines.append(c["text"])
            lines.append("")
        return "\n".join(lines).strip()
