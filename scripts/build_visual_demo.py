"""Build a standalone visual replay of the latest MIPROv2 run.

The generated HTML embeds all replay data, so it can be opened directly from
disk without a web server. The parser intentionally treats the completed
optimization log and evaluation JSON files as the source of truth.
"""

from __future__ import annotations

import ast
import html
import json
import re
from collections import OrderedDict

import _bootstrap  # noqa: F401

from mipro_demo.paths import (
    DEMO_DATA_DIR,
    DEMOS_DIR,
    EVALUATIONS_DIR,
    OPTIMIZED_PROGRAM_PATH,
    RUNS_DIR,
    TRACES_DIR,
)

RUN_LOG = RUNS_DIR / "legacy" / "run_v3_log.txt"
COMPILED = OPTIMIZED_PROGRAM_PATH
REPLAY_JSON = DEMO_DATA_DIR / "mipro_replay_data.json"
REPLAY_HTML = DEMOS_DIR / "mipro_replay.html"

MODULES = [
    (0, "decide", "Decide", "Should the agent search again or answer?"),
    (1, "gen_query", "Search query", "What single missing fact should retrieval target?"),
    (2, "generate_answer", "Answer", "What answer is supported by the accumulated evidence?"),
]


def clean_log_lines(text: str) -> list[str]:
    prefix = re.compile(
        r"^\d{4}/\d{2}/\d{2} \d{2}:\d{2}:\d{2} INFO "
        r"dspy\.teleprompt\.mipro_optimizer_v2: ?"
    )
    return [prefix.sub("", line) for line in text.splitlines()]


def parse_instruction_candidates(text: str) -> dict[int, list[str]]:
    """Parse the six logged instruction candidates for each predictor."""
    lines = clean_log_lines(text)
    candidates: dict[int, list[str]] = {0: [], 1: [], 2: []}
    predictor: int | None = None
    current_id: int | None = None
    current: list[str] = []

    def flush() -> None:
        nonlocal current_id, current
        if predictor is not None and current_id is not None:
            value = "\n".join(current).strip()
            while len(candidates[predictor]) <= current_id:
                candidates[predictor].append("")
            candidates[predictor][current_id] = value
        current_id, current = None, []

    for line in lines:
        heading = re.fullmatch(r"Proposed Instructions for Predictor (\d+):", line.strip())
        if heading:
            flush()
            predictor = int(heading.group(1))
            continue
        if predictor is None:
            continue
        if "==> STEP 3:" in line:
            flush()
            predictor = None
            continue
        item = re.match(r"^(\d+):\s*(.*)$", line)
        if item and int(item.group(1)) <= 5:
            flush()
            current_id = int(item.group(1))
            current = [item.group(2)]
        elif current_id is not None:
            current.append(line)
    flush()

    for pred, values in candidates.items():
        if len(values) != 6 or any(not value for value in values):
            raise ValueError(f"Could not recover six instruction candidates for predictor {pred}")
    return candidates


def parse_trials(text: str) -> tuple[list[dict], list[dict]]:
    """Recover minibatch trials and periodic full evaluations in log order."""
    score_re = re.compile(
        r"Score: ([\d.]+) on minibatch of size (\d+) with parameters (\[.*\])\."
    )
    param_re = re.compile(r"Predictor (\d+): (Instruction|Few-Shot Set) (\d+)")
    default_re = re.compile(r"Default program score: ([\d.]+)")
    full_scores_re = re.compile(r"Full eval scores so far: (\[[\d., ]+\])")

    trials: list[dict] = []
    full_evals: list[dict] = []
    scores_by_config: OrderedDict[tuple[int, ...], list[float]] = OrderedDict()
    fully_evaluated: set[tuple[int, ...]] = set()
    pending_full: tuple[int, ...] | None = None
    last_full_count = 0

    for raw_line in text.splitlines():
        line = re.sub(r"\x1b\[[0-9;]*m", "", raw_line)
        default = default_re.search(line)
        if default and not full_evals:
            full_evals.append(
                {
                    "index": 0,
                    "after_trial": 0,
                    "score": float(default.group(1)),
                    "config": [0, 0, 0, 0, 0, 0],
                    "label": "Default program",
                }
            )
            fully_evaluated.add((0, 0, 0, 0, 0, 0))
            last_full_count = 1

        match = score_re.search(line)
        if match:
            raw_params = ast.literal_eval(match.group(3))
            config = [0] * 6
            for raw_param in raw_params:
                parsed = param_re.fullmatch(raw_param)
                if not parsed:
                    raise ValueError(f"Unrecognized trial parameter: {raw_param}")
                predictor = int(parsed.group(1))
                offset = 0 if parsed.group(2) == "Instruction" else 1
                config[predictor * 2 + offset] = int(parsed.group(3))
            score = float(match.group(1))
            trial = {
                "index": len(trials) + 1,
                "score": score,
                "batch_size": int(match.group(2)),
                "config": config,
            }
            trials.append(trial)
            scores_by_config.setdefault(tuple(config), []).append(score)

        if "Doing full eval on next top averaging program" in line:
            available = [
                (sum(values) / len(values), config)
                for config, values in scores_by_config.items()
                if config not in fully_evaluated
            ]
            if not available:
                raise ValueError("Full evaluation appeared before a candidate was available")
            # max() preserves insertion order for equal averages because config is not
            # part of the comparison key, matching the optimizer utility's behavior.
            pending_full = max(available, key=lambda item: item[0])[1]

        full_scores = full_scores_re.search(line)
        if full_scores and pending_full is not None:
            trajectory = ast.literal_eval(full_scores.group(1))
            if len(trajectory) > last_full_count:
                full_evals.append(
                    {
                        "index": len(full_evals),
                        "after_trial": len(trials),
                        "score": float(trajectory[-1]),
                        "config": list(pending_full),
                        "label": "Full validation",
                    }
                )
                fully_evaluated.add(pending_full)
                pending_full = None
                last_full_count = len(trajectory)

    if len(trials) != 43:
        raise ValueError(f"Expected 43 minibatch trials, recovered {len(trials)}")
    if len(full_evals) != 10:
        raise ValueError(f"Expected 10 full evaluations, recovered {len(full_evals)}")
    return trials, full_evals


