"""Build a full query-by-query report comparing the three systems.

Reads the per-example eval JSONs written by evaluate.py and emits:
  - artifacts/reports/report.md   : markdown, full 200-row breakdown
  - artifacts/reports/report.html : standalone, color-coded, filterable in the browser
"""

import html
import json
from collections import defaultdict

import _bootstrap  # noqa: F401

from mipro_demo.paths import EVALUATIONS_DIR, REPORTS_DIR

SYSTEMS = [
    ("baseline_no_tool", EVALUATIONS_DIR / "baseline_no_tool.json", "No-tool"),
    ("baseline_agent", EVALUATIONS_DIR / "baseline_agent.json", "Hand-prompted agent"),
    ("optimized", EVALUATIONS_DIR / "optimized.json", "MIPROv2 optimized"),
]
TYPE_ORDER = ["comparison_query", "inference_query", "null_query", "temporal_query"]


def load():
    recs = {}
    for key, path, _ in SYSTEMS:
        recs[key] = {r["question"]: r for r in json.load(open(path, encoding="utf-8"))["records"]}
    questions = list(recs[SYSTEMS[0][0]].keys())
    return recs, questions


def summarize(recs, questions):
    """overall + per-type accuracy for each system"""
    out = {}
    for key, _, _ in SYSTEMS:
        by_type = defaultdict(lambda: [0, 0])
        total = 0
        for q in questions:
            r = recs[key][q]
            by_type[r["question_type"]][0] += r["correct"]
            by_type[r["question_type"]][1] += 1
            total += r["correct"]
        out[key] = {
            "overall": total / len(questions) * 100,
            "by_type": {t: (c / n * 100 if n else 0, n) for t, (c, n) in by_type.items()},
        }
    return out


def build_markdown(recs, questions, summ):
    keys = [k for k, _, _ in SYSTEMS]
    labels = {k: lbl for k, _, lbl in SYSTEMS}
    L = []
    L.append("# MultiHop-RAG — full comparison report\n")
    L.append("Test set: 200 questions. Metric: normalized exact match / whole-word containment.\n")

    # summary
    L.append("## Overall\n")
    L.append("| system | overall | " + " | ".join(TYPE_ORDER) + " |")
    L.append("|---|---|" + "---|" * len(TYPE_ORDER))
    for k in keys:
        cells = [f"{summ[k]['by_type'].get(t, (0, 0))[0]:.1f}%" for t in TYPE_ORDER]
        L.append(f"| {labels[k]} | **{summ[k]['overall']:.1f}%** | " + " | ".join(cells) + " |")
    L.append("")

    # agreement stats
    all_wrong = sum(1 for q in questions if not any(recs[k][q]["correct"] for k in keys))
    only_opt = sum(
        1 for q in questions
        if recs["optimized"][q]["correct"] and not recs["baseline_agent"][q]["correct"]
    )
    opt_lost = sum(
        1 for q in questions
        if not recs["optimized"][q]["correct"] and recs["baseline_agent"][q]["correct"]
    )
    L.append("## Where optimization moved the needle (vs hand-prompted agent)\n")
    L.append(f"- Questions optimized got right that the agent baseline got wrong: **{only_opt}**")
    L.append(f"- Questions optimized got wrong that the agent baseline got right: **{opt_lost}**")
    L.append(f"- Net gain: **+{only_opt - opt_lost}** questions")
    L.append(f"- Questions all three systems missed: **{all_wrong}**\n")

    # per-question, grouped by type
    L.append("## Query-by-query breakdown\n")
    L.append("✓ = correct, ✗ = wrong. Predictions truncated to 60 chars.\n")
    for t in TYPE_ORDER:
        qs = [q for q in questions if recs[keys[0]][q]["question_type"] == t]
        L.append(f"### {t} ({len(qs)} questions)\n")
        L.append("| # | question | gold | No-tool | Agent | Optimized |")
        L.append("|---|---|---|---|---|---|")
        for i, q in enumerate(qs, 1):
            gold = recs[keys[0]][q]["gold"]
            cells = []
            for k in keys:
                r = recs[k][q]
                mark = "✓" if r["correct"] else "✗"
                pred = str(r["predicted"]).replace("|", "\\|").replace("\n", " ")[:60]
                cells.append(f"{mark} {pred}")
            qt = q.replace("|", "\\|")[:90]
            gt = str(gold).replace("|", "\\|")[:40]
            L.append(f"| {i} | {qt} | {gt} | {cells[0]} | {cells[1]} | {cells[2]} |")
        L.append("")
    return "\n".join(L)


