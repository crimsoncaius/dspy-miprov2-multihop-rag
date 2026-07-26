"""Build a standalone recorded replay of baseline vs. MIPROv2 agent behavior."""

from __future__ import annotations

import json

import _bootstrap  # noqa: F401

from mipro_demo.paths import DEMO_DATA_DIR, DEMOS_DIR, EVALUATIONS_DIR, TRACES_DIR

TRACE_PATH = TRACES_DIR / "demo_traces.json"
DATA_PATH = DEMO_DATA_DIR / "agent_comparison_data.json"
HTML_PATH = DEMOS_DIR / "agent_comparison_demo.html"

META = [
    {
        "slug": "institution",
        "title": "Finding the institution",
        "story": "Entity & cross-source targeting",
        "takeaway": "The compiled agent targeted the missing institution more directly and avoided anchoring on the Australian article.",
    },
    {
        "slug": "timing",
        "title": "Comparing publication timing",
        "story": "Temporal retrieval & evidence combination",
        "takeaway": "The compiled agent found both dated reports and combined them into a temporal comparison.",
    },
    {
        "slug": "workforce",
        "title": "Comparing workforce impact",
        "story": "Knowing when to keep searching",
        "takeaway": "The compiled agent continued searching for the second side of the comparison instead of answering prematurely.",
    },
]


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def build_payload() -> dict:
    traces = load_json(TRACE_PATH)
    baseline = load_json(EVALUATIONS_DIR / "baseline_agent.json")
    optimized = load_json(EVALUATIONS_DIR / "optimized.json")
    if len(traces) != 3:
        raise ValueError(f"Expected three demo traces, got {len(traces)}")

    b_records = {r["question"]: r for r in baseline["records"]}
    o_records = {r["question"]: r for r in optimized["records"]}
    common = b_records.keys() & o_records.keys()
    fixed = sum(not b_records[q]["correct"] and o_records[q]["correct"] for q in common)
    regressed = sum(b_records[q]["correct"] and not o_records[q]["correct"] for q in common)

    examples = []
    for trace, meta in zip(traces, META):
        trace = {**trace, **meta}
        for system_name in ("baseline", "optimized"):
            system = trace["systems"][system_name]
            events = system.get("events")
            if not events:
                raise ValueError(f"{meta['slug']} / {system_name} has no recorded events")
            searches = sum(event["type"] == "retrieval" for event in events)
            if searches != system["num_searches"]:
                raise ValueError(f"Search/event mismatch for {meta['slug']} / {system_name}")
            if events[-1].get("answer") != system["answer"]:
                raise ValueError(f"Answer/event mismatch for {meta['slug']} / {system_name}")
        examples.append(trace)

    b_summary, o_summary = baseline["summary"], optimized["summary"]
    if b_summary["n"] != o_summary["n"] or len(common) != b_summary["n"]:
        raise ValueError("Evaluation files do not describe the same held-out set")
    return {
        "label": "Recorded held-out replay",
        "captured": "2026-07-11",
        "aggregate": {
            "n": b_summary["n"],
            "baseline": b_summary["overall"],
            "optimized": o_summary["overall"],
            "gain": round(o_summary["overall"] - b_summary["overall"], 1),
            "fixed": fixed,
            "regressed": regressed,
            "net": fixed - regressed,
        },
        "examples": examples,
    }


def build_html(payload: dict) -> str:
    data = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    template = r'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>How Prompt Optimization Changes Agent Behavior</title>