def parse_bootstrap_counts(text: str) -> list[int | None]:
    counts: list[int | None] = [None, None]
    counts.extend(
        int(value)
        for value in re.findall(r"Bootstrapped (\d+) full traces", text)
    )
    return counts[:12]


def load_evaluations() -> tuple[dict, list[dict]]:
    paths = {
        "no_tool": EVALUATIONS_DIR / "baseline_no_tool.json",
        "agent": EVALUATIONS_DIR / "baseline_agent.json",
        "optimized": EVALUATIONS_DIR / "optimized.json",
    }
    payloads = {key: json.loads(path.read_text(encoding="utf-8")) for key, path in paths.items()}
    summaries = {key: value["summary"] for key, value in payloads.items()}

    baseline = {row["question"]: row for row in payloads["agent"]["records"]}
    optimized = {row["question"]: row for row in payloads["optimized"]["records"]}
    transitions = []
    for question, before in baseline.items():
        after = optimized[question]
        if before["correct"] != after["correct"]:
            transitions.append(
                {
                    "question": question,
                    "question_type": before["question_type"],
                    "gold": before["gold"],
                    "baseline": before["predicted"],
                    "optimized": after["predicted"],
                    "direction": "fixed" if after["correct"] else "regressed",
                    "baseline_searches": before["num_searches"],
                    "optimized_searches": after["num_searches"],
                }
            )
    return summaries, transitions


def build_data() -> dict:
    log_text = RUN_LOG.read_text(encoding="utf-8")
    compiled = json.loads(COMPILED.read_text(encoding="utf-8"))
    candidates = parse_instruction_candidates(log_text)
    trials, full_evals = parse_trials(log_text)
    summaries, transitions = load_evaluations()

    winner = max(full_evals, key=lambda item: item["score"])
    modules = []
    for index, key, label, purpose in MODULES:
        selected_instruction = winner["config"][index * 2]
        selected_demos = winner["config"][index * 2 + 1]
        final_instruction = compiled[key]["signature"]["instructions"]
        if final_instruction.strip() != candidates[index][selected_instruction].strip():
            raise ValueError(f"Winner instruction mismatch for {key}")
        modules.append(
            {
                "index": index,
                "key": key,
                "label": label,
                "purpose": purpose,
                "instructions": candidates[index],
                "selected_instruction": selected_instruction,
                "selected_demos": selected_demos,
                "final_demos": compiled[key].get("demos", []),
            }
        )

    fixed = sum(item["direction"] == "fixed" for item in transitions)
    regressed = sum(item["direction"] == "regressed" for item in transitions)
    trace_path = TRACES_DIR / "demo_traces.json"
    traces = json.loads(trace_path.read_text(encoding="utf-8")) if trace_path.exists() else []

    return {
        "meta": {
            "run": "v3",
            "optimizer": "MIPROv2",
            "mode": "medium",
            "train_size": 200,
            "validation_size": 100,
            "test_size": 200,
            "minibatch_size": 35,
            "num_trials": len(trials),
            "num_instruction_candidates": 6,
            "num_demo_candidates": 12,
            "search_space": (6 * 12) ** 3,
            "task_model": "deepseek-v4-flash",
            "proposal_model": "deepseek-v4-pro",
            "metric": "normalized answer match",
        },
        "bootstrap_counts": parse_bootstrap_counts(log_text),
        "modules": modules,
        "trials": trials,
        "full_evals": full_evals,
        "winner": winner,
        "summaries": summaries,
        "movement": {"fixed": fixed, "regressed": regressed},
        "transitions": transitions,
        "traces": traces,
    }


