"""One self-contained web page: a slider that cuts the example, and the measured curves."""
from __future__ import annotations

import json
from html import escape

from .clues import length
from .model import METHODS
from .pick import size
from .read import find

CSS = """
:root{--ink:#17233b;--soft:#5d6b85;--bg:#dfe7f2;--card:#fff;--bar:#c3cfe0;--need:#0b7a53;--needbg:#d3f2e2;--hot:#d4492a}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 "Segoe UI",system-ui,sans-serif}
main{max-width:1060px;margin:0 auto;padding:36px 20px 60px}h1{font-size:clamp(1.7rem,5vw,2.7rem);line-height:1.12;margin:0 0 10px;max-width:19em;letter-spacing:-.02em}
h2{font-size:1.35rem;margin:44px 0 6px}p{max-width:44em;margin:6px 0}.soft{color:var(--soft)}
.desk{position:sticky;top:0;z-index:2;background:var(--ink);color:#fff;border-radius:14px;padding:14px 18px;margin:22px 0 16px;display:grid;grid-template-columns:1fr auto;gap:6px 22px;align-items:center}
.q{font-weight:600;grid-column:1/-1}.desk label{display:flex;gap:12px;align-items:center}input[type=range]{width:100%;accent-color:#ffb199;height:28px}
.n{font-variant-numeric:tabular-nums;white-space:nowrap}.pick{display:flex;gap:6px}.pick button{font:inherit;border:1px solid #7787a6;background:none;color:#fff;border-radius:8px;padding:5px 12px;cursor:pointer}
.pick button[aria-pressed=true]{background:#fff;color:var(--ink)}button:focus-visible,input:focus-visible{outline:3px solid #ffb199;outline-offset:2px}
#verdict{grid-column:1/-1;font-weight:600}.good{color:#8ff0c4}.bad{color:#ffb199}
.pages{columns:3 280px;column-gap:14px}.pg{break-inside:avoid;background:var(--card);border-radius:8px;padding:12px 14px;margin:0 0 14px}
.pg h3{font-size:.95rem;margin:0 0 6px}.pg.gone{background:transparent;box-shadow:inset 0 0 0 1px var(--bar)}.pg.gone h3{color:var(--soft);font-weight:400}
.s{display:block;margin:0 0 5px;border-radius:3px;overflow:hidden}.s.need{background:var(--needbg);box-shadow:-4px 0 0 var(--needbg),4px 0 0 var(--needbg);font-weight:600}
.s.cut{height:7px;background:var(--bar);color:transparent;font-size:0;line-height:0}.s.need.cut{background:var(--hot);box-shadow:none}
.charts{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:14px;margin-top:14px}.ch{background:var(--card);border-radius:8px;padding:14px}.ch h3{margin:0;font-size:1rem}
.ch svg{width:100%;height:auto;display:block}.ch text{font-size:11px;fill:var(--soft)}.key span{display:inline-block;margin-right:18px}.key i{display:inline-block;width:22px;height:4px;border-radius:2px;margin-right:6px;vertical-align:middle}
@media(max-width:560px){.desk{grid-template-columns:1fr;border-radius:0;margin-left:-20px;margin-right:-20px}main{padding-top:22px}}
"""

JS = """
const D=__D__;let m='learned';const $=i=>document.getElementById(i),r=$('r');
function draw(){const b=Math.floor(r.value/100*D.full+1e-9);let left=b,used=0;const kept=new Set,open=new Set;
D.s.map((x,i)=>i).sort((a,c)=>D.s[c][m]-D.s[a][m]||a-c).forEach(i=>{const x=D.s[i],c=x.n+(open.has(x.p)?0:D.t[x.p]);if(c<=left){kept.add(i);open.add(x.p);left-=c;used+=c}});
D.s.forEach((x,i)=>$('s'+i).classList.toggle('cut',!kept.has(i)));D.t.forEach((_,p)=>$('p'+p).classList.toggle('gone',!open.has(p)));
const miss=D.s.filter((x,i)=>x.need&&!kept.has(i)).length,v=$('verdict');$('n').textContent=used+' of '+D.full+' words';
v.textContent=miss?(miss==1?'One needed sentence is gone.':miss+' needed sentences are gone.'):'Both needed sentences are still there.';v.className=miss?'bad':'good';
document.querySelectorAll('.pick button').forEach(e=>e.setAttribute('aria-pressed',e.dataset.m==m))}
r.oninput=draw;document.querySelectorAll('.pick button').forEach(e=>e.onclick=()=>{m=e.dataset.m;draw()});draw();
"""

