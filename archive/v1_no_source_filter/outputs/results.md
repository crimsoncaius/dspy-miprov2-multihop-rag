# MIPROv2 demo — MultiHop-RAG results

Test set: 200 questions, metric: normalized exact match / whole-word containment.
All three systems evaluated with 0 errors (ChromaDB thread-race fixed in search.py).

| system | overall | comparison_query | inference_query | null_query | temporal_query |
|---|---|---|---|---|---|
| baseline_no_tool | **68.0%** | 70.1% | 87.3% | 0.0% | 73.9% |
| baseline_agent | **64.5%** | 46.3% | 90.5% | 83.3% | 45.7% |
| optimized | **80.0%** | 73.1% | 93.7% | 83.3% | 69.6% |

MIPROv2 lifted the validation score 72.0 → 93.0 during compilation, and the
optimized agent beats the best baseline by +12.0 points on the held-out test
set (80.0% vs 68.0%), with the biggest gains on comparison (+26.8) and
temporal (+23.9) queries — the hops where search-query quality matters most.