HTML_TEMPLATE = r'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>MIPROv2 — Optimization Replay</title>
<style>
:root{--ink:#17202a;--muted:#647180;--paper:#f4f1ea;--panel:#fffdf8;--line:#d9d4c8;--blue:#176b87;--orange:#d7652d;--purple:#7255a3;--green:#2b8358;--red:#c84b45;--yellow:#e7ad32;--shadow:0 18px 55px rgba(29,34,38,.09)}
*{box-sizing:border-box} body{margin:0;background:var(--paper);color:var(--ink);font:14px/1.45 "Segoe UI",Arial,sans-serif} button{font:inherit}
.shell{min-height:100vh;display:grid;grid-template-rows:auto auto 1fr}.top{padding:22px 30px 18px;display:flex;align-items:flex-end;justify-content:space-between;border-bottom:1px solid var(--line);background:rgba(255,253,248,.88)}
.eyebrow{text-transform:uppercase;letter-spacing:.16em;font-size:11px;font-weight:700;color:var(--orange)} h1{margin:2px 0 0;font:600 28px/1.1 Georgia,serif}.runmeta{text-align:right;color:var(--muted);font-size:12px}.runmeta strong{color:var(--ink)}
.stagebar{display:flex;gap:6px;padding:10px 30px;border-bottom:1px solid var(--line);background:#ebe7dd;overflow:auto}.stage{border:0;background:transparent;color:var(--muted);padding:8px 12px;border-radius:999px;white-space:nowrap;cursor:pointer}.stage.active{background:var(--ink);color:white}.stage .n{display:inline-grid;place-items:center;width:20px;height:20px;border-radius:50%;background:rgba(255,255,255,.15);margin-right:6px;font-size:11px}
.workspace{display:grid;grid-template-columns:230px minmax(0,1fr) 250px;gap:16px;padding:16px 22px 24px;min-height:0}.rail,.facts,.scene{background:var(--panel);border:1px solid var(--line);border-radius:15px;box-shadow:var(--shadow)}.rail,.facts{padding:18px}.scene{padding:24px;min-height:670px;overflow:hidden;position:relative}
h2{font:600 25px/1.2 Georgia,serif;margin:0 0 7px}.lead{color:var(--muted);max-width:780px;margin:0 0 22px}.section-label{text-transform:uppercase;letter-spacing:.12em;font-size:10px;font-weight:800;color:var(--muted);margin-bottom:10px}
.pipe{display:grid;gap:8px}.pipe-node{padding:11px;border:1px solid var(--line);border-left:4px solid var(--blue);border-radius:9px;background:white}.pipe-node small{display:block;color:var(--muted);margin-top:3px}.arrow{text-align:center;color:var(--muted)}.lock{margin-top:18px;padding:11px;border-radius:9px;background:#eef0ef;color:#46515b;font-size:12px}
.fact-grid{display:grid;gap:11px}.fact{border-bottom:1px solid var(--line);padding-bottom:9px}.fact:last-child{border:0}.fact span{display:block;color:var(--muted);font-size:11px}.fact strong{display:block;font-size:15px;margin-top:2px}.truth{margin-top:20px;padding:12px;border-left:4px solid var(--green);background:#eef7f1;font-size:12px}.truth b{display:block;margin-bottom:3px}
.cards{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}.card{background:white;border:1px solid var(--line);border-radius:12px;padding:15px}.card h3{margin:0 0 7px;font-size:15px}.card p{color:var(--muted);margin:0}.accent-blue{border-top:4px solid var(--blue)}.accent-orange{border-top:4px solid var(--orange)}.accent-purple{border-top:4px solid var(--purple)}
.flow{display:flex;align-items:center;gap:10px;margin:30px auto;max-width:850px}.flowbox{flex:1;min-height:96px;display:grid;place-items:center;text-align:center;padding:12px;border:1px solid var(--line);background:white;border-radius:12px}.flowbox.task{border-color:var(--blue)}.flowbox.metric{border-color:var(--green)}.flowarrow{font-size:22px;color:var(--muted)}
.dataset{display:grid;grid-template-columns:2fr 1fr 2fr;gap:14px;margin-top:28px}.dataset .block{padding:18px;border-radius:12px;text-align:center}.train{background:#fff4d8;border:1px solid #e8c773}.val{background:#eee8f7;border:1px solid #b7a3d5}.test{background:#f5e5e3;border:1px dashed var(--red);position:relative}.seal{font-size:24px}.big{font:600 32px/1 Georgia,serif}
.bootstrap-demo{display:grid;grid-template-columns:1fr 48px 1.2fr 48px 1fr;align-items:center;gap:8px}.question-card,.trace-card,.metric-card{padding:16px;border-radius:12px;background:white;border:1px solid var(--line)}.trace-card{border-left:4px solid var(--blue)}.trace-step{padding:7px 0;border-bottom:1px dashed var(--line)}.trace-step:last-child{border:0}.metric-card{text-align:center;border-color:var(--green)}.pass{font-size:28px;color:var(--green)}
.shelves{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-top:24px}.shelf{padding:14px;background:#efede7;border-radius:12px}.demo-stack{display:grid;grid-template-columns:repeat(6,1fr);gap:5px;margin-top:10px}.demo-chip{aspect-ratio:1;display:grid;place-items:center;background:white;border:1px solid var(--line);border-radius:6px;font-size:10px}.demo-chip.boot{border-color:var(--green);color:var(--green)}
.grounding{display:grid;grid-template-columns:1fr 80px 1fr;gap:16px;align-items:center}.inputs{display:grid;gap:8px}.input-card{padding:10px 12px;border:1px solid var(--line);background:white;border-radius:9px}.proposer{padding:24px;border:2px solid var(--orange);border-radius:16px;text-align:center;background:#fff7f1}.proposer .model{font-weight:700;color:var(--orange)}
.module-tabs{display:flex;gap:7px;margin:20px 0 12px}.module-tab{border:1px solid var(--line);background:white;padding:7px 11px;border-radius:999px;cursor:pointer}.module-tab.active{background:var(--orange);border-color:var(--orange);color:white}.candidate-list{display:grid;grid-template-columns:repeat(3,1fr);gap:9px}.candidate{height:145px;overflow:hidden;padding:11px;background:white;border:1px solid var(--line);border-radius:10px;cursor:pointer;position:relative}.candidate.selected{border:2px solid var(--green);background:#f2f8f3}.candidate .id{font-weight:800;color:var(--purple)}.candidate .tag{position:absolute;right:8px;top:8px;background:var(--green);color:white;border-radius:999px;padding:2px 7px;font-size:9px}.candidate p{font-size:11px;color:var(--muted);margin:7px 0;display:-webkit-box;-webkit-line-clamp:6;-webkit-box-orient:vertical;overflow:hidden}
.space{display:grid;grid-template-columns:1fr 1fr;gap:18px}.config-table{width:100%;border-collapse:collapse;background:white}.config-table th,.config-table td{border:1px solid var(--line);padding:9px;text-align:left}.config-table th{background:#efede7}.choice{display:inline-block;background:#eee8f7;color:var(--purple);font-weight:700;border-radius:5px;padding:3px 6px;margin-right:3px}.trialbox{padding:15px;border:1px solid var(--line);border-radius:12px;background:white}.trialhead{display:flex;justify-content:space-between;align-items:center}.score{font:600 28px Georgia,serif;color:var(--purple)}.controls{display:flex;gap:8px;align-items:center;margin:14px 0}.controls button{border:0;border-radius:8px;background:var(--ink);color:white;padding:7px 11px;cursor:pointer}.controls input{flex:1}.chart{width:100%;height:260px;background:white;border:1px solid var(--line);border-radius:12px}.legend{display:flex;gap:16px;color:var(--muted);font-size:11px;margin-top:7px}.dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:4px}.dot.mb{background:#a9a4b0}.dot.full{background:var(--purple);transform:rotate(45deg);border-radius:1px}.dot.best{background:var(--green)}
.winner-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:13px}.winner-card{background:white;border:2px solid var(--green);border-radius:13px;padding:15px}.winner-card .combo{font:600 22px Georgia,serif;color:var(--green);margin:8px 0}.prompt-preview{font-size:11px;color:var(--muted);max-height:145px;overflow:auto;white-space:pre-wrap}.trajectory{display:flex;gap:8px;align-items:end;height:155px;margin-top:20px;padding:12px;background:white;border:1px solid var(--line);border-radius:12px}.bar-mini{flex:1;min-width:20px;background:var(--purple);border-radius:5px 5px 0 0;position:relative}.bar-mini.best{background:var(--green)}.bar-mini span{position:absolute;top:-18px;width:100%;text-align:center;font-size:10px}
.result-bars{display:grid;gap:14px;margin:22px 0}.result-row{display:grid;grid-template-columns:180px 1fr 55px;gap:10px;align-items:center}.track{height:26px;background:#e8e4db;border-radius:6px;overflow:hidden}.fill{height:100%;background:var(--blue);transition:width .8s}.result-row.opt .fill{background:var(--green)}.result-row strong{text-align:right}.movement{display:grid;grid-template-columns:1fr 1fr;gap:14px}.move{padding:16px;border-radius:12px;text-align:center}.move.good{background:#eaf5ee;color:var(--green)}.move.bad{background:#f9e9e7;color:var(--red)}.move .num{font:600 33px Georgia,serif}.type-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:9px;margin-top:16px}.type{background:white;border:1px solid var(--line);border-radius:9px;padding:11px}.type b{display:block;font-size:18px;color:var(--green)}
.example-list{display:grid;gap:8px;max-height:450px;overflow:auto}.example{padding:12px;border:1px solid var(--line);border-radius:10px;background:white;cursor:pointer}.example.fixed{border-left:4px solid var(--green)}.example.regressed{border-left:4px solid var(--red)}.example .q{font-weight:600}.answers{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:8px;font-size:11px}.answers div{padding:7px;background:#f2f0ea;border-radius:6px}.trace-empty{padding:24px;border:1px dashed var(--line);border-radius:12px;text-align:center;color:var(--muted)}
.trace-compare{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:15px}.trace-lane{border:1px solid var(--line);border-radius:11px;padding:13px;background:white}.trace-lane.optimized{border-top:4px solid var(--green)}.trace-lane.baseline{border-top:4px solid var(--blue)}.hop{margin-top:10px;padding:10px;border-radius:8px;background:#f2f0ea}.hop .query{font-weight:700;color:var(--purple)}.evidence{margin-top:7px;padding-top:7px;border-top:1px dashed var(--line);font-size:11px;color:var(--muted)}.trace-card-button{cursor:pointer}.trace-card-button:hover{border-color:var(--green)}
.modal{display:none;position:fixed;inset:0;background:rgba(18,24,30,.72);z-index:10;padding:5vh 8vw}.modal.open{display:block}.modal-card{height:90vh;background:var(--panel);border-radius:15px;padding:22px;overflow:auto;position:relative}.close{position:absolute;right:16px;top:13px;border:0;background:var(--ink);color:white;border-radius:50%;width:30px;height:30px;cursor:pointer}.full-prompt{white-space:pre-wrap;font:13px/1.5 Consolas,monospace;margin-top:16px}
@media(max-width:1050px){.workspace{grid-template-columns:190px 1fr}.facts{display:none}.cards,.winner-grid{grid-template-columns:1fr}.candidate-list{grid-template-columns:repeat(2,1fr)}}
@media(max-width:720px){.workspace{display:block;padding:10px}.rail{display:none}.scene{min-height:700px}.top{padding:16px}.runmeta{display:none}.stagebar{padding:8px}.bootstrap-demo,.grounding,.space{display:block}.bootstrap-demo>*{margin-bottom:10px}.flowarrow{transform:rotate(90deg)}.shelves,.movement,.type-grid,.candidate-list{grid-template-columns:1fr}.dataset{grid-template-columns:1fr}.result-row{grid-template-columns:120px 1fr 45px}}
</style>
</head>
<body>
<div class="shell">
  <header class="top"><div><div class="eyebrow">Recorded compiler run · v3</div><h1>MIPROv2 Optimization Replay</h1></div><div class="runmeta">Model weights <strong>locked</strong><br>Data source <strong>actual run artifacts</strong></div></header>
  <nav class="stagebar" id="stagebar"></nav>
  <main class="workspace">
    <aside class="rail"><div class="section-label">Program stays fixed</div><div class="pipe">
      <div class="pipe-node"><b>Decide</b><small>search or answer</small></div><div class="arrow">↓</div>
      <div class="pipe-node"><b>Generate query</b><small>one missing fact</small></div><div class="arrow">↓</div>
      <div class="pipe-node" style="border-left-color:#8b949d"><b>Chroma retrieval</b><small>not optimized</small></div><div class="arrow">↓</div>
      <div class="pipe-node"><b>Generate answer</b><small>evidence only</small></div>
    </div><div class="lock">🔒 DeepSeek v4 Flash<br><b>No weight updates</b></div></aside>
    <section class="scene" id="scene"></section>
    <aside class="facts" id="facts"></aside>
  </main>
</div>
<div class="modal" id="modal"><div class="modal-card"><button class="close" onclick="closeModal()">×</button><div id="modalBody"></div></div></div>
<script>
const DATA=__REPLAY_DATA__;
const STAGES=[['Setup','Define the problem'],['Bootstrap','Discover demos'],['Propose','Generate instructions'],['Search','Bayesian trials'],['Select','Compile winner'],['Test','Held-out proof'],['Examples','Behavior changes']];
let stage=0,moduleTab=0,trialIndex=0,timer=null;
const $=s=>document.querySelector(s); const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function renderNav(){ $('#stagebar').innerHTML=STAGES.map((s,i)=>`<button class="stage ${i===stage?'active':''}" onclick="go(${i})"><span class="n">${i}</span>${s[0]}</button>`).join(''); }
function go(i){stage=i;stopPlay();renderNav();render();}
function facts(title,rows,truth){$('#facts').innerHTML=`<div class="section-label">${title}</div><div class="fact-grid">${rows.map(r=>`<div class="fact"><span>${r[0]}</span><strong>${r[1]}</strong></div>`).join('')}</div><div class="truth"><b>What this means</b>${truth}</div>`}
function render(){const f=[setup,bootstrap,propose,search,selectWinner,test,examples];f[stage]();}
function setup(){
 $('#scene').innerHTML=`<h2>A black-box prompt optimization problem</h2><p class="lead">MIPROv2 receives a fixed LM program, labeled data, and one end-to-end metric. It can replace each predictor's instruction and few-shot demonstrations—but it cannot change the program's Python control flow or model weights.</p>
 <div class="cards"><div class="card accent-blue"><h3>Student program</h3><p>Three LM predictors coordinate multi-hop retrieval and answering.</p></div><div class="card accent-orange"><h3>Proposal model</h3><p>${DATA.meta.proposal_model} creates grounded instruction alternatives.</p></div><div class="card accent-purple"><h3>Search controller</h3><p>Multivariate TPE chooses categorical prompt configurations.</p></div></div>
 <div class="flow"><div class="flowbox task"><b>Question</b></div><div class="flowarrow">→</div><div class="flowbox task"><b>Entire agent trajectory</b><small>decisions · queries · retrieval · answer</small></div><div class="flowarrow">→</div><div class="flowbox metric"><b>One global score</b><small>${DATA.meta.metric}</small></div></div>
 <div class="dataset"><div class="block train"><div class="big">${DATA.meta.train_size}</div><b>training questions</b><br><small>build candidate demos and summaries</small></div><div class="block val"><div class="big">${DATA.meta.validation_size}</div><b>validation</b><br><small>choose prompts</small></div><div class="block test"><div class="seal">🔒</div><b>${DATA.meta.test_size} test questions</b><br><small>sealed until selection ends</small></div></div>`;
 facts('Run contract',[['Task model',DATA.meta.task_model],['Proposal model',DATA.meta.proposal_model],['Metric scope','Final answer only'],['Search space',DATA.meta.search_space.toLocaleString()+' configs']],`The optimizer never receives a separate score for Decide, Search Query, or Answer.`);
}
function bootstrap(){
 const shelf=m=>`<div class="shelf"><b>${m.label}</b><div class="demo-stack">${DATA.bootstrap_counts.map((n,i)=>`<div class="demo-chip ${n?'boot':''}" title="${n==null?'special candidate':n+' accepted full traces'}">D${i}</div>`).join('')}</div></div>`;
 $('#scene').innerHTML=`<h2>Stage 1 · Bootstrap candidate demonstrations</h2><p class="lead">The task model runs training questions through the whole original agent. A trace becomes demonstration material only when its final answer passes the end-to-end metric.</p>
 <div class="bootstrap-demo"><div class="question-card"><div class="section-label">Training input</div><b>Multi-hop question</b><p>Requires claims from multiple news articles.</p></div><div class="flowarrow">→</div><div class="trace-card"><div class="trace-step">Decide → search</div><div class="trace-step">Generate focused query</div><div class="trace-step">Retrieve evidence</div><div class="trace-step">Generate final answer</div></div><div class="flowarrow">→</div><div class="metric-card"><div class="pass">✓</div><b>answer_match</b><br>keep module I/O</div></div>
 <div class="shelves">${DATA.modules.map(shelf).join('')}</div>
 <p class="lead" style="margin-top:16px">D0 and D1 are special zero-shot/labels-only candidates. The remaining shelves were formed by bootstrapping shuffled training samples; the recorded run accepted between one and four full traces per set.</p>`;
 facts('Recorded stage',[['Candidate sets','12 per predictor'],['Bootstrapped cap','4 traces'],['Labeled cap','4 examples'],['Acceptance signal','Global metric ✓']],`A successful full trajectory supplies local input/output demonstrations. A failed trajectory supplies none.`);
}
function propose(){
 const m=DATA.modules[moduleTab];
 $('#scene').innerHTML=`<h2>Stage 2 · Propose grounded instructions</h2><p class="lead">The proposal model creates a fixed pool of alternatives for each predictor. It sees task and program context—not validation trial scores.</p>
 <div class="grounding"><div class="inputs"><div class="input-card">Dataset summary</div><div class="input-card">Program code + module role</div><div class="input-card">Successful module demos</div><div class="input-card">Random exploration tip</div><div class="input-card">Original instruction</div></div><div class="flowarrow">→</div><div class="proposer"><div class="model">${DATA.meta.proposal_model}</div><h3>Grounded proposer</h3><p>Writes instruction candidates before search begins.</p></div></div>
 <div class="module-tabs">${DATA.modules.map((x,i)=>`<button class="module-tab ${i===moduleTab?'active':''}" onclick="moduleTab=${i};propose()">${x.label}</button>`).join('')}</div>
 <div class="candidate-list">${m.instructions.map((x,i)=>`<div class="candidate ${i===m.selected_instruction?'selected':''}" onclick="showPrompt(${moduleTab},${i})"><span class="id">I${i}</span>${i===0?'<small> original</small>':''}${i===m.selected_instruction?'<span class="tag">WINNER</span>':''}<p>${esc(x)}</p></div>`).join('')}</div>`;
 facts('Candidate pool',[['Current predictor',m.label],['Instruction slots','I0–I5'],['Original prompt','I0'],['Selected later','I'+m.selected_instruction]],`The six candidates are generated once. TPE later chooses among them; it does not rewrite them after each trial.`);
}
function showPrompt(mi,ii){const m=DATA.modules[mi];$('#modalBody').innerHTML=`<div class="eyebrow">${m.label} · Candidate I${ii}</div><h2>${ii===m.selected_instruction?'Selected instruction':'Instruction candidate'}</h2><div class="full-prompt">${esc(m.instructions[ii])}</div>`;$('#modal').classList.add('open')}
function closeModal(){$('#modal').classList.remove('open')}
function search(){
 const t=DATA.trials[trialIndex],c=t.config;
 $('#scene').innerHTML=`<h2>Stage 3 · Search joint prompt configurations</h2><p class="lead">Each TPE trial chooses one instruction and one demonstration set for every predictor, assembles the complete agent, and scores it on 35 randomly sampled validation questions.</p>
 <div class="space"><div><table class="config-table"><thead><tr><th>Predictor</th><th>Instruction</th><th>Demos</th></tr></thead><tbody>${DATA.modules.map((m,i)=>`<tr><td><b>${m.label}</b></td><td><span class="choice">I${c[i*2]}</span></td><td><span class="choice">D${c[i*2+1]}</span></td></tr>`).join('')}</tbody></table><div class="trialbox" style="margin-top:12px"><div class="trialhead"><div><div class="section-label">Minibatch trial</div><b>${t.index} of ${DATA.trials.length}</b></div><div class="score">${t.score.toFixed(2)}%</div></div><small>${t.batch_size} validation questions · end-to-end accuracy</small></div></div><div><svg class="chart" id="chart" viewBox="0 0 650 260"></svg><div class="legend"><span><i class="dot mb"></i>minibatch</span><span><i class="dot full"></i>full validation</span><span><i class="dot best"></i>best full score</span></div></div></div>
 <div class="controls"><button onclick="step(-1)">←</button><button id="play" onclick="togglePlay()">Play</button><input type="range" min="0" max="${DATA.trials.length-1}" value="${trialIndex}" oninput="trialIndex=+this.value;search()"><button onclick="step(1)">→</button></div>`;
 drawChart(trialIndex);
 facts('Current trial',[['Trial',t.index+' / '+DATA.trials.length],['Minibatch score',t.score.toFixed(2)+'%'],['Evaluated on',t.batch_size+' questions'],['Best full score',bestFullAt(t.index).toFixed(1)+'%']],`TPE sees only configuration IDs and observed scores. All three predictors receive one shared end-to-end result.`);
}
function bestFullAt(i){return Math.max(...DATA.full_evals.filter(x=>x.after_trial<=i).map(x=>x.score))}
function drawChart(limit){const svg=$('#chart'),W=650,H=260,p=32;const x=i=>p+i/(DATA.trials.length-1)*(W-2*p),y=v=>H-p-(v-65)/35*(H-2*p);let g='';[70,80,90,100].forEach(v=>g+=`<line x1="${p}" x2="${W-p}" y1="${y(v)}" y2="${y(v)}" stroke="#e2ded5"/><text x="5" y="${y(v)+4}" font-size="10" fill="#7a838c">${v}</text>`);DATA.trials.slice(0,limit+1).forEach((t,i)=>g+=`<circle cx="${x(i)}" cy="${y(t.score)}" r="3.2" fill="#a9a4b0"/>`);let pts=[];DATA.full_evals.filter(f=>f.after_trial<=limit+1).forEach(f=>{const xi=x(Math.max(0,f.after_trial-1)),yi=y(f.score);g+=`<rect x="${xi-4}" y="${yi-4}" width="8" height="8" transform="rotate(45 ${xi} ${yi})" fill="#7255a3"/>`;pts.push([xi,y(Math.max(...DATA.full_evals.filter(a=>a.after_trial<=f.after_trial).map(a=>a.score)))])});if(pts.length>1)g+=`<polyline points="${pts.map(p=>p.join(',')).join(' ')}" fill="none" stroke="#2b8358" stroke-width="3"/>`;svg.innerHTML=g}
function step(n){trialIndex=Math.max(0,Math.min(DATA.trials.length-1,trialIndex+n));search()}
function togglePlay(){if(timer){stopPlay();search();return}timer=setInterval(()=>{if(trialIndex>=DATA.trials.length-1){stopPlay();return}trialIndex++;search()},550);$('#play').textContent='Pause'}
function stopPlay(){if(timer){clearInterval(timer);timer=null}}
function selectWinner(){
 $('#scene').innerHTML=`<h2>Stage 4 · Compile the best fully evaluated program</h2><p class="lead">Minibatch leaders are periodically checked on all 100 validation questions. The highest full-validation configuration—not the highest minibatch dot—is returned.</p>
 <div class="winner-grid">${DATA.modules.map((m,i)=>`<div class="winner-card"><div class="section-label">${m.label}</div><div class="combo">I${m.selected_instruction} + D${m.selected_demos}</div><div class="prompt-preview">${esc(m.instructions[m.selected_instruction])}</div></div>`).join('')}</div>
 <div class="trajectory">${DATA.full_evals.map(f=>`<div class="bar-mini ${f.score===DATA.winner.score?'best':''}" style="height:${f.score}%"><span>${f.score}</span></div>`).join('')}</div><div class="legend"><span>Full-validation trajectory: ${DATA.full_evals.map(f=>f.score).join(' → ')}</span></div>`;
 facts('Winner',[['Validation score',DATA.winner.score.toFixed(1)+'%'],['Decide','I'+DATA.modules[0].selected_instruction+' / D'+DATA.modules[0].selected_demos],['Search query','I'+DATA.modules[1].selected_instruction+' / D'+DATA.modules[1].selected_demos],['Answer','I'+DATA.modules[2].selected_instruction+' / D'+DATA.modules[2].selected_demos]],`The output is the original DSPy program with selected instructions and demonstrations attached. MIPROv2 is not used at inference time.`);
}
function test(){
 const order=[['No-tool baseline',DATA.summaries.no_tool.overall,'no'],['Hand-prompted agent',DATA.summaries.agent.overall,'agent'],['MIPROv2 compiled',DATA.summaries.optimized.overall,'optimized']];const types=DATA.summaries.optimized.by_type;
 $('#scene').innerHTML=`<h2>Stage 5 · Open the held-out test set</h2><p class="lead">Only after prompt selection is complete do we evaluate the compiled program on the 200 sealed test questions.</p><div class="result-bars">${order.map((r,i)=>`<div class="result-row ${r[2]==='optimized'?'opt':''}"><span>${r[0]}</span><div class="track"><div class="fill" style="width:${r[1]}%"></div></div><strong>${r[1].toFixed(1)}%</strong></div>`).join('')}</div>
 <div class="movement"><div class="move good"><div class="num">+${DATA.movement.fixed}</div><b>baseline failures fixed</b></div><div class="move bad"><div class="num">−${DATA.movement.regressed}</div><b>baseline successes lost</b></div></div>
 <div class="type-grid">${Object.entries(types).map(([k,v])=>`<div class="type"><small>${k.replace('_query','')}</small><b>${v.accuracy.toFixed(1)}%</b><span>n=${v.n}</span></div>`).join('')}</div>`;
 facts('Held-out result',[['Compiled agent',DATA.summaries.optimized.overall.toFixed(1)+'%'],['Agent baseline',DATA.summaries.agent.overall.toFixed(1)+'%'],['Absolute lift','+'+(DATA.summaries.optimized.overall-DATA.summaries.agent.overall).toFixed(1)+' pts'],['Best fixed area','comparison +'+(DATA.summaries.optimized.by_type.comparison_query.accuracy-DATA.summaries.agent.by_type.comparison_query.accuracy).toFixed(1)]],`Test data never influenced candidate generation, TPE trials, or winner selection.`);
}
function examples(){
 const fixed=DATA.transitions.filter(x=>x.direction==='fixed').slice(0,20),lost=DATA.transitions.filter(x=>x.direction==='regressed').slice(0,8),items=[...fixed,...lost];
 $('#scene').innerHTML=`<h2>Behavior changes on individual questions</h2><p class="lead">These are real held-out transitions. Search counts show where the compiled prompts changed agent behavior; answers come directly from the latest evaluation JSON.</p>
 ${DATA.traces.length?renderTraces():`<div class="trace-empty"><b>Structured search-hop replay is not in the original evaluation file.</b><br>The cards below are still authentic answer and search-count comparisons. Run capture_demo_traces.py to add exact queries and retrieved evidence.</div>`}
 <div class="example-list" style="margin-top:14px">${items.map((x,i)=>`<div class="example ${x.direction}" onclick="showExample(${DATA.transitions.indexOf(x)})"><div class="q">${esc(x.question)}</div><div class="answers"><div><b>Hand agent · ${x.baseline_searches} searches</b><br>${esc(x.baseline)}</div><div><b>Compiled · ${x.optimized_searches} searches</b><br>${esc(x.optimized)}</div></div></div>`).join('')}</div>`;
 facts('Observed movement',[['Fixed',DATA.movement.fixed+' questions'],['Regressed',DATA.movement.regressed+' questions'],['Net change','+'+(DATA.movement.fixed-DATA.movement.regressed)],['Cards shown',items.length]],`Optimization changes a distribution of behaviors. It is a net improvement, not a guarantee on every question.`);
}
function renderTraces(){return `<div class="section-label" style="margin-top:18px">Captured search-path replays · click to inspect evidence</div><div class="cards">${DATA.traces.slice(0,3).map((t,i)=>`<div class="card trace-card-button" onclick="showTrace(${i})"><h3>${esc(t.question_type.replace('_query',''))}</h3><p>${esc(t.question)}</p><div class="answers"><div><b>Hand agent</b><br>${t.systems.baseline.num_searches} searches · ${t.systems.baseline.correct?'✓':'✗'} ${esc(t.systems.baseline.answer)}</div><div><b>Compiled</b><br>${t.systems.optimized.num_searches} searches · ${t.systems.optimized.correct?'✓':'✗'} ${esc(t.systems.optimized.answer)}</div></div></div>`).join('')}</div>`}
function traceLane(label,key,s){return `<div class="trace-lane ${key}"><div class="section-label">${label}</div><h3>${s.correct?'✓':'✗'} ${esc(s.answer)}</h3><small>${s.num_searches} searches</small>${s.hops.map((h,i)=>`<div class="hop"><small>Search ${i+1}${h.source_hint?' · source boost: '+esc(h.source_hint):''}</small><div class="query">${esc(h.query)}</div>${h.start_date||h.end_date?`<small>${esc(h.start_date||'any')} → ${esc(h.end_date||'any')}</small>`:''}${h.chunks.slice(0,2).map(c=>`<div class="evidence"><b>${esc(c.source)} · ${esc(c.title)}</b><br>${esc(c.excerpt)}</div>`).join('')}</div>`).join('')}</div>`}
function showTrace(i){const t=DATA.traces[i];$('#modalBody').innerHTML=`<div class="eyebrow">Captured held-out replay · ${esc(t.question_type)}</div><h2>${esc(t.question)}</h2><p><b>Gold:</b> ${esc(t.gold)}</p><div class="trace-compare">${traceLane('Hand-prompted agent','baseline',t.systems.baseline)}${traceLane('MIPROv2 compiled','optimized',t.systems.optimized)}</div>`;$('#modal').classList.add('open')}
function showExample(i){const x=DATA.transitions[i];$('#modalBody').innerHTML=`<div class="eyebrow">${esc(x.question_type)} · ${x.direction}</div><h2>${esc(x.question)}</h2><p><b>Gold:</b> ${esc(x.gold)}</p><div class="answers"><div><b>Hand-prompted agent</b><br>${esc(x.baseline)}<br><small>${x.baseline_searches} searches</small></div><div><b>MIPROv2 compiled</b><br>${esc(x.optimized)}<br><small>${x.optimized_searches} searches</small></div></div>`;$('#modal').classList.add('open')}
renderNav();render();
</script>
</body></html>'''


def main() -> None:
    DEMO_DATA_DIR.mkdir(parents=True, exist_ok=True)
    DEMOS_DIR.mkdir(parents=True, exist_ok=True)
    data = build_data()
    REPLAY_JSON.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    embedded = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    page = HTML_TEMPLATE.replace("__REPLAY_DATA__", embedded)
    REPLAY_HTML.write_text(page, encoding="utf-8")
    print(f"wrote {REPLAY_JSON} and {REPLAY_HTML}")
    print(
        f"recovered {len(data['trials'])} minibatch trials, "
        f"{len(data['full_evals'])} full evaluations, "
        f"winner={data['winner']['score']:.1f}%, test={data['summaries']['optimized']['overall']:.1f}%"
    )


if __name__ == "__main__":
    main()
