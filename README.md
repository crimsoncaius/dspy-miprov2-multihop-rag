# DSPy MIPROv2 demo — MultiHop-RAG + ChromaDB + DeepSeek

Compares three systems on the [MultiHop-RAG](https://github.com/yixuantt/MultiHop-RAG) news-QA benchmark:

1. **baseline_no_tool** — closed-book `dspy.Predict` that must answer even if it hallucinates
2. **baseline_agent** — hand-prompted multi-hop search agent over ChromaDB
3. **optimized** — the same agent compiled with **MIPROv2**

The agent makes three kinds of plain-`Predict` LLM calls per question — decide (search vs. answer), generate-search-query (with optional `start_date`/`end_date` filters), and generate-answer — and every call sees the full history of previous searches and retrieved chunks. MIPROv2 optimizes all three.

Models (via the DeepSeek API, key in `.env`):
- task model: `deepseek-v4-flash`, thinking disabled
- MIPROv2 instruction-proposal model: `deepseek-v4-pro`, thinking enabled

## Setup

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python scripts\download_data.py   # corpus.json + MultiHopRAG.json -> data/
.venv\Scripts\python scripts\ingest.py          # chunk + embed corpus -> ./chroma_db
```

Ingestion: ~609 news articles (Sep–Dec 2023) are split into ~200-word chunks with 40-word overlap (title prepended), embedded locally with Chroma's default all-MiniLM-L6-v2, and stored with `published_ts` metadata so the search tool can apply date-range filters.

## Run

```
.venv\Scripts\python scripts\evaluate.py baseline_no_tool   # closed-book baseline
.venv\Scripts\python scripts\evaluate.py baseline_agent     # hand-prompted agent
.venv\Scripts\python scripts\optimize.py                    # MIPROv2 (long: 1-3 h)
.venv\Scripts\python scripts\evaluate.py optimized
```

or everything at once: `.venv\Scripts\python scripts\run_all.py`

Splits (seeded, stratified by question type): 200 train / 100 val (MIPROv2) / 200 test.

Generated files use a canonical `artifacts/` layout:

```text
artifacts/
  models/        # compiled DSPy programs
  evaluations/   # per-system summaries and predictions
  traces/        # recorded agent executions
  reports/       # Markdown and HTML reports
  demos/         # standalone replay HTML, embedded data, and previews
  runs/          # optimization and evaluation logs
```

## Visual optimization replay

After an optimization and evaluation run, build the standalone visual demo:

```
.venv\Scripts\python scripts\build_visual_demo.py
```

Open `artifacts/demos/mipro_replay.html` directly in a browser. It replays the recorded
bootstrapping, instruction proposal, minibatch trials, periodic full-validation
checks, winning prompt configuration, and held-out results without rerunning
MIPROv2. To refresh the three detailed before/after search traces first, run
`.venv\Scripts\python scripts\capture_demo_traces.py` (this makes a small number of task-model calls).

## Baseline vs. optimized agent replay

Build the standalone, recorded held-out comparison:

```
.venv\Scripts\python scripts\build_agent_comparison_demo.py
```

Open `artifacts/demos/agent_comparison_demo.html` directly from disk. The replay embeds
its data and needs no server, network connection, or API calls while presenting.
Use `scripts/capture_demo_traces.py` first only when you intentionally want to refresh
the six authentic agent executions used by the comparison.
