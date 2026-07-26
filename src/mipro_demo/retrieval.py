"""Search execution over the ChromaDB corpus.

A SearchSession is created per question. It remembers every search performed
for that question (queries, date filters, and the chunks returned), dedupes
chunks across searches, and renders the whole history so each LLM call sees
the full context of previous searches.
"""

import json
import re
import threading
import time
from datetime import datetime, timezone

import chromadb

from .paths import CHROMA_DIR, DATA_DIR

COLLECTION = "multihop_rag"
CORPUS_PATH = DATA_DIR / "corpus.json"
DB_PATH = CHROMA_DIR

TOP_K = 5
OVERFETCH = 25  # wider window so source-matching chunks below the top-k can be boosted up
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

_collection = None
_lock = threading.Lock()

# ---------------------------------------------------------------------------
# Source resolver
#
# ChromaDB `where` filtering on `source` is exact, case-sensitive string
# equality, and the corpus stores messy names ("FOX News - Lifestyle",
# "Cnbc | World Business News Leader"). Questions name outlets loosely
# ("according to FOX News", "The Guardian reported...").
#
# We do NOT ask the LLM to reproduce the stored string letter-for-letter, and
# we do NOT hard-filter (a missed match would return nothing and push the agent
# to give up). Instead the LLM emits a loose `source_hint`; this resolver maps
# it to the real stored value(s) over the fixed corpus vocabulary, and the
# search SOFT-BOOSTS those chunks — a bad or absent hint is harmless.
# ---------------------------------------------------------------------------

_STOP = {"the", "a", "an", "of", "and", "&"}
_sources = None  # list[str]: distinct source strings, loaded once from the corpus


def _canon(name):
    """Normalize a source name to its significant tokens.

    Keeps the primary outlet name before any section descriptor, so
    "FOX News - Lifestyle" and "FOX News - Health" both reduce to {fox, news}.
    """
    primary = re.split(r"[|/\-–—:]", name.lower(), 1)[0]
    primary = re.sub(r"[^a-z0-9 ]", " ", primary)
    return frozenset(t for t in primary.split() if t not in _STOP)


def _load_sources():
    global _sources
    if _sources is None:
        try:
            with open(CORPUS_PATH, encoding="utf-8") as f:
                corpus = json.load(f)
            _sources = sorted({a.get("source", "") for a in corpus if a.get("source")})
        except (OSError, ValueError):
            _sources = []
    return _sources


def resolve_sources(hint):
    """Loose source hint -> set of exact stored source strings it refers to.

    Matches when the hint's tokens and a stored source's tokens have a subset
    relation in either direction, so "FOX News" -> all three FOX variants and
    "CNBC" -> "Cnbc | World Business News Leader", while "The Wall Street
    Journal" (absent from the corpus) resolves to the empty set.
    """
    ht = _canon(hint or "")
    if not ht:
        return set()
    out = set()
    for src in _load_sources():
        st = _canon(src)
        if st and (ht <= st or st <= ht):
            out.add(src)
    return out


def get_collection():
    # Double-checked locking: under parallel evaluation, many threads call this
    # at once on first use. Without the lock they race to build the
    # PersistentClient and Chroma's SQLite backend throws
    # "Could not connect to tenant default_tenant". Build it exactly once.
    global _collection
    if _collection is None:
        with _lock:
            if _collection is None:
                client = chromadb.PersistentClient(path=str(DB_PATH))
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

    def search(self, query, start_date="", end_date="", source_hint=""):
        start_date, end_date = _clean_date(start_date), _clean_date(end_date)
        resolved = resolve_sources(source_hint)
        res = _query_with_retry(
            get_collection(),
            query_texts=[query],
            n_results=self.overfetch,
            where=_build_where(start_date, end_date),
        )
        # Gather all unseen candidates in semantic-rank order, then SOFT-BOOST:
        # stable-sort chunks whose source matches the resolved hint to the front
        # before taking top_k. Semantic ranking is preserved as the tiebreak, so
        # a hint that resolves to nothing leaves ordering untouched.
        candidates, skipped = [], 0
        for cid, doc, meta in zip(res["ids"][0], res["documents"][0], res["metadatas"][0]):
            if cid in self.seen_ids:
                skipped += 1
                continue
            candidates.append({
                "id": cid,
                "text": doc,
                "source": meta.get("source", ""),
                "title": meta.get("title", ""),
                "published_at": (meta.get("published_at") or "")[:10],
            })
        if resolved:
            candidates.sort(key=lambda c: 0 if c["source"] in resolved else 1)
        chunks = candidates[: self.top_k]
        boosted = sum(1 for c in chunks if c["source"] in resolved) if resolved else 0
        for c in chunks:
            self.seen_ids.add(c["id"])
        self.hops.append({
            "query": query,
            "start_date": start_date,
            "end_date": end_date,
            "source_hint": source_hint,
            "resolved": sorted(resolved),
            "boosted": boosted,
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
            if hop.get("source_hint"):
                if hop.get("resolved"):
                    filt += f" [source boost: {hop['source_hint']} -> {hop['boosted']} matched chunk(s)]"
                else:
                    filt += f" [source boost: {hop['source_hint']} -> no match in corpus, ignored]"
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