def build_html(recs, questions, summ):
    keys = [k for k, _, _ in SYSTEMS]
    labels = {k: lbl for k, _, lbl in SYSTEMS}

    def cell(r):
        ok = r["correct"]
        pred = html.escape(str(r["predicted"]))
        cls = "ok" if ok else "no"
        mark = "✓" if ok else "✗"
        return f'<td class="{cls}"><span class="m">{mark}</span> {pred}</td>'

    rows = []
    for i, q in enumerate(questions, 1):
        base = recs[keys[0]][q]
        pattern = "".join("1" if recs[k][q]["correct"] else "0" for k in keys)
        tds = "".join(cell(recs[k][q]) for k in keys)
        rows.append(
            f'<tr data-type="{base["question_type"]}" data-pat="{pattern}">'
            f'<td class="idx">{i}</td>'
            f'<td class="qt">{base["question_type"].replace("_query","")}</td>'
            f'<td class="q">{html.escape(q)}</td>'
            f'<td class="gold">{html.escape(str(base["gold"]))}</td>'
            f"{tds}</tr>"
        )

    sum_rows = []
    for k in keys:
        cells = "".join(f"<td>{summ[k]['by_type'].get(t,(0,0))[0]:.1f}%</td>" for t in TYPE_ORDER)
        sum_rows.append(
            f"<tr><td>{labels[k]}</td><td class='big'>{summ[k]['overall']:.1f}%</td>{cells}</tr>"
        )

    type_opts = "".join(f'<option value="{t}">{t}</option>' for t in TYPE_ORDER)
    return f"""<!doctype html><html><head><meta charset="utf-8">
<title>MultiHop-RAG — full report</title>
<style>
 body{{font:14px/1.5 -apple-system,Segoe UI,Roboto,sans-serif;margin:24px;color:#1a1a1a}}
 h1{{margin:0 0 4px}} .sub{{color:#666;margin-bottom:20px}}
 table{{border-collapse:collapse;width:100%;margin-bottom:28px}}
 th,td{{border:1px solid #ddd;padding:6px 8px;vertical-align:top;text-align:left}}
 th{{background:#f4f4f6;position:sticky;top:0}}
 .summary td.big{{font-weight:700;font-size:16px}}
 .summary tr td:first-child{{font-weight:600}}
 td.ok{{background:#e7f6ec}} td.no{{background:#fdecec}}
 td.ok .m{{color:#137a35;font-weight:700}} td.no .m{{color:#c0392b;font-weight:700}}
 td.idx{{color:#999;text-align:right}} td.qt{{color:#555;white-space:nowrap;font-size:12px}}
 td.q{{max-width:420px}} td.gold{{font-weight:600;white-space:nowrap}}
 .controls{{margin-bottom:12px}} select,button{{padding:6px 10px;font-size:13px;margin-right:8px}}
 .legend{{font-size:12px;color:#666;margin-left:8px}}
</style></head><body>
<h1>MultiHop-RAG — full comparison report</h1>
<div class="sub">200-question held-out test set · metric: normalized exact match / whole-word containment · DeepSeek v4-flash</div>

<h2>Overall &amp; per question-type</h2>
<table class="summary"><thead><tr><th>system</th><th>overall</th>{"".join(f"<th>{t}</th>" for t in TYPE_ORDER)}</tr></thead>
<tbody>{"".join(sum_rows)}</tbody></table>

<h2>Query-by-query breakdown</h2>
<div class="controls">
 <label>type: <select id="ftype"><option value="">all</option>{type_opts}</select></label>
 <button onclick="setPat('')">all</button>
 <button onclick="setPat('001')">only optimized correct</button>
 <button onclick="setPat('110')">both baselines correct, opt wrong</button>
 <button onclick="setPat('000')">all wrong</button>
 <span class="legend" id="count"></span>
</div>
<table id="grid"><thead><tr>
 <th>#</th><th>type</th><th>question</th><th>gold</th>
 <th>No-tool</th><th>Agent</th><th>Optimized</th>
</tr></thead><tbody>
{"".join(rows)}
</tbody></table>
<script>
 let pat='';
 function apply(){{
   const t=document.getElementById('ftype').value;
   let shown=0;
   document.querySelectorAll('#grid tbody tr').forEach(tr=>{{
     const okT=!t||tr.dataset.type===t;
     const okP=!pat||tr.dataset.pat===pat;
     const v=okT&&okP; tr.style.display=v?'':'none'; if(v)shown++;
   }});
   document.getElementById('count').textContent=shown+' shown';
 }}
 function setPat(p){{pat=p;apply();}}
 document.getElementById('ftype').addEventListener('change',apply);
 apply();
</script>
</body></html>"""


def main():
    recs, questions = load()
    summ = summarize(recs, questions)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(REPORTS_DIR / "report.md", "w", encoding="utf-8") as f:
        f.write(build_markdown(recs, questions, summ))
    with open(REPORTS_DIR / "report.html", "w", encoding="utf-8") as f:
        f.write(build_html(recs, questions, summ))
    print(f"wrote {REPORTS_DIR / 'report.md'} and {REPORTS_DIR / 'report.html'}")


if __name__ == "__main__":
    main()
