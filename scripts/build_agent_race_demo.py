"""Build a standalone head-to-head race replay of baseline vs. MIPROv2 agents.

Unlike agent_comparison_demo (analytical, one-agent-at-a-time option), this
demo frames the three showcase traces as a best-of-three race: both agents
execute simultaneously, each at its own pace, with a running series scoreboard.
All events are authentic recorded traces; only the pacing is simulated.
"""

from __future__ import annotations

import json

import _bootstrap  # noqa: F401

from mipro_demo.paths import DEMO_DATA_DIR, DEMOS_DIR, EVALUATIONS_DIR, TRACES_DIR

TRACE_PATH = TRACES_DIR / "demo_traces.json"
DATA_PATH = DEMO_DATA_DIR / "agent_race_data.json"
HTML_PATH = DEMOS_DIR / "agent_race_demo.html"

ROUNDS = [
    {
        "slug": "institution",
        "title": "The institution hunt",
        "story": "Entity & cross-source targeting",
        "takeaway": "The compiled agent targeted the missing institution more directly and avoided anchoring on the Australian article.",
    },
    {
        "slug": "timing",
        "title": "The timing duel",
        "story": "Temporal retrieval & evidence combination",
        "takeaway": "The compiled agent found both dated reports and combined them into a temporal comparison.",
    },
    {
        "slug": "workforce",
        "title": "The patience test",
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
    if len(traces) != len(ROUNDS):
        raise ValueError(f"Expected {len(ROUNDS)} demo traces, got {len(traces)}")

    b_records = {r["question"]: r for r in baseline["records"]}
    o_records = {r["question"]: r for r in optimized["records"]}
    common = b_records.keys() & o_records.keys()
    fixed = sum(not b_records[q]["correct"] and o_records[q]["correct"] for q in common)
    regressed = sum(b_records[q]["correct"] and not o_records[q]["correct"] for q in common)

    examples = []
    for trace, meta in zip(traces, ROUNDS):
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
<title>Agent Race: Hand-Prompted vs. MIPROv2</title>
<style>
:root{--paper:#f5f1e8;--card:#fffdf8;--ink:#202523;--muted:#686d68;--line:#d9d3c7;--blue:#2166a5;--blue-bg:#eaf3fb;--green:#19734a;--green-bg:#e7f4eb;--purple:#6c4ea1;--purple-bg:#f0eafa;--gold:#9a6a13;--gold-bg:#fbf1d8;--red:#b23b37;--red-bg:#faeceb;--shadow:0 12px 34px rgba(44,39,30,.08)}
*{box-sizing:border-box}
html,body{max-width:100%;overflow-x:hidden}
body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}
.wrap{max-width:1240px;margin:auto;padding:28px 28px 48px}
.panel{background:var(--card);border:1px solid var(--line);border-radius:18px;box-shadow:var(--shadow)}
.top{display:flex;align-items:flex-start;justify-content:space-between;gap:24px;margin-bottom:20px}
.eyebrow{font-size:12px;letter-spacing:.12em;text-transform:uppercase;font-weight:800;color:var(--purple)}
h1{font-family:Georgia,serif;font-size:clamp(30px,4vw,50px);line-height:1.05;margin:8px 0 10px;max-width:820px}
.subtitle{font-size:17px;color:var(--muted);margin:0}
.badge{white-space:nowrap;border:1px solid #b9a7d6;background:var(--purple-bg);color:var(--purple);padding:8px 12px;border-radius:999px;font-weight:750;font-size:12px}

.scoreboard{display:grid;grid-template-columns:1fr auto 1fr;align-items:center;gap:14px;padding:16px 22px;margin-bottom:18px}
.team{display:flex;align-items:center;gap:14px;min-width:0}
.team.optimized{flex-direction:row-reverse;text-align:right}
.team-score{font-family:Georgia,serif;font-size:44px;font-weight:700;line-height:1}
.team.baseline .team-score{color:var(--blue)}
.team.optimized .team-score{color:var(--green)}
.team-name{font-weight:800;font-size:14px}
.team-sub{font-size:11px;color:var(--muted);text-transform:uppercase;letter-spacing:.08em}
.pips{display:flex;gap:5px;margin-top:5px}
.team.optimized .pips{justify-content:flex-end}
.pip{width:18px;height:18px;border-radius:50%;border:1px solid var(--line);background:#fff;display:grid;place-items:center;font-size:11px;font-weight:800}
.pip.win{background:var(--green-bg);border-color:#8dc3a4;color:var(--green)}
.pip.loss{background:var(--red-bg);border-color:#dea6a3;color:var(--red)}
.mid{text-align:center}
.round-label{font-size:11px;letter-spacing:.12em;text-transform:uppercase;font-weight:800;color:var(--muted)}
.round-title{font-family:Georgia,serif;font-size:20px;margin:2px 0}
.round-story{font-size:12px;color:var(--muted)}
.rounds-nav{display:flex;gap:6px;justify-content:center;margin-top:8px}
.rounds-nav button{border:1px solid var(--line);background:#faf8f2;border-radius:999px;padding:4px 12px;font:inherit;font-size:12px;font-weight:750;cursor:pointer;color:var(--ink)}
.rounds-nav button.active{border-color:var(--purple);background:var(--purple-bg);color:var(--purple)}

.question{padding:18px 22px;margin-bottom:18px}
.qmeta{display:flex;flex-wrap:wrap;justify-content:space-between;gap:12px;color:var(--muted);font-size:12px;text-transform:uppercase;letter-spacing:.08em;font-weight:750}
.question h2{font-family:Georgia,serif;font-size:21px;line-height:1.35;margin:10px 0 0;overflow-wrap:anywhere}
.gold{filter:blur(6px);user-select:none;transition:.3s}
.gold.reveal{filter:none}

.lanes{display:grid;grid-template-columns:1fr 1fr;gap:18px}
.lane{min-width:0;overflow:hidden;position:relative}
.lane-head{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:4px 12px;padding:14px 18px;border-bottom:1px solid var(--line)}
.lane.baseline .lane-head{background:var(--blue-bg);color:var(--blue)}
.lane.optimized .lane-head{background:var(--green-bg);color:var(--green)}
.lane-head h3{margin:0;font-size:16px}
.status{display:flex;align-items:center;gap:7px;font-size:12px;font-weight:750}
.dot{width:9px;height:9px;border-radius:50%;background:#b8b2a4}
.status.racing .dot{background:currentColor;animation:pulse 1s infinite}
.status.done .dot{display:none}
.telemetry{display:flex;gap:14px;width:100%;font-size:11px;font-weight:750;opacity:.85;text-transform:uppercase;letter-spacing:.06em}
.feed{padding:16px;height:420px;overflow:auto}
.empty{height:100%;display:grid;place-items:center;text-align:center;color:var(--muted)}
.event{border-left:3px solid var(--line);padding:2px 0 14px 14px;margin-left:5px;animation:enter .32s ease}
.event-label{font-size:11px;letter-spacing:.1em;text-transform:uppercase;color:var(--muted);font-weight:800;margin-bottom:5px}
.decision{font-size:17px;font-weight:800}
.search-word{color:var(--purple)}
.answer-word{color:var(--ink)}
.query{background:var(--purple-bg);border:1px solid #d5c6ec;border-radius:10px;padding:10px 12px;color:#463467;font-family:ui-monospace,SFMono-Regular,Consolas,monospace;overflow-wrap:anywhere}
.filters{display:flex;flex-wrap:wrap;gap:6px;margin-top:7px}
.chip{font-size:11px;border:1px solid var(--line);border-radius:999px;padding:3px 8px;background:#fff}
.retrieval{background:var(--gold-bg);border:1px solid #e4cf9e;border-radius:12px;padding:10px}
.retrieval-head{color:var(--gold);font-weight:800;margin-bottom:7px;font-size:13px}
.evidence{background:#fffdf8;border:1px solid #e3d9c3;border-radius:9px;margin-top:7px;padding:9px 10px}
.ev-meta{display:flex;gap:8px;justify-content:space-between;color:var(--muted);font-size:11px}
.ev-title{font-weight:750;margin:3px 0}
.excerpt{font-size:12px;color:#4f524e;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.evidence.open .excerpt{display:block}
.evidence button{border:0;background:none;color:var(--gold);font-size:11px;padding:4px 0 0;cursor:pointer;font-weight:700}
.final-answer{border:1px solid var(--line);border-radius:11px;padding:11px 12px;font-size:16px;font-weight:800;overflow-wrap:anywhere}
.locked{font-size:12px;color:var(--muted);margin-top:6px;font-weight:700}
.stamp{position:absolute;top:64px;right:14px;transform:rotate(8deg);border:3px solid;border-radius:10px;padding:5px 14px;font-weight:900;font-size:20px;letter-spacing:.06em;background:rgba(255,253,248,.92);animation:slam .3s ease;pointer-events:none;z-index:2}
.stamp.good{color:var(--green);border-color:var(--green)}
.stamp.bad{color:var(--red);border-color:var(--red)}

.result{display:none;margin-top:18px;padding:20px}
.result.show{display:block}
.commentary{font-family:Georgia,serif;font-size:19px;margin:0 0 12px}
.annotation{border-left:4px solid var(--purple);background:var(--purple-bg);padding:12px 14px}
.annotation b{display:block;color:var(--purple);font-size:11px;text-transform:uppercase;letter-spacing:.1em}
.next-round{margin-top:14px;border:0;background:var(--ink);color:#fff;border-radius:12px;padding:11px 22px;font:inherit;font-weight:750;cursor:pointer}

.controls{position:sticky;bottom:12px;z-index:5;margin:18px auto 0;padding:10px 12px;display:flex;align-items:center;justify-content:center;gap:8px;width:max-content;max-width:100%}
.controls button,.controls select{border:1px solid var(--line);background:#fff;border-radius:9px;padding:7px 10px;cursor:pointer;font:inherit}
.controls button.primary{background:var(--ink);color:#fff;border-color:var(--ink);min-width:76px}
.controls button:disabled{opacity:.35;cursor:not-allowed}
.progress{font-variant-numeric:tabular-nums;color:var(--muted);font-size:12px;min-width:64px;text-align:center}

.finale{display:none;margin-top:22px;padding:26px;text-align:center}
.finale.show{display:block}
.finale h2{font-family:Georgia,serif;font-size:32px;margin:0 0 4px}
.finale .series{font-size:15px;color:var(--muted);margin:0 0 18px}
.stats{display:grid;grid-template-columns:repeat(5,1fr);gap:10px;text-align:left}
.stat{border:1px solid var(--line);border-radius:12px;padding:13px}
.stat strong{display:block;font-size:25px}
.stat span{color:var(--muted);font-size:12px}
.honesty{margin:16px 0 0;color:var(--muted);font-size:13px}
.footer{text-align:center;color:var(--muted);font-size:12px;margin-top:24px}
@keyframes enter{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.25}}
@keyframes slam{from{transform:rotate(8deg) scale(1.7);opacity:0}to{transform:rotate(8deg) scale(1);opacity:1}}
@media(max-width:820px){.wrap{padding:18px 14px 36px}.top{display:block}.badge{display:inline-block;margin-top:12px}.scoreboard{grid-template-columns:1fr;text-align:center}.team,.team.optimized{flex-direction:row;justify-content:center;text-align:center}.team.optimized .pips{justify-content:center}.lanes{grid-template-columns:1fr}.feed{height:340px}.stats{grid-template-columns:repeat(2,1fr)}.controls{width:100%;overflow:auto;justify-content:flex-start}}
</style>
</head>
<body><main class="wrap">
<header class="top"><div><div class="eyebrow">MIPROv2 head-to-head</div><h1>Agent Race: Hand-Prompted vs. MIPROv2</h1><p class="subtitle">Best of three. Same model, same tools, same questions — only the prompts differ. First to the <em>right</em> answer wins the round.</p></div><div class="badge">● Recorded held-out replay</div></header>

<section class="scoreboard panel">
  <div class="team baseline"><div class="team-score" id="scoreB">0</div><div><div class="team-name">Hand-prompted agent</div><div class="team-sub">Baseline</div><div class="pips" id="pipsB"></div></div></div>
  <div class="mid"><div class="round-label" id="roundLabel"></div><div class="round-title" id="roundTitle"></div><div class="round-story" id="roundStory"></div><div class="rounds-nav" id="roundsNav"></div></div>
  <div class="team optimized"><div class="team-score" id="scoreO">0</div><div><div class="team-name">MIPROv2-optimized agent</div><div class="team-sub">Compiled</div><div class="pips" id="pipsO"></div></div></div>
</section>

<section class="question panel"><div class="qmeta"><span id="qtype"></span><span>Gold answer: <b class="gold" id="gold"></b></span></div><h2 id="question"></h2></section>

<section class="lanes">
  <article class="lane baseline panel" id="laneB"><div class="lane-head"><h3>Hand-prompted</h3><span class="status" id="statusB"><span class="dot"></span><span class="status-text">Ready</span></span><div class="telemetry"><span id="telHopsB"></span><span id="telSearchB"></span></div></div><div class="feed" id="feedB"></div></article>
  <article class="lane optimized panel" id="laneO"><div class="lane-head"><h3>MIPROv2-optimized</h3><span class="status" id="statusO"><span class="dot"></span><span class="status-text">Ready</span></span><div class="telemetry"><span id="telHopsO"></span><span id="telSearchO"></span></div></div><div class="feed" id="feedO"></div></article>
</section>

<section class="result panel" id="result"></section>

<nav class="controls panel"><button id="restart" title="Restart round">↺</button><button id="prev" title="Previous event">←</button><button class="primary" id="play">Start race</button><button id="next" title="Next event">→</button><span class="progress" id="progress"></span><select id="speed" aria-label="Replay speed"><option value="1.6">0.5×</option><option value="0.8" selected>1×</option><option value="0.45">1.5×</option><option value="0.3">2×</option></select></nav>

<section class="finale panel" id="finale"></section>
<div class="footer">Replays authentic recorded model and retrieval outputs — pacing is simulated, events are not. No API calls are made during playback.</div>
</main>
<script id="race-data" type="application/json">__DATA__</script>
<script>
const DATA=JSON.parse(document.getElementById('race-data').textContent);
const SIDES=['baseline','optimized'];
const DUR={decision:900,query:1100,retrieval:1700,answer:1000};
const NAMES={baseline:'Hand-prompted',optimized:'MIPROv2-optimized'};
let round=0,step=0,playing=false,timer=null;
const results={baseline:[null,null,null],optimized:[null,null,null]};
const $=id=>document.getElementById(id);
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const example=()=>DATA.examples[round];

let cachedTimeline=null,cachedRound=-1;
function timeline(){
  if(cachedRound===round)return cachedTimeline;
  const out=[];
  for(const side of SIDES){let t=0;example().systems[side].events.forEach((ev,i)=>{t+=DUR[ev.type]||1000;out.push({side,ev,t,i})})}
  out.sort((a,b)=>a.t-b.t||(a.side==='baseline'?-1:1));
  cachedRound=round;cachedTimeline=out;return out;
}
const firstFinisher=()=>timeline().filter(x=>x.ev.type==='answer').sort((a,b)=>a.t-b.t)[0].side;

function highlight(text,query){
  let terms=(query||'').split(/\W+/).filter(x=>x.length>4).sort((a,b)=>b.length-a.length).slice(0,5);
  let safe=esc(text);
  for(let t of terms){let re=new RegExp(`(${t.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')})`,'ig');safe=safe.replace(re,'<mark>$1</mark>')}
  return safe;
}
function eventHtml(ev,lastQuery,roundDone){
  if(ev.type==='decision'){
    const a=ev.action.toUpperCase(),cl=a==='SEARCH'?'search-word':'answer-word';
    return `<div class="event"><div class="event-label">Decision · ${ev.hops_remaining} hops left</div><div class="decision ${cl}">${esc(a)}</div></div>`;
  }
  if(ev.type==='query'){
    const chips=[];
    if(ev.start_date||ev.end_date)chips.push(`Date: ${esc(ev.start_date||'any')} → ${esc(ev.end_date||'any')}`);
    if(ev.source_hint)chips.push(`Source boost: ${esc(ev.source_hint)}`);
    return `<div class="event"><div class="event-label">Generated query</div><div class="query">${esc(ev.query)}</div>${chips.length?'<div class="filters">'+chips.map(c=>`<span class="chip">${c}</span>`).join('')+'</div>':''}</div>`;
  }
  if(ev.type==='retrieval'){
    const meta=[];
    if(ev.resolved&&ev.resolved.length)meta.push(`sources: ${ev.resolved.map(esc).join(', ')}`);
    meta.push(`${ev.boosted} boosted · ${ev.skipped} skipped`);
    const cards=ev.chunks.map(c=>`<div class="evidence"><div class="ev-meta"><span>${esc(c.source)}</span><span>${esc(c.published_at||'date unknown')}</span></div><div class="ev-title">${esc(c.title)}</div><div class="excerpt">${highlight(c.excerpt,lastQuery)}</div><button onclick="this.parentElement.classList.toggle('open');this.textContent=this.parentElement.classList.contains('open')?'Collapse':'Expand excerpt'">Expand excerpt</button></div>`).join('');
    return `<div class="event"><div class="event-label">Retrieval · ${meta.map(esc).join(' · ')}</div><div class="retrieval"><div class="retrieval-head">${ev.chunks.length} evidence cards</div>${cards}</div></div>`;
  }
  const answer=roundDone?esc(ev.answer):'🏁 Answer locked in';
  const note=roundDone?'':'<div class="locked">Hidden until both agents finish</div>';
  return `<div class="event"><div class="event-label">Final answer</div><div class="final-answer">${answer}</div>${note}</div>`;
}

function renderFeeds(){
  const t=timeline(),shown=t.slice(0,step),done=step>=t.length;
  for(const side of SIDES){
    const sys=example().systems[side];
    const mine=shown.filter(x=>x.side===side).map(x=>x.ev);
    let html='',lastQuery='';
    for(const ev of mine){if(ev.type==='query')lastQuery=ev.query;html+=eventHtml(ev,lastQuery,done)}
    const feed=$(side==='baseline'?'feedB':'feedO');
    feed.innerHTML=html||'<div class="empty">Waiting at the start line…</div>';
    feed.scrollTop=feed.scrollHeight;
    const finished=mine.some(ev=>ev.type==='answer');
    const status=$(side==='baseline'?'statusB':'statusO');
    status.className='status'+(finished?' done':(step>0&&!done?' racing':''));
    status.querySelector('.status-text').textContent=finished?'🏁 Finished':(step>0?'Racing…':'Ready');
    const decisions=mine.filter(ev=>ev.type==='decision');
    const hops=decisions.length?decisions[decisions.length-1].hops_remaining:'–';
    const searches=mine.filter(ev=>ev.type==='retrieval').length;
    $(side==='baseline'?'telHopsB':'telHopsO').textContent=`Hops left: ${hops}`;
    $(side==='baseline'?'telSearchB':'telSearchO').textContent=`Searches: ${searches}/${sys.num_searches}`;
    const lane=$(side==='baseline'?'laneB':'laneO');
    const old=lane.querySelector('.stamp');if(old)old.remove();
    if(done){
      const stamp=document.createElement('div');
      stamp.className='stamp '+(sys.correct?'good':'bad');
      stamp.textContent=sys.correct?'CORRECT':'WRONG';
      lane.appendChild(stamp);
    }
  }
  if(done)finishRound();else{$('result').classList.remove('show');$('gold').classList.remove('reveal')}
}

function finishRound(){
  const e=example();
  $('gold').classList.add('reveal');
  for(const side of SIDES)results[side][round]=e.systems[side].correct;
  renderScoreboard();
  const first=firstFinisher(),firstSys=e.systems[first];
  const commentary=firstSys.correct
    ?`⚡ ${NAMES[first]} answered first — and correctly.`
    :`⚡ ${NAMES[first]} crossed the line first… with the wrong answer. Speed isn't accuracy.`;
  const allDone=results.baseline.every(r=>r!==null);
  const nextBtn=round<DATA.examples.length-1
    ?`<button class="next-round" id="nextRound">Next round →</button>`
    :(allDone?'':'');
  $('result').innerHTML=`<p class="commentary">${esc(commentary)}</p><div class="annotation"><b>What changed</b>${esc(e.takeaway)}</div>${nextBtn}`;
  $('result').classList.add('show');
  const btn=$('nextRound');
  if(btn)btn.onclick=()=>{load(round+1);play()};
  if(allDone)showFinale();
  if(playing){
    clearTimeout(timer);
    if(round<DATA.examples.length-1){timer=setTimeout(()=>{if(!playing)return;loadRound(round+1);tick()},4200)}
    else pause();
  }
}

function renderScoreboard(){
  const wins=side=>results[side].filter(Boolean).length;
  $('scoreB').textContent=wins('baseline');
  $('scoreO').textContent=wins('optimized');
  for(const side of SIDES){
    const el=$(side==='baseline'?'pipsB':'pipsO');
    el.innerHTML=results[side].map(r=>`<span class="pip ${r===null?'':(r?'win':'loss')}">${r===null?'':(r?'✓':'✕')}</span>`).join('');
  }
  $('roundsNav').innerHTML=DATA.examples.map((e,i)=>`<button class="${i===round?'active':''}" data-i="${i}">R${i+1}</button>`).join('');
  $('roundsNav').querySelectorAll('button').forEach(b=>b.onclick=()=>load(+b.dataset.i));
}

function showFinale(){
  const a=DATA.aggregate,wB=results.baseline.filter(Boolean).length,wO=results.optimized.filter(Boolean).length;
  const winner=wO>wB?'MIPROv2-optimized wins the series':(wB>wO?'Hand-prompted wins the series':'Series tied');
  $('finale').innerHTML=`<h2>🏆 ${esc(winner)} ${wO}–${wB}</h2><p class="series">And it's not just these three questions.</p><div class="stats"><div class="stat"><strong>${a.baseline}%</strong><span>Hand-prompted, ${a.n} held-out questions</span></div><div class="stat"><strong>${a.optimized}%</strong><span>MIPROv2 compiled agent</span></div><div class="stat"><strong>+${a.gain}</strong><span>percentage points</span></div><div class="stat"><strong>${a.fixed} / ${a.regressed}</strong><span>failures fixed / successes lost</span></div><div class="stat"><strong>+${a.net}</strong><span>net correct answers</span></div></div><p class="honesty">These three rounds were selected to illustrate where optimization helped; the aggregate covers every held-out test question.</p>`;
  $('finale').classList.add('show');
  $('finale').scrollIntoView({behavior:'smooth',block:'nearest'});
}

function load(i){pause();loadRound(i)}
function loadRound(i){
  round=i;step=0;
  const e=example();
  $('roundLabel').textContent=`Round ${i+1} of ${DATA.examples.length}`;
  $('roundTitle').textContent=e.title;
  $('roundStory').textContent=e.story;
  $('qtype').textContent=e.question_type.replace('_',' ');
  $('question').textContent=e.question;
  $('gold').textContent=e.gold;
  $('gold').classList.remove('reveal');
  $('result').classList.remove('show');
  renderScoreboard();renderFeeds();updateControls();
}

function tick(){
  if(!playing)return;
  const t=timeline();
  if(step<t.length){
    step++;renderFeeds();updateControls();
    if(playing&&step<t.length){
      const delay=Math.max(180,(t[step].t-t[step-1].t)*+$('speed').value);
      timer=setTimeout(tick,delay);
    }
  }else pause();
}
function play(){if(step>=timeline().length){if(round<DATA.examples.length-1){loadRound(round+1)}else{step=0}}playing=true;$('play').textContent='Pause';clearTimeout(timer);tick()}
function pause(){playing=false;clearTimeout(timer);$('play').textContent=step===0?'Start race':'Resume'}
function updateControls(){const n=timeline().length;$('progress').textContent=`${step} / ${n}`;$('prev').disabled=step===0;$('next').disabled=step===n}

$('play').onclick=()=>playing?pause():play();
$('prev').onclick=()=>{pause();step=Math.max(0,step-1);renderFeeds();updateControls()};
$('next').onclick=()=>{pause();step=Math.min(timeline().length,step+1);renderFeeds();updateControls()};
$('restart').onclick=()=>{pause();step=0;renderFeeds();updateControls()};
load(0);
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
