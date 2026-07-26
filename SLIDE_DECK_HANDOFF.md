# MIPROv2 Technical Talk — Slide Deck Handoff (v2, reconciled to the demo codebase)

**Audience:** Software / ML engineers
**Talk length:** ~50 minutes content + ~10 minutes Q&A
**Core thesis:** Stop manually patching prompts. When you already have representative evaluations and a meaningful metric, prompt quality can become an optimization problem rather than a sequence of ad hoc string edits.

## Master instruction for the slide-generation agent

Create a technically credible, visually strong one-hour presentation about MIPROv2 and metric-driven prompt optimization. Tell an honest engineering story rather than a generic framework overview.

The speaker had a **real workplace problem**: a production prompt accumulated business edge cases and manual patches, became brittle, expensive, and hard to reason about, despite a robust test suite. Applying MIPROv2 improved that real task from approximately **96% to 100% test pass rate**.

The speaker then built a **separate custom multi-hop RAG demo** because workplace code cannot be shown and because an instrumented demo makes the optimizer observable. The demo ingests the **MultiHop-RAG** news-QA corpus into Chroma and contains three prompt-bearing modules that run in a **search loop** (up to 5 hops):

1. Orchestrator (`decide`) — given the evidence so far, choose to search again or answer now.
2. Search / query-generation module (`gen_query`) — emits the next query plus optional `start_date` / `end_date` filters and a `source_hint` outlet, driving retrieval against Chroma.
3. Answer-generation module (`generate_answer`) — produces the final short-span answer from the gathered evidence.

The custom demo is scored with **answer-match accuracy**, NOT F1 (see metric definition below). Do **not** conflate the production metric (test pass rate) and the demo metric (answer-match accuracy).

## Ground-truth facts (verified against the demo repo — use these, do not invent)

**Dataset & corpus**
- Benchmark: **MultiHop-RAG** (news QA), https://github.com/yixuantt/MultiHop-RAG
- Corpus: ~609 news articles, Sep–Dec 2023, chunked to ~200 words with 40-word overlap (title prepended).
- Retrieval: **ChromaDB**, local `all-MiniLM-L6-v2` embeddings, `published_ts` metadata so the search tool can apply date-range filters.
- Splits (seeded, stratified by question type): **200 train / 100 val / 200 test.** MIPROv2 trains on train + val; all reported scores are on the **held-out 200-question test split.**
- Question types in the test set: comparison (n=67), inference (n=63), temporal (n=46), null / "insufficient information" (n=24).

**The demo metric (this is the correction — it is NOT F1)**
A prediction counts as correct when, after lowercasing / punctuation & article stripping, it matches the gold by ANY of:
1. exact match;
2. whole-word containment in EITHER direction ("Everton" ↔ "Everton Football Club");
3. same yes/no polarity (the corpus uses Yes / Agree / True / Consistent interchangeably; opposite polarities never match).

Scored per question as correct/incorrect, aggregated as **% accuracy**, with a per-question-type breakdown. Describe it as "answer-match accuracy," never "F1."

**Three systems and their held-out test scores**

| System | What it is | Overall |
|---|---|---|
| `baseline_no_tool` | closed-book `dspy.Predict`, must answer even if it hallucinates | **71.0%** |
| `baseline_agent` | hand-prompted multi-hop search agent over Chroma | **69.5%** |
| `optimized` | the same agent compiled with MIPROv2 | **86.5%** |

Headline result: **69.5% → 86.5% (+17.0 points)**, hand-prompted agent vs. MIPROv2-optimized, held-out test.

Honest nuance worth putting on a slide (per-type, baseline_agent → optimized):
- comparison_query: **49.3% → 82.1%** (+32.8) — the biggest win
- temporal_query: **52.2% → 80.4%** (+28.2)
- inference_query: **93.7% → 93.7%** (unchanged — already strong)
- null_query: **95.8% → 91.7%** (−4.1 — a small regression)

