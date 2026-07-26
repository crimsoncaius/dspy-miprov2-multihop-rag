# v1 — no source filter (archived baseline for demo)

Snapshot of the search tool + agent **before** the source-resolver/soft-boost
change. Kept verbatim so the demo can show a clean before/after.

## What this version is
- `search.py` — `SearchSession` with query + **date filters only**. Retrieval is
  pure semantic top-k over ChromaDB (over-fetch 15 → 5 new chunks/hop), deduped
  across hops. No awareness of the article `source`.
- `programs.py` — `GenerateSearchQuery` emits `query`, `start_date`, `end_date`
  (no `source_hint` output field).

## Recorded results (200-question test set)
| system | overall | comparison | inference | null | temporal |
|---|---|---|---|---|---|
| No-tool | 68.0% | 70.1% | 87.3% | 0.0% | 73.9% |
| Hand-prompted agent | 64.5% | 46.3% | 90.5% | 83.3% | 45.7% |
| **MIPROv2 optimized** | **80.0%** | 73.1% | 93.7% | 83.3% | 69.6% |

`outputs/` holds the exact eval JSONs, `results.md`, `report.md/html`, the
compiled `optimized_agent.json`, and the MIPROv2 `optimize_log.txt` behind those
numbers.

## Why we changed it
Failure analysis of the 40 optimized misses: 32/40 were comparison+temporal
two-source questions. Many name the outlet explicitly ("according to The
Guardian…") but the tool had no way to use `source`. See the v2 source-resolver
+ soft-boost change in the project root.