LINES = [("learned", "#d4492a", 3.5), ("search", "#17233b", 2.2), ("first", "#8b9ab3", 2.2)]


def _chart(r: dict, shares: list[float], name: str, note: str) -> str:
    x = lambda s: 34 + 256 * s / 0.8
    y = lambda v: 172 - 156 * v
    grid = "".join(f'<path d="M34 {y(v):.0f}H290" stroke="#dfe7f2"/><text x="28" y="{y(v) + 4:.0f}" text-anchor="end">{v:.0%}</text>' for v in (0, 0.5, 1))
    ticks = "".join(f'<text x="{x(s):.0f}" y="190" text-anchor="middle">{s:.0%}</text>' for s in (0.1, 0.3, 0.5, 0.8))
    lines = "".join(f'<polyline fill="none" stroke="{c}" stroke-width="{w}" stroke-linejoin="round" points="{" ".join(f"{x(s):.1f},{y(v):.1f}" for s, v in zip(shares, r["kept"][m]))}"/>' for m, c, w in reversed(LINES))
    i = shares.index(0.3)
    a, b = r["kept"]["learned"][i], r["kept"]["search"][i]
    label = f"{name}: at 30% of the words, contexttrim {a:.1%}, word search {b:.1%}"
    return (f'<div class="ch"><h3>{name}</h3><p class="soft">{note}</p><svg viewBox="0 0 308 196" role="img" aria-label="{label}">{grid}{ticks}{lines}</svg>'
            f"<p>At 30% of the words: <b>{a:.1%}</b> against {b:.1%} for word search.</p></div>")


def build(ex: dict, pages: list[dict], res: dict) -> str:
    q = ex["question"]
    need = set().union(*(find(n, pages) for n in ex["needed"]))
    scores = {m: f(q, pages) for m, f in METHODS.items()}
    places = [(p, s) for p, page in enumerate(pages) for s in range(len(page["sentences"]))]
    data = {"full": size(pages), "t": [length(p["title"]) for p in pages],
            "s": [{"p": p, "n": length(pages[p]["sentences"][s]), "need": (p, s) in need, **{m: round(v[i], 6) for m, v in scores.items()}} for i, (p, s) in enumerate(places)]}
    at, cards = 0, []
    for p, page in enumerate(pages):
        body = ""
        for s, text in enumerate(page["sentences"]):
            body += f'<span id="s{at}" class="s{" need" if (p, s) in need else ""}">{escape(text)}</span>'
            at += 1
        cards.append(f'<article class="pg" id="p{p}"><h3>{escape(page["title"])}</h3>{body}</article>')
    sh = res["shares"]
    charts = _chart(res["hotpot"], sh, "Several sentences needed", f"{res['hotpot']['questions']:,} questions over ten Wikipedia pages") + \
        _chart(res["squad"], sh, "One sentence needed", f"{res['squad']['questions']:,} questions over 20 paragraphs, a set never used for fitting") + \
        _chart(res["qasper"], sh, "Long research papers", f"{res['qasper']['questions']:,} questions from {res['qasper']['groups']} papers")
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>contexttrim</title><style>{CSS}</style>
<main><h1>Send the AI less text, and keep the part that holds the answer</h1>
<p>Drag the slider. Sentences that are cut turn into grey bars. The two green ones are needed to answer the question, and turn red if they are lost. This shop and its pages are made up.</p>
<section class="desk"><div class="q">{escape(q)}</div><label><input id="r" type="range" min="2" max="100" value="30" aria-label="Share of the words to keep"><span class="n" id="n"></span></label>
<div class="pick"><button data-m="learned">contexttrim</button><button data-m="search">word search</button></div><div id="verdict" aria-live="polite"></div></section>
<div class="pages">{"".join(cards)}</div>
<h2>Does it work on real questions?</h2>
<p>People had marked the sentences needed for each answer. The lines show how often all of them survived, as more of the words are kept.</p>
<p class="key"><span><i style="background:#d4492a"></i>contexttrim</span><span><i style="background:#17233b"></i>word search</span><span><i style="background:#8b9ab3"></i>first words</span></p>
<div class="charts">{charts}</div>
<p class="soft">Data: HotpotQA and SQuAD (CC BY-SA 4.0), Qasper (CC BY 4.0). This tests whether the evidence survives, not whether an AI then answers better.</p>
</main><script>{JS.replace("__D__", json.dumps(data, separators=(",", ":")).replace("</", "<\\/"))}</script></html>
"""