The optimizer concentrated its gains on the reasoning-heavy comparison/temporal questions, left inference untouched, and slightly regressed on "insufficient information" detection. This is a more credible and interesting story than a uniform lift — use it.

The closed-book baseline is a good side-note: 71.0% overall but **0.0% on null_query** — with no retrieval it always fabricates an answer instead of saying "Insufficient information." It illustrates why the tool-using agent exists.

**Models (from repo config — confirm public-disclosure is OK before showing)**
- Task model (runs every predictor): `deepseek-v4-flash`, thinking disabled, temperature 0.
- MIPROv2 instruction-proposal model: `deepseek-v4-pro`, thinking enabled.
- Both via the DeepSeek API.

**MIPROv2 configuration (from `scripts/optimize.py`)**
- `MIPROv2(metric=answer_match, prompt_model=..., task_model=..., auto="medium")`
- Compiled with `trainset=train, valset=val`.
- Optimizes BOTH instructions AND few-shot demos for all three predictors.
- Result: each of the 3 modules received a rewritten instruction **plus 4 bootstrapped demonstrations.**

## Non-negotiable constraints

- Production case and demo are two separate systems.
- Production evidence: ~96% → 100% **test pass rate** (workplace; not reproducible from the demo repo — present as the speaker's account).
- Demo evidence: baseline and optimized **answer-match accuracy** on the held-out test split. NOT F1.
- Do not show or invent workplace code, proprietary prompt text, customer data, or sensitive architecture.
- Do not invent benchmark values, dataset size, token savings, cost, or latency. Use the verified numbers above; do not fabricate token/cost/latency figures — the repo does not measure them.
- Do not claim the optimized prompt is "shorter." It is generally **longer and more persona-driven.** The surprise is its style, not its brevity.
- Do not overstate "context rot" as a law that longer context always reduces quality. Safer framing: prompt bloat raises cost, increases the surface area for conflicting instructions, and makes behavior harder to reason about.
- Do not claim MIPROv2 is universally best.

## Recommended narrative

### Act 1 — The prompt that ate the system (8–10 min)

Open with: **"We had a prompt that worked. Then the business found an edge case."**

Escalate visually:

```text
Business reports edge case
        ↓
Engineer patches prompt
        ↓
Prompt grows / instructions interact
        ↓
Run test suite
        ↓
Fix one behavior, risk another
        ↓
Repeat
```

Key beats:
- More conditions and exceptions accumulate.
- Engineers use ChatGPT or manual edits to patch the prompt.
- Local fixes create global regression risk.
- Prompt size and cost grow.
- The team already has a robust test suite.
- Production result after MIPROv2: approximately **96% → 100% test pass rate** (test pass rate, not F1).

End with: **"Why am I manually searching for the right prompt when I already have a test suite that tells me what good looks like?"**

### Act 2 — I went looking for a better way (11–13 min)

Introduce DSPy and MIPROv2 as the answer to a concrete engineering question.

Mental model:

```text
Program + examples + metric
            ↓
         MIPROv2
            ↓
Candidate instructions + candidate demos
            ↓
Bayesian search over combinations
            ↓
      Best-scoring program
```

Explain at a useful engineer level:
1. Bootstrap candidate demonstrations from successful examples/traces.
2. Propose multiple task-grounded candidate instructions (a separate, stronger proposal model can do this — here `deepseek-v4-pro` with thinking on).
3. Evaluate candidate combinations and use Bayesian optimization to navigate the search space, scoring each candidate program with your metric on a validation set.

Do not turn this into a deep mathematics lecture.

### Act 3 — I built a system we could actually inspect (20–23 min)

Frame the custom demo as a deliberately instrumented experiment, not a compromise.

Suggested transition: **"MIPROv2 worked on my real production problem, but I could not show you that system. I also wanted to see the optimizer's behavior more clearly, so I built something I could open up completely."**

Architecture — show the LOOP, not a straight pipeline:

```text
                 QUESTION
                    │
                    ▼
      ┌────► ORCHESTRATOR (decide)  ← prompt 1: search again or answer?
      │             │
      │      search │ answer ─────────────┐
      │             ▼                      │
      │   SEARCH / QUERY GEN (gen_query)   │  ← prompt 2: query + date filters + source_hint
      │             │                      │
      │             ▼                      │
      │      CHROMA RETRIEVAL              │
      │             │                      │
      └─────────────┘  (up to 5 hops)      │
                    ┌───────────────────────┘
                    ▼
      ANSWER GENERATION (generate_answer)  ← prompt 3
                    │
                    ▼
      FINAL ANSWER → answer-match accuracy
```

Demo reveal order:
1. Show the architecture (the loop, all three prompt-bearing modules — every call sees the full history of prior searches and retrieved chunks).
2. Explain the downstream **answer-match accuracy** metric (exact / containment / yes-no polarity), scored on the held-out test split.
3. Show one representative baseline trajectory.
4. Show baseline aggregate accuracy (**69.5%**), and optionally the closed-book baseline (71.0% overall but 0% on null queries).
5. Show optimized accuracy (**86.5%**) and the delta (**+17.0**), plus the per-type breakdown that reveals *where* it improved.
6. Ask: **"What do you think the optimized prompt looks like?"**
7. Reveal the actual optimized prompts and demos. The genuinely surprising one is `gen_query`, which MIPROv2 rewrote into a dramatic roleplay: *"You are an undercover intelligence analyst with a matter of hours to prevent a major geopolitical crisis…"* Also: each module gained **4 bootstrapped demonstrations**, and `generate_answer` adopted a "meticulous news-research analyst" persona while `decide` became an explicit fact-decomposition checklist.
8. Highlight the genuinely surprising properties: **stranger, persona/narrative-driven, and often longer — not shorter** — plus the unexpected few-shot demo selection. Be explicit that a prompt no human would hand-write scored higher.
9. Run the live replay.
10. Narrate the causal chain: **prompt configuration → agent decision (search vs. answer) → query + filters → retrieval behavior → final answer → accuracy.**

The wow factor is not merely a higher score. It is seeing an unexpected, almost theatrical optimized prompt produce visibly better agent behavior on the comparison and temporal questions.

### Act 4 — How to think about applying MIPROv2 (6–8 min)

Keep this practical and short:
1. Define a modular LM program (here: three plain `dspy.Predict` predictors in a hop loop — no ChainOfThought).
2. Prepare representative examples (stratify your split by the categories you care about).
3. Define a meaningful metric (here: answer-match accuracy that tolerates span/polarity variants but never flips a real Yes-vs-No error to correct).
4. Run the optimizer (`auto="medium"`).
5. Validate on held-out data (report the held-out test number, not the training/val number).
6. Inspect trajectories and per-category deltas, not just the aggregate score — the aggregate hid a small null-query regression here.

At most one compact code slide (matches the repo):

```python
optimizer = dspy.MIPROv2(
    metric=answer_match,      # answer-match accuracy, not F1
    prompt_model=prompt_lm,   # deepseek-v4-pro, thinking on
    task_model=task_lm,       # deepseek-v4-flash, thinking off
    auto="medium",
)

optimized_program = optimizer.compile(
    student=agent,
    trainset=trainset,
    valset=valset,
)
```

End with the callback:

**Before:** new edge case → patch prompt → hope nothing broke.
**After:** new edge case → add representative evaluation coverage → optimize when appropriate → validate on held-out behavior.

Closing line: **"The biggest change was not that I found a better prompt. It was that I stopped treating prompt quality as something an engineer should optimize by hand."**

## Recommended slide sequence

1. Stop Patching Prompts
2. We had a prompt that worked.
3. Then the business found an edge case.
4. And then another.
5. The prompt-patching loop.
6. What prompt debt looked like.
7. The thing we already had: a robust test suite.
8. Why am I manually searching for the right prompt?
9. I went looking for a better way.
10. I found DSPy and MIPROv2.
11. Real production result: ~96% → 100% test pass rate.
12. Program + examples + metric → optimization.
13. What MIPROv2 optimizes (instructions AND demos).
14. Phase 1: bootstrap candidate demonstrations.
15. Phase 2: propose candidate instructions.
16. Phase 3: search the combinations (Bayesian).
17. I wanted to see what it was actually doing.
18. The experiment: a multi-hop RAG agent on MultiHop-RAG.
19. Three prompts, one search loop, one downstream metric (answer-match accuracy).
20. Baseline behavior (69.5%; closed-book side-note 71.0% but 0% on nulls).
21. After MIPROv2 (86.5%, +17.0) — and where the gains landed.
22. What do you think the optimized prompt looks like?
23. The optimized prompt (the "undercover analyst" reveal + 4 demos/module).
24. How did it get there?
25. Live replay: watch the agent make better decisions.
26. What the replay taught me (incl. the honest null-query regression).
27. How to try this yourself.
28. The bigger lesson / Q&A.

## Visual direction

- Modern technical-conference aesthetic.
- Prefer diagrams, code, prompt diffs, execution traces, and result numbers over stock AI imagery.
- Use progressive disclosure to make the prompt grow across Act 1.
- Give the orchestrator, query-generation, and answer-generation modules consistent visual identities; carry them through the loop diagram and the replay.
- Make the optimized-prompt reveal a diff-style moment: hand-written instruction on the left, MIPROv2's rewritten instruction + attached demos on the right.
- Explain Bayesian optimization visually, not with dense equations.
- Let the live replay application become the main visual during the demo.
- Use one dominant result per slide where possible (e.g. the +17.0 headline; then a small-multiples panel for the four question types).

## Inputs from the speaker — resolved from the demo codebase

- Dataset name: **MultiHop-RAG** (news QA). ✔
- Baseline vs. optimized scores: **69.5% → 86.5%** answer-match accuracy (agent → optimized); closed-book baseline **71.0%**. ✔ (These are accuracy, not F1.)
- Split those numbers belong to: **held-out test** (n=200). ✔
- Metric definition: exact / whole-word-containment-either-direction / yes-no-polarity match; aggregated as % accuracy. ✔
- Split sizes: **200 train / 100 val / 200 test**, seeded, stratified by question type. ✔
- Models: task `deepseek-v4-flash` (thinking off), proposal `deepseek-v4-pro` (thinking on), DeepSeek API. ✔ (Confirm these identifiers are safe to show publicly before putting them on a slide.)
- MIPROv2 config: `auto="medium"`, optimizes instructions + demos for all 3 predictors. ✔
- Optimized prompt text: available in the compiled program (the `gen_query` "undercover analyst" instruction; `generate_answer` "meticulous analyst" persona; `decide` fact-decomposition checklist; 4 demos each). ✔

## Still genuinely needed from the speaker

- Confirmation that the DeepSeek model identifiers may be disclosed publicly.
- Details of the production (workplace) system to the extent they can be shared — it is not in this repo, so its 96%→100% figure cannot be reproduced here.
- Screenshots / video of the live replay application (the repo builds standalone HTML replays under `artifacts/demos/`).
- One or two representative test questions where the optimized trajectory is visibly better — good candidates are comparison/temporal questions the baseline got wrong and the optimized agent got right (many exist in the eval records).

## Technical sources

Prefer primary sources:
- Official MIPROv2 docs: https://dspy.ai/api/optimizers/MIPROv2/
- DSPy optimizer overview: https://dspy.ai/learn/optimization/optimizers/
- Original MIPRO paper: https://arxiv.org/abs/2406.11695
- DSPy project: https://dspy.ai/
- MultiHop-RAG benchmark: https://github.com/yixuantt/MultiHop-RAG
