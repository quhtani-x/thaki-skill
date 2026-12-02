"""thaki-vid blocks: an HTML gallery of every block, each animating live with its call."""
from __future__ import annotations

import json
import re
from pathlib import Path

from .compose import FONT_LINK, runtime

# one demo call per block: (name, what it shows, options JS). t0 is set to 0.3 s into a loop.
DEMOS = [
    ("tokens", "Text split into tokens, with token IDs", '{x:120,y:420,words:["The","sky","is","blue"],ids:[791,13050,374,6437],size:30}'),
    ("layers", "Transformer layers with a forward pass sweeping through", '{x:200,y:300,w:1500,h:420,n:12,pulses:[1.2,3.6],label:"forward pass"}'),
    ("softmax", "Logits morph into probabilities; the top token is picked", '{x:520,y:250,h:520,barW:120,labels:["blue","clear","grey","dark","red"],logits:[7.1,5.9,5.2,4.8,3.1],tProbs:2,tPick:4}'),
    ("matrix", "A matrix filling column by column", '{x:620,y:240,rows:12,cols:20,cell:30,label:"activations 12 × 20"}'),
    ("matmul", "X · W = Y, the output filling as the multiply sweeps", '{x:160,y:280,m:8,k:10,n:10,cell:34,flops:"2 · m · k · n FLOPs",dur:3}'),
    ("kvCache", "KV cache: prompt columns, then one new column per decode step", '{x:360,y:300,layers:8,prompt:10,cell:40,tPrefill:.6,steps:[2.4,3,3.6,4.2,4.8,5.4],bytesPerToken:"0.13 MB"}'),
    ("gpu", "GPU memory hierarchy with bytes flowing HBM → SRAM → compute", '{x:160,y:300,w:1600,h:440}'),
    ("memoryBudget", "What fills GPU memory", '{x:160,y:480,w:1600,h:90,total:80,parts:[["weights",16,"accent"],["KV cache",40,"primary"],["activations",6,"error"]]}'),
    ("roofline", "Roofline with workloads placed on it", '{x:260,y:200,w:1400,h:620,points:[["decode",2],["prefill",3000]]}'),
    ("batching", "Static vs continuous batching (draw two side by side)", '{x:160,y:380,slots:5,steps:28,cell:44,policy:"continuous",dur:6}'),
    ("bars", "Benchmark bars", '{x:300,y:330,w:1300,title:"decode throughput",unit:"tok/s",best:2,data:[["A100",1450],["H100",2900],["H200",4100]]}'),
    ("tradeoff", "Latency vs throughput as batch size grows", '{x:300,y:220,w:1300,h:620,marks:[["batch 1",1],["batch 32",32],["batch 128",128]]}'),
    ("quantize", "The same model at 16, 8 and 4 bits", '{x:300,y:330,w:1100,params:70,note:"70B params: fewer bytes per weight, fewer bytes per token"}'),
    ("speculative", "Draft tokens verified in one pass", '{x:300,y:330,draft:["is","the","capital","of","Spain"],accept:3}'),
    ("prefixCache", "Shared system prompt computed once, reused", '{x:240,y:330,prefixW:440}'),
    ("parallel", "Tensor parallel (try kind pipeline or data)", '{x:420,y:380,gpus:4,gpuW:240,kind:"tensor"}'),
    ("modality", "Other model types: image (or kind audio or embedding)", '{x:300,y:440,kind:"image",steps:8}'),
    ("autoscale", "Replicas following traffic", '{x:360,y:280,w:1200,h:420}'),
    ("rollout", "Canary rollout (add fail: 2 to see a rollback)", '{x:420,y:420,w:1080}'),
    ("servingMetric", "An inference metric counting up (TTFT, TPOT, tokens/s)", '{x:820,y:480,label:"TTFT",to:180,unit:"ms",w:300}'),
    ("requestTimeline", "One request's phases: queue, prefill, decode", '{x:260,y:480,w:1400,scale:6,phases:[["queue",0,20,"muted"],["prefill",20,90,"accent"],["decode",90,230,"primary"]]}'),
]