<style>
:root{--paper:#f5f1e8;--card:#fffdf8;--ink:#202523;--muted:#686d68;--line:#d9d3c7;--blue:#2166a5;--blue-bg:#eaf3fb;--green:#19734a;--green-bg:#e7f4eb;--purple:#6c4ea1;--purple-bg:#f0eafa;--gold:#9a6a13;--gold-bg:#fbf1d8;--red:#b23b37;--shadow:0 12px 34px rgba(44,39,30,.08)}
*{box-sizing:border-box}html,body{max-width:100%;overflow-x:hidden}body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}.wrap{max-width:1240px;margin:auto;padding:28px 28px 48px}.top{display:flex;align-items:flex-start;justify-content:space-between;gap:24px;margin-bottom:22px}.eyebrow{font-size:12px;letter-spacing:.12em;text-transform:uppercase;font-weight:800;color:var(--purple)}h1{font-family:Georgia,serif;font-size:clamp(30px,4vw,52px);line-height:1.04;margin:8px 0 10px;max-width:800px}.subtitle{font-size:17px;color:var(--muted);margin:0}.badge{white-space:nowrap;border:1px solid #b9a7d6;background:var(--purple-bg);color:var(--purple);padding:8px 12px;border-radius:999px;font-weight:750;font-size:12px}.panel{background:var(--card);border:1px solid var(--line);border-radius:18px;box-shadow:var(--shadow)}
.selector{padding:16px;display:flex;gap:10px;align-items:stretch;margin-bottom:18px}.case{flex:1;border:1px solid var(--line);background:#faf8f2;border-radius:12px;padding:12px 14px;text-align:left;color:var(--ink);cursor:pointer}.case:hover,.case.active{border-color:var(--purple);background:var(--purple-bg)}.case b{display:block;margin-bottom:2px}.case span{font-size:12px;color:var(--muted)}button,select{font:inherit}.start{border:0;background:var(--ink);color:white;border-radius:12px;padding:0 22px;font-weight:750;cursor:pointer}
.question{padding:20px 22px;margin-bottom:18px;position:relative}.qmeta{display:flex;flex-wrap:wrap;justify-content:space-between;gap:12px;color:var(--muted);font-size:12px;text-transform:uppercase;letter-spacing:.08em;font-weight:750}.question h2{font-family:Georgia,serif;font-size:23px;line-height:1.35;margin:10px 0 0;overflow-wrap:anywhere}.gold{filter:blur(6px);user-select:none;transition:.3s}.gold.reveal{filter:none}.lanes{display:grid;grid-template-columns:1fr 1fr;gap:18px}.lane{min-width:0;min-height:480px;overflow:hidden}.lane-head{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:4px 12px;padding:16px 18px;border-bottom:1px solid var(--line)}.lane.baseline .lane-head{background:var(--blue-bg);color:var(--blue)}.lane.optimized .lane-head{background:var(--green-bg);color:var(--green)}.lane-head h3{margin:0;font-size:16px}.count{font-size:12px;font-weight:750}.feed{padding:16px;height:430px;overflow:auto}.empty{height:100%;display:grid;place-items:center;text-align:center;color:var(--muted)}.event{border-left:3px solid var(--line);padding:2px 0 14px 14px;margin-left:5px;animation:enter .32s ease}.event-label{font-size:11px;letter-spacing:.1em;text-transform:uppercase;color:var(--muted);font-weight:800;margin-bottom:5px}.decision{font-size:17px;font-weight:800}.search-word{color:var(--purple)}.answer-word{color:var(--ink)}.query{background:var(--purple-bg);border:1px solid #d5c6ec;border-radius:10px;padding:10px 12px;color:#463467;font-family:ui-monospace,SFMono-Regular,Consolas,monospace;overflow-wrap:anywhere}.filters{display:flex;flex-wrap:wrap;gap:6px;margin-top:7px}.chip{font-size:11px;border:1px solid var(--line);border-radius:999px;padding:3px 8px;background:#fff}.retrieval{background:var(--gold-bg);border:1px solid #e4cf9e;border-radius:12px;padding:10px}.retrieval-head{color:var(--gold);font-weight:800;margin-bottom:7px}.evidence{background:#fffdf8;border:1px solid #e3d9c3;border-radius:9px;margin-top:7px;padding:9px 10px}.ev-meta{display:flex;gap:8px;justify-content:space-between;color:var(--muted);font-size:11px}.ev-title{font-weight:750;margin:3px 0}.excerpt{font-size:12px;color:#4f524e;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}.evidence.open .excerpt{display:block}.evidence button{border:0;background:none;color:var(--gold);font-size:11px;padding:4px 0 0;cursor:pointer}.final-answer{border:1px solid var(--line);border-radius:11px;padding:11px 12px;font-size:17px;font-weight:800}.result{display:none;margin-top:18px;padding:20px}.result.show{display:block}.result-grid{display:grid;grid-template-columns:1fr 1fr;gap:12px}.answer-card{border:1px solid var(--line);border-radius:12px;padding:13px}.answer-card.good{border-color:#8dc3a4;background:var(--green-bg)}.answer-card.bad{border-color:#dea6a3;background:#faeceb}.verdict{font-weight:850}.annotation{margin-top:14px;border-left:4px solid var(--purple);background:var(--purple-bg);padding:12px 14px}.annotation b{display:block;color:var(--purple);font-size:11px;text-transform:uppercase;letter-spacing:.1em}.controls{position:sticky;bottom:12px;z-index:5;margin:18px auto 0;padding:10px 12px;display:flex;align-items:center;justify-content:center;gap:8px;width:max-content;max-width:100%}.controls button,.controls select{border:1px solid var(--line);background:white;border-radius:9px;padding:7px 10px;cursor:pointer}.controls button.primary{background:var(--ink);color:white;border-color:var(--ink)}.controls button:disabled{opacity:.35;cursor:not-allowed}.progress{font-variant-numeric:tabular-nums;color:var(--muted);font-size:12px;min-width:58px;text-align:center}.aggregate{display:none;margin-top:22px;padding:24px}.aggregate.show{display:block}.aggregate h2{font-family:Georgia,serif;margin:0 0 16px;font-size:28px}.stats{display:grid;grid-template-columns:repeat(5,1fr);gap:10px}.stat{border:1px solid var(--line);border-radius:12px;padding:13px}.stat strong{display:block;font-size:25px}.stat span{color:var(--muted);font-size:12px}.honesty{margin:16px 0 0;color:var(--muted)}.mode{margin-left:6px}.hidden-lane .feed{opacity:.22;filter:grayscale(1)}mark{background:#f5d98c;color:inherit;padding:0}.footer{text-align:center;color:var(--muted);font-size:12px;margin-top:24px}@keyframes enter{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
@media(max-width:800px){.wrap{padding:18px 14px 36px}.top{display:block}.badge{display:inline-block;margin-top:12px}.selector{overflow:auto}.case{min-width:210px}.start{min-width:110px}.lanes{grid-template-columns:1fr}.lane{min-height:330px}.feed{height:360px}.stats{grid-template-columns:repeat(2,1fr)}.controls{width:100%;overflow:auto;justify-content:flex-start}.mode{display:none}}
</style>
</head>
<body><main class="wrap">
<header class="top"><div><div class="eyebrow">MIPROv2 behavior study</div><h1>How Prompt Optimization Changes Agent Behavior</h1><p class="subtitle">Same model. Same tools. Different instructions and demonstrations.</p></div><div class="badge">● Recorded held-out replay</div></header>
<section class="selector panel" id="selector"></section>
<section class="question panel"><div class="qmeta"><span id="qtype"></span><span>Gold answer: <b class="gold" id="gold"></b></span></div><h2 id="question"></h2></section>
<section class="lanes"><article class="lane baseline panel" id="baselineLane"><div class="lane-head"><h3>Hand-prompted agent</h3><span class="count" id="baselineCount"></span></div><div class="feed" id="baselineFeed"></div></article><article class="lane optimized panel" id="optimizedLane"><div class="lane-head"><h3>MIPROv2-optimized agent</h3><span class="count" id="optimizedCount"></span></div><div class="feed" id="optimizedFeed"></div></article></section>
<section class="result panel" id="result"></section>
<nav class="controls panel"><button id="restart" title="Restart">↺</button><button id="prev" title="Previous event">←</button><button class="primary" id="play">Play</button><button id="next" title="Next event">→</button><span class="progress" id="progress"></span><select id="speed" aria-label="Replay speed"><option value="2">0.5×</option><option value="1" selected>1×</option><option value="0.67">1.5×</option><option value="0.5">2×</option></select><select class="mode" id="mode" aria-label="Replay mode"><option value="sequential">One agent at a time</option><option value="simultaneous">Compare simultaneously</option></select></nav>
<section class="aggregate panel" id="aggregate"></section><div class="footer">Replays authentic recorded model and retrieval outputs. No API calls are made during playback.</div>
</main>
<script id="replay-data" type="application/json">__DATA__</script>
<script>
const DATA=JSON.parse(document.getElementById('replay-data').textContent);let index=0,step=0,playing=false,timer=null,completed=new Set();
const $=id=>document.getElementById(id), esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function example(){return DATA.examples[index]} function systems(){let e=example();return [e.systems.baseline,e.systems.optimized]}
function timeline(){let [b,o]=systems(),mode=$('mode').value,out=[];if(mode==='sequential'){b.events.forEach((e,i)=>out.push({side:'baseline',event:e,i}));o.events.forEach((e,i)=>out.push({side:'optimized',event:e,i}))}else{let n=Math.max(b.events.length,o.events.length);for(let i=0;i<n;i++){if(b.events[i])out.push({side:'baseline',event:b.events[i],i});if(o.events[i])out.push({side:'optimized',event:o.events[i],i})}}return out}
function renderSelector(){let html=DATA.examples.map((e,i)=>`<button class="case ${i===index?'active':''}" data-i="${i}"><b>${i+1}. ${esc(e.title)}</b><span>${esc(e.story)}</span></button>`).join('');$('selector').innerHTML=html+'<button class="start" id="start">Start replay</button>';$('selector').querySelectorAll('.case').forEach(b=>b.onclick=()=>load(+b.dataset.i));$('start').onclick=()=>{reset();play()}}
function load(i){pause();index=i;step=0;let e=example();renderSelector();$('qtype').textContent=e.question_type.replace('_',' ');$('question').textContent=e.question;$('gold').textContent=e.gold;$('gold').classList.remove('reveal');$('baselineCount').textContent=e.systems.baseline.num_searches+' searches recorded';$('optimizedCount').textContent=e.systems.optimized.num_searches+' searches recorded';$('result').classList.remove('show');$('aggregate').classList.toggle('show',completed.size===DATA.examples.length);renderFeeds();updateControls()}
function highlight(text,query){let terms=(query||'').split(/\W+/).filter(x=>x.length>4).sort((a,b)=>b.length-a.length).slice(0,5);let safe=esc(text);for(let t of terms){let re=new RegExp(`(${t.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')})`,'ig');safe=safe.replace(re,'<mark>$1</mark>')}return safe}
function eventHtml(event,lastQuery){if(event.type==='decision'){let a=event.action.toUpperCase(),cl=a==='SEARCH'?'search-word':'answer-word';return `<div class="event"><div class="event-label">Decision · ${event.hops_remaining} search hops available</div><div class="decision ${cl}">${esc(a)}</div></div>`}if(event.type==='query'){let chips=[];if(event.start_date||event.end_date)chips.push(`Date: ${esc(event.start_date||'any')} → ${esc(event.end_date||'any')}`);if(event.source_hint)chips.push(`Source boost: ${esc(event.source_hint)}`);return `<div class="event"><div class="event-label">Generated query</div><div class="query">${esc(event.query)}</div>${chips.length?'<div class="filters">'+chips.map(c=>`<span class="chip">${c}</span>`).join('')+'</div>':''}</div>`}if(event.type==='retrieval'){let cards=event.chunks.map((c,i)=>`<div class="evidence"><div class="ev-meta"><span>${esc(c.source)}</span><span>${esc(c.published_at||'date unknown')}</span></div><div class="ev-title">${esc(c.title)}</div><div class="excerpt">${highlight(c.excerpt,lastQuery)}</div><button onclick="this.parentElement.classList.toggle('open');this.textContent=this.parentElement.classList.contains('open')?'Collapse':'Expand excerpt'">Expand excerpt</button></div>`).join('');return `<div class="event"><div class="event-label">Retrieval</div><div class="retrieval"><div class="retrieval-head">${event.chunks.length} evidence cards shown</div>${cards}</div></div>`}return `<div class="event"><div class="event-label">Final answer</div><div class="final-answer">${esc(event.answer)}</div></div>`}
function renderSide(name,visibleEvents){let sys=example().systems[name],html='',lastQuery='';for(let e of visibleEvents){if(e.type==='query')lastQuery=e.query;html+=eventHtml(e,lastQuery)}let feed=$(name+'Feed');feed.innerHTML=html||'<div class="empty">Press Play to begin the recorded replay.</div>';feed.scrollTop=feed.scrollHeight}
function renderFeeds(){let t=timeline().slice(0,step),b=t.filter(x=>x.side==='baseline').map(x=>x.event),o=t.filter(x=>x.side==='optimized').map(x=>x.event);renderSide('baseline',b);renderSide('optimized',o);let next=timeline()[step];$('baselineLane').classList.toggle('hidden-lane',$('mode').value==='sequential'&&next&&next.side==='optimized'&&b.length===0);$('optimizedLane').classList.toggle('hidden-lane',$('mode').value==='sequential'&&next&&next.side==='baseline');if(step===timeline().length)showResult();else{$('result').classList.remove('show');$('gold').classList.remove('reveal')}}
function showResult(){let e=example(),b=e.systems.baseline,o=e.systems.optimized;completed.add(index);$('gold').classList.add('reveal');$('result').innerHTML=`<div class="result-grid"><div class="answer-card ${b.correct?'good':'bad'}"><div class="event-label">Hand-prompted answer · ${b.num_searches} searches</div><div class="verdict">${esc(b.answer)} ${b.correct?'✓':'✕'}</div></div><div class="answer-card ${o.correct?'good':'bad'}"><div class="event-label">Optimized answer · ${o.num_searches} searches</div><div class="verdict">${esc(o.answer)} ${o.correct?'✓':'✕'}</div></div></div><div class="annotation"><b>Narrator annotation</b>${esc(e.takeaway)}</div>`;$('result').classList.add('show');renderAggregate();$('aggregate').classList.toggle('show',completed.size===DATA.examples.length)}
function renderAggregate(){let a=DATA.aggregate;$('aggregate').innerHTML=`<h2>Across all ${a.n} held-out questions</h2><div class="stats"><div class="stat"><strong>${a.baseline}%</strong><span>Hand-prompted agent</span></div><div class="stat"><strong>${a.optimized}%</strong><span>MIPROv2 compiled agent</span></div><div class="stat"><strong>+${a.gain}</strong><span>percentage points</span></div><div class="stat"><strong>${a.fixed} / ${a.regressed}</strong><span>failures fixed / successes lost</span></div><div class="stat"><strong>+${a.net}</strong><span>net correct answers</span></div></div><p class="honesty">Selected examples illustrate where optimization helped; aggregate results include every held-out test question.</p>`}
function tick(){if(step<timeline().length){step++;renderFeeds();updateControls();timer=setTimeout(tick,1100*+$('speed').value)}else pause()}
function play(){if(step>=timeline().length)step=0;playing=true;$('play').textContent='Pause';tick()}function pause(){playing=false;clearTimeout(timer);$('play').textContent='Play'}function reset(){pause();step=0;$('gold').classList.remove('reveal');$('result').classList.remove('show');renderFeeds();updateControls()}function updateControls(){let n=timeline().length;$('progress').textContent=`${step} / ${n}`;$('prev').disabled=step===0;$('next').disabled=step===n}
$('play').onclick=()=>playing?pause():play();$('prev').onclick=()=>{pause();step=Math.max(0,step-1);renderFeeds();updateControls()};$('next').onclick=()=>{pause();step=Math.min(timeline().length,step+1);renderFeeds();updateControls()};$('restart').onclick=reset;$('mode').onchange=reset;renderAggregate();load(0);
</script></body></html>'''
    return template.replace("__DATA__", data)


def main() -> None:
    DEMO_DATA_DIR.mkdir(parents=True, exist_ok=True)
    DEMOS_DIR.mkdir(parents=True, exist_ok=True)
    payload = build_payload()
    DATA_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    HTML_PATH.write_text(build_html(payload), encoding="utf-8")
    print(f"wrote {DATA_PATH} ({DATA_PATH.stat().st_size:,} bytes)")
    print(f"wrote {HTML_PATH} ({HTML_PATH.stat().st_size:,} bytes)")
    a = payload["aggregate"]
    print(f"verified aggregate: {a['baseline']}% -> {a['optimized']}%; {a['fixed']} fixed, {a['regressed']} regressed")


if __name__ == "__main__":
    main()