TEMPLATE = r"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>thaki-vid blocks</title>%FONTS%
<style>
body{margin:0;background:var(--bg);color:var(--fg);font:400 17px/1.6 Inter,system-ui,sans-serif}
.wrap{max-width:1180px;margin:0 auto;padding:48px 24px}
h1{font-size:44px;margin:0 0 8px;letter-spacing:-.02em} h1 em{font-style:normal;color:var(--primary)}
p.lede{color:var(--sub);margin:0 0 28px;max-width:760px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(520px,1fr));gap:20px}
.card{background:var(--card);border:1px solid var(--border);border-radius:16px;padding:16px}
.card h3{margin:0;font:700 19px 'JetBrains Mono',monospace;color:var(--primary)} .card .d{color:var(--sub);margin:2px 0 10px;font-size:15px}
canvas{width:100%;aspect-ratio:16/9;border-radius:10px;display:block;background:var(--bg)}
code{display:block;margin-top:10px;font:500 13px/1.5 'JetBrains Mono',monospace;color:var(--sub);white-space:pre-wrap;word-break:break-all}
</style></head><body><div class="wrap">
<h1>thaki-vid <em>blocks</em></h1>
<p class="lede">Every diagram block for the Learn Inference lessons, animating live in the %THEME% theme. Use them in a style's SCENES as
<code style="display:inline;color:var(--fg)">B.name(ctx, t, {...options, t0: cue("s03","name")})</code>. Need something else? Add your own block in
<code style="display:inline;color:var(--fg)">&lt;work&gt;/blocks/*.js</code> and it appears here with <code style="display:inline;color:var(--fg)">thaki-vid blocks --work &lt;work&gt;</code>.</p>
<div class="grid" id="g"></div></div>
%RUNTIME%
<script>
const MODE = "%MODE%", K = THEME[MODE];
for (const k in K) document.documentElement.style.setProperty("--" + k, K[k]);
const DEMOS = %DEMOS%;
// blocks written in <work>/blocks/*.js that aren't in the list get a card with a default call
Object.keys(B).filter(n => !DEMOS.some(d => d[0] === n)).forEach(n => DEMOS.push([n, "your block", "{x:200,y:300,w:1400,h:500}"]));
const LOOP = 8, cards = [];
(async () => {
  await Promise.all(BLOCK_FONTS.map(f => document.fonts.load(f))); await loadAssets();
  DEMOS.forEach(([name, desc, opts]) => {
    const el = document.createElement("div"); el.className = "card";
    el.innerHTML = `<h3>B.${name}</h3><div class="d">${desc}</div><canvas width="1920" height="1080"></canvas><code>B.${name}(c, t, ${opts.replace(/</g, "&lt;")})</code>`;
    document.getElementById("g").appendChild(el);
    let o; try { o = Function("return " + opts)(); } catch (e) { o = {}; }
    cards.push({ name, o: Object.assign({ mode: MODE, t0: .3 }, o), c: el.querySelector("canvas").getContext("2d"), vis: false, el });
  });
  const io = new IntersectionObserver(es => es.forEach(e => { const k = cards.find(x => x.el === e.target); if (k) k.vis = e.isIntersecting; }));
  cards.forEach(k => io.observe(k.el));
  const tick = now => { const t = (now / 1000) % LOOP;
    cards.forEach(k => { if (!k.vis) return; const c = k.c; c.setTransform(1, 0, 0, 1, 0, 0); c.globalAlpha = 1; c.fillStyle = K.bg; c.fillRect(0, 0, 1920, 1080);
      try { B[k.name](c, t, k.o); } catch (e) { c.fillStyle = K.error; c.font = "600 40px Inter"; c.fillText(String(e), 60, 100); } });
    requestAnimationFrame(tick); };
  requestAnimationFrame(tick);
  window.GALLERY_READY = true;
})();
</script></body></html>"""


def build_gallery(out: Path, mode: str = "dark", work: Path | None = None) -> Path:
    from . import theme
    html = (TEMPLATE.replace("%FONTS%", FONT_LINK).replace("%RUNTIME%", runtime(work)).replace("%MODE%", mode)
            .replace("%THEME%", theme.load(work)["name"]).replace("%DEMOS%", json.dumps(DEMOS)))
    out.write_text(html)
    return out
