"""Build an interactive explainer web page from a narrated project.

    thaki-vid page <work> [--styles neon,editorial,console,whiteboard,3b1b] [--out page.html]

One section per narration scene: kicker, title, the narration as a clickable transcript,
an optional takeaway callout, and that scene's animation running LIVE in the browser
(the canvas styles and the whiteboard paint any moment from t alone), with
Play / Pause / Step / Replay, a step caption per cue and a progress bar. Audio is the
project's narration; each section plays its own slice. "Play all" runs the whole thing,
scrolling with it. A switcher swaps the visual style without reloading. The 3b1b style
is a rendered video, so it plays the scene's stretch of <work>/3b1b.mp4 (kept next to
the page); everything else is embedded, so the page is one file.
"""
from __future__ import annotations

import base64
import json
import re
import subprocess
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent
SPECIAL = ("whiteboard", "3b1b")          # everything else is a canvas style page
LIGHT = {"editorial", "whiteboard"}
LABEL = {"neon": "Neon", "editorial": "Editorial", "console": "Live console", "whiteboard": "Whiteboard", "3b1b": "3Blue1Brown"}


def _is_light(work: Path, style: str) -> bool:
    if style in LIGHT or style in ("neon", "console", "3b1b"):
        return style in LIGHT
    return 'themed("light"' in (work / f"{style}.html").read_text()      # custom styles declare their mode


def _canvas_doc(work: Path, style: str) -> str:
    from .compose import compose
    return compose(work, style)


def _whiteboard_doc(work: Path) -> tuple[str, dict]:
    if (work / "build_board.py").exists():
        subprocess.run([sys.executable, str(work / "build_board.py"), str(work)], check=True)
    job = work / "wb_job"
    if not (job / "scene_plan.timed.json").exists():
        raise SystemExit("whiteboard: no build_board.py / wb_job in the work dir (thaki-vid new <work> --style whiteboard)")
    wb = PKG / "whiteboard"
    css = (wb / "vendor" / "katex.min.css").read_text()
    for f in (wb / "vendor" / "fonts").glob("*.woff2"):
        css = css.replace(f"url(fonts/{f.name})", "url(data:font/woff2;base64," + base64.b64encode(f.read_bytes()).decode() + ")")
    css = re.sub(r",url\(fonts/[^)]+\) format\(\"(woff|truetype)\"\)", "", css)
    doc = (wb / "board.html").read_text()
    doc = doc.replace('<link rel="stylesheet" href="vendor/katex.min.css">', "<style>" + css + "</style>")
    doc = doc.replace('<script src="vendor/katex.min.js"></script>', "<script>" + (wb / "vendor" / "katex.min.js").read_text() + "</script>")
    doc = doc.replace("</head>", "<style>" + (wb / "humain.css").read_text() + "</style></head>", 1)
    data = {"plan": json.loads((job / "scene_plan.timed.json").read_text()),
            "clock": json.loads((job / "scene_clock.json").read_text())["durations"]}
    return doc, data


def _sentences(text: str) -> list[str]:
    return [s.strip() for s in re.findall(r"[^.!?]+[.!?]*", text) if s.strip()]


def _steps(sc: dict, row: dict) -> list[dict]:
    """One step per cue, in spoken order, captioned by the sentence that contains it."""
    sents = _sentences(sc["narration"])
    out = []
    for name, t in sorted(row["cues"].items(), key=lambda kv: kv[1]):
        phrase = sc["cues"][name]
        sent = next((s for s in sents if phrase.lower() in s.lower()), phrase)
        out.append({"t": t, "caption": sent, "phrase": phrase})
    return out


def build(work: Path, styles: list[str], out: Path, embed_audio: bool = True, downloads: bool = False) -> Path:
    from .narrate import load_script
    tl = json.loads((work / "timeline.json").read_text())
    script = load_script(work / "script.py")
    by_id = {s["id"]: s for s in script.SCENES}
    sections = []
    for row in tl["scenes"]:
        sc = by_id[row["id"]]
        sections.append({"id": row["id"], "title": sc.get("title", row["title"]), "kicker": sc.get("kicker", ""),
                         "takeaway": sc.get("takeaway", ""), "start": row["start"], "end": row["start"] + row["dur"],
                         "words": row["words"], "steps": _steps(sc, row)})
    docs, extra = {}, {}
    for st in styles:
        if st == "whiteboard":
            docs[st], extra["whiteboard"] = _whiteboard_doc(work)
        elif st == "3b1b":
            video = work / "3b1b.mp4"
            if not video.exists():
                raise SystemExit(f"3b1b: render it first (thaki-vid render {work} --style 3b1b) -> {video}")
            rel = Path(__import__("os").path.relpath(video, out.parent)).as_posix()
            docs[st] = None; extra["3b1b"] = {"src": rel}
        elif (work / f"{st}.html").exists():
            docs[st] = _canvas_doc(work, st)
        else:
            raise SystemExit(f"style {st}: no {st}.html in {work}")
    audio = ("data:audio/mp4;base64," + base64.b64encode((work / "narration.m4a").read_bytes()).decode()
             if embed_audio else Path(__import__("os").path.relpath(work / "narration.m4a", out.parent)).as_posix())
    data = {"title": tl["title"], "subtitle": tl.get("subtitle", ""), "intro": getattr(script, "INTRO", ""),
            "total": tl["total"], "sections": sections, "styles": styles, "labels": {s: LABEL.get(s, s.replace("_", " ").title()) for s in styles},
            "dark": [s for s in styles if not _is_light(work, s)],
            "downloads": [f.name for f in (work / f"{s}.mp4" for s in styles) if f.exists()] if downloads else [], "extra": extra, "timeline": tl}
    # embedded documents contain </script>; escape it so the page's own script tag survives
    safe = lambda o: json.dumps(o).replace("</", "<\\/").replace("<!--", "<\\!--")
    page = TEMPLATE.replace("/*DATA*/", "window.DATA=" + safe(data) + ";window.DOCS=" + safe(docs) + ";")
    from . import theme
    th = theme.load(work)
    css = lambda m: (f"--bg:{th[m]['bg']};--card:{th[m]['card']};--muted:{th[m]['muted']};--border:{th[m]['border']};--fg:{th[m]['fg']};"
                     f"--sub:{th[m]['sub']};--accent:{th[m]['primary']};--accent2:{th[m]['accent']};--on:{th[m]['onPrimary']}")
    page = page.replace("/*THEME*/", f":root{{{css('dark')}}} body.light{{{css('light')}}}")
    page = page.replace("%AUDIO%", audio).replace("%TITLE%", tl["title"])
    out.write_text(page)
    print(f"{out}  ({out.stat().st_size / 1e6:.1f} MB, {len(sections)} sections, styles: {', '.join(styles)})", file=sys.stderr)
    return out


TEMPLATE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>%TITLE%</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;700&display=swap">
<style>
:root{--bg:#0A0F0D;--card:#141A17;--muted:#1E2622;--border:#2A3530;--fg:#E8EEEB;--sub:#93A49C;--accent:#D0F94A;--accent2:#00D49C;--on:#0A0F0D;--hl:rgba(208,249,74,.22)}
body.light{--bg:#F5F5F5;--card:#FFFFFF;--muted:#EEEEEE;--border:#E0E0E0;--fg:#0A0F0D;--sub:#6B6B6B;--accent:#00795A;--accent2:#00D49C;--on:#FFFFFF;--hl:rgba(0,212,156,.25)}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:120px}
body{margin:0;background:var(--bg);color:var(--fg);font:400 18px/1.65 Inter,system-ui,sans-serif;transition:background .3s,color .3s}
.wrap{max-width:960px;margin:0 auto;padding:0 24px}
header.hero{padding:64px 0 24px}
h1{font-size:clamp(34px,5vw,54px);line-height:1.1;margin:0 0 14px;font-weight:800;letter-spacing:-.02em}
h1 em{font-style:normal;color:var(--accent)}
.lede{color:var(--sub);max-width:680px;margin:0}
.bar{display:flex;flex-wrap:wrap;gap:12px;align-items:center;margin-top:26px}
.seg{display:inline-flex;background:var(--muted);border:1px solid var(--border);border-radius:12px;padding:4px;gap:2px}
.seg button{border:0;background:none;color:var(--sub);font:600 14px Inter;padding:8px 14px;border-radius:9px;cursor:pointer}
.seg button.on{background:var(--accent);color:var(--on)}
.btn{display:inline-flex;align-items:center;gap:8px;border:1px solid var(--border);background:var(--card);color:var(--fg);font:600 15px Inter;padding:10px 16px;border-radius:11px;cursor:pointer}
.btn:hover{border-color:var(--accent)} .btn.primary{background:var(--accent);color:var(--on);border-color:var(--accent)}
.btn:disabled{opacity:.45;cursor:default}
.btn svg{width:14px;height:14px;fill:currentColor}
nav.toc{position:sticky;top:0;z-index:5;background:color-mix(in srgb,var(--bg) 88%,transparent);backdrop-filter:blur(10px);border-bottom:1px solid var(--border)}
nav.toc .wrap{display:flex;flex-wrap:wrap;gap:4px 6px;padding-top:12px;padding-bottom:12px}
nav.toc a{color:var(--sub);text-decoration:none;font:500 14px Inter;padding:6px 10px;border-radius:8px}
nav.toc a.on{background:var(--accent);color:var(--on)}
nav.toc a span{opacity:.6;margin-right:4px}
section.sec{padding:56px 0 8px}
.kick{font:700 13px Inter;letter-spacing:.14em;text-transform:uppercase;color:var(--accent)}
h2{font-size:32px;line-height:1.2;margin:6px 0 16px;letter-spacing:-.01em}
.tx{margin:0 0 22px;max-width:780px}
.tx .w{cursor:pointer;border-radius:4px;transition:background .15s,color .15s}
.tx .w:hover{background:var(--muted)}
.tx .w.said{color:var(--fg)} .tx.live .w{color:var(--sub)} .tx.live .w.said{color:var(--fg)}
.tx .w.now{background:var(--hl);color:var(--fg)}
.card{background:var(--card);border:1px solid var(--border);border-radius:18px;padding:16px}
.stage{position:relative;width:100%;aspect-ratio:16/9;border-radius:12px;overflow:hidden;background:var(--muted)}
.stage iframe{position:absolute;left:0;top:0;width:1920px;height:1080px;border:0;transform-origin:0 0;pointer-events:none}
.stage video{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;background:#0A0F0D}
.stage .load{position:absolute;inset:0;display:grid;place-items:center;color:var(--sub);font:500 14px Inter}
.prog{display:flex;gap:4px;margin:16px 2px 12px;cursor:pointer}
.prog i{flex:1;height:4px;border-radius:3px;background:var(--border);position:relative;overflow:hidden}
.prog i b{position:absolute;inset:0;width:0;background:var(--accent)}
.cap{min-height:56px;margin:0 2px 14px;font-size:17px}
.cap mark{background:var(--hl);color:inherit;border-radius:4px;padding:0 2px}
.ctl{display:flex;flex-wrap:wrap;align-items:center;gap:10px}
.ctl .stepn{margin-left:auto;color:var(--sub);font:500 15px Inter}
.ctl .clock{font:500 14px 'JetBrains Mono';color:var(--sub)}
.take{margin:22px 0 0;border-left:3px solid var(--accent);background:color-mix(in srgb,var(--accent) 7%,var(--card));border-radius:0 14px 14px 0;padding:14px 20px}
.take .kick{font-size:12px}
footer{color:var(--sub);font-size:14px;padding:64px 0}
/*THEME*/
.dl{display:flex;flex-wrap:wrap;gap:10px;margin-top:14px}.dl a{color:var(--accent);font:600 15px Inter;text-decoration:none;border:1px solid var(--border);border-radius:10px;padding:8px 12px}
@media (max-width:640px){body{font-size:16px}h2{font-size:26px}.ctl .stepn{width:100%;margin:0}}
</style></head><body>
<header class="hero wrap">
  <h1 id="h1"></h1><p class="lede" id="lede"></p>
  <div class="bar"><div class="seg" id="styles" role="tablist" aria-label="Visual style"></div>
    <button class="btn primary" id="playall"><svg viewBox="0 0 14 14"><path d="M3 1.5v11l9-5.5z"/></svg>Play all</button>
    <span class="clock" id="total"></span></div>
</header>
<nav class="toc"><div class="wrap" id="toc"></div></nav>
<main class="wrap" id="main"></main>
<footer class="wrap">Narrated and animated with thaki-vid. Click any word to jump there; Step moves one idea at a time.<div class="dl" id="dl"></div></footer>
<audio id="aud" preload="auto" src="%AUDIO%"></audio>
<script>
/*DATA*/
const D = window.DATA, DOCS = window.DOCS, aud = document.getElementById("aud");
const ICON = {play:'<svg viewBox="0 0 14 14"><path d="M3 1.5v11l9-5.5z"/></svg>', pause:'<svg viewBox="0 0 14 14"><path d="M3 2h3v10H3zM8 2h3v10H8z"/></svg>',
  step:'<svg viewBox="0 0 14 14"><path d="M2 2v10l7-5zM10 2h2v10h-2z"/></svg>', replay:'<svg viewBox="0 0 14 14"><path d="M7 2a5 5 0 1 1-4.6 3H.8L3.5 1.8 6.2 5H4.1A3.4 3.4 0 1 0 7 3.6z"/></svg>'};
const fmt = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
const esc = s => String(s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
let style = D.styles[0], active = null, playAll = false;
document.getElementById("h1").innerHTML = esc(D.title).replace(/(\S+)$/, "<em>$1</em>");
document.getElementById("lede").textContent = D.intro || D.subtitle;
document.getElementById("total").textContent = fmt(D.total) + " narrated";

// ---- sections ------------------------------------------------------------------------------
const S = D.sections.map((sec, i) => {
  const el = document.createElement("section"); el.className = "sec"; el.id = sec.id;
  const n = String(i + 1).padStart(2, "0");
  el.innerHTML = `<div class="kick">${esc(sec.kicker || "Part " + n)}</div><h2>${esc(sec.title)}</h2>
    <p class="tx">${sec.words.map((w, k) => `<span class="w" data-k="${k}">${esc(w[0])}</span>`).join(" ")}</p>
    <div class="card"><div class="stage"><div class="load">loading…</div></div>
      <div class="prog">${sec.steps.map(() => "<i><b></b></i>").join("")}</div>
      <div class="cap"></div>
      <div class="ctl"><button class="btn primary" data-a="play">${ICON.play}Play</button><button class="btn" data-a="pause">${ICON.pause}Pause</button>
        <button class="btn" data-a="step">${ICON.step}Step</button><button class="btn" data-a="replay">${ICON.replay}Replay</button>
        <span class="clock"></span><span class="stepn"></span></div></div>
    ${sec.takeaway ? `<div class="take"><div class="kick">Key idea</div>${esc(sec.takeaway)}</div>` : ""}`;
  document.getElementById("main").appendChild(el);
  const a = document.createElement("a"); a.href = "#" + sec.id; a.innerHTML = `<span>${i + 1}.</span>${esc(sec.title)}`;
  document.getElementById("toc").appendChild(a);
  const o = {sec, el, i, link: a, stage: el.querySelector(".stage"), words: [...el.querySelectorAll(".w")], tx: el.querySelector(".tx"),
    bars: [...el.querySelectorAll(".prog b")], cap: el.querySelector(".cap"), clock: el.querySelector(".clock"), stepn: el.querySelector(".stepn"),
    btn: Object.fromEntries([...el.querySelectorAll("[data-a]")].map(b => [b.dataset.a, b])), view: null, t: sec.end - 0.6, ready: false};
  o.btn.play.onclick = () => play(o); o.btn.pause.onclick = () => pause();
  o.btn.step.onclick = () => step(o); o.btn.replay.onclick = () => { seek(o, sec.start); play(o); };
  o.words.forEach(w => w.onclick = () => { seek(o, sec.words[+w.dataset.k][1]); play(o); });
  el.querySelector(".prog").onclick = e => { const k = [...e.currentTarget.children].indexOf(e.target.closest("i")); if (k >= 0) { pause(); seek(o, stepPose(o, k)); } };
  return o;
});

// ---- views: a live style in an iframe, or the 3b1b video -------------------------------------
function makeView(o) {
  o.stage.querySelector("iframe,video")?.remove(); o.ready = false;
  const load = o.stage.querySelector(".load"); load.style.display = "grid";
  if (style === "3b1b") {
    const v = document.createElement("video"); v.src = D.extra["3b1b"].src; v.muted = true; v.preload = "metadata"; v.playsInline = true;
    v.addEventListener("loadeddata", () => { load.style.display = "none"; o.ready = true; paint(o, o.t); }, {once: true});
    o.stage.appendChild(v); o.view = {kind: "video", v}; v.currentTime = o.t; return;
  }
  const f = document.createElement("iframe"); f.setAttribute("aria-hidden", "true"); f.srcdoc = DOCS[style];
  f.onload = async () => {
    const w = f.contentWindow;
    if (style === "whiteboard") { await w.document.fonts.ready; w.init(D.extra.whiteboard.plan, D.extra.whiteboard.clock); }
    else await w.init(D.timeline);
    load.style.display = "none"; o.ready = true; fit(o); paint(o, o.t);
  };
  o.stage.appendChild(f); o.view = {kind: "frame", f}; fit(o);
}
function fit(o) { const f = o.stage.querySelector("iframe"); if (f) f.style.transform = `scale(${o.stage.clientWidth / 1920})`; }
addEventListener("resize", () => S.forEach(fit));
function paint(o, t) {
  o.t = t;
  if (o.ready) {
    if (o.view.kind === "frame") o.view.f.contentWindow.setTime(t);
    else if (Math.abs(o.view.v.currentTime - t) > (active === o && !aud.paused ? 0.25 : 0.01)) o.view.v.currentTime = t;
  }
  const sec = o.sec, live = active === o && !aud.paused;
  o.tx.classList.toggle("live", live || active === o);
  let now = -1; o.words.forEach((w, k) => { const said = sec.words[k][1] <= t; w.classList.toggle("said", said); if (said) now = k; });
  o.words.forEach((w, k) => w.classList.toggle("now", live && k === now && t < sec.words[k][2] + .25));
  const k = stepAt(o, t);
  o.bars.forEach((b, j) => { const a = sec.steps[j].t, z = j + 1 < sec.steps.length ? sec.steps[j + 1].t : sec.end;
    b.style.width = (t >= z ? 100 : t <= a ? 0 : (t - a) / (z - a) * 100) + "%"; });
  const st = sec.steps[Math.max(0, k)];
  o.cap.innerHTML = k < 0 ? "<span style='color:var(--sub)'>Press Play, or Step through it one idea at a time.</span>"
    : esc(st.caption).replace(new RegExp(st.phrase.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "i"), m => `<mark>${m}</mark>`);
  o.stepn.textContent = `Step ${Math.max(1, k + 1)} of ${sec.steps.length}`;
  o.clock.textContent = `${fmt(Math.max(0, t - sec.start))} / ${fmt(sec.end - sec.start)}`;
  o.btn.play.disabled = live; o.btn.pause.disabled = !live;
}
const stepAt = (o, t) => { let k = -1; o.sec.steps.forEach((s, j) => { if (t >= s.t - 0.02) k = j; }); return k; };
// where Step lands: just after the cue's animation settles, before the next cue
const stepPose = (o, k) => { const s = o.sec.steps, nx = k + 1 < s.length ? s[k + 1].t : o.sec.end; return Math.min(s[k].t + 1.6, nx - 0.05); };

// ---- transport: one narration track, one active section --------------------------------------
function seek(o, t) { if (active && active !== o) stop(); active = o; aud.currentTime = t; paint(o, t); }
function play(o) {
  if (active && active !== o) stop();
  active = o; if (aud.currentTime < o.sec.start - .05 || aud.currentTime >= o.sec.end - .05) aud.currentTime = o.sec.start;
  if (o.view?.kind === "video") o.view.v.play().catch(() => {});
  aud.play(); loop();
}
function pause() { aud.pause(); playAll = false; if (active?.view?.kind === "video") active.view.v.pause(); if (active) paint(active, aud.currentTime); }
function stop() { const o = active; aud.pause(); if (o?.view?.kind === "video") o.view.v.pause(); active = null; if (o) paint(o, o.t); }
function step(o) {
  pause(); if (active !== o) { active = o; o.t = o.sec.start; }
  const k = stepAt(o, o.t + .03), next = Math.min(k + 1, o.sec.steps.length - 1);
  seek(o, stepPose(o, k + 1 < o.sec.steps.length ? next : k));
}
let raf = 0;
function loop() {
  cancelAnimationFrame(raf);
  const tick = () => {
    const o = active; if (!o) return;
    const t = aud.currentTime;
    if (t >= o.sec.end) {
      if (playAll && o.i + 1 < S.length) { const n = S[o.i + 1]; active = n; paint(o, o.sec.end - .01);   // hand over first, so the old section repaints as idle
        n.el.scrollIntoView({behavior: "smooth", block: "start"}); if (n.view?.kind === "video") n.view.v.play().catch(() => {}); }
      else { aud.pause(); paint(o, o.sec.end - .01); if (o.view?.kind === "video") o.view.v.pause(); playAll = false; return; }
    }
    paint(active, aud.currentTime); raf = requestAnimationFrame(tick);
  };
  raf = requestAnimationFrame(tick);
}
document.getElementById("playall").onclick = () => { playAll = true; S[0].el.scrollIntoView({behavior: "smooth"}); aud.currentTime = S[0].sec.start; play(S[0]); };
addEventListener("keydown", e => { if (e.target.closest("button,input")) return;
  if (e.code === "Space" && active) { e.preventDefault(); aud.paused ? play(active) : pause(); }
  if (e.code === "ArrowRight" && active) step(active); });

// ---- style switcher + lazy views ---------------------------------------------------------------
const seg = document.getElementById("styles");
D.styles.forEach(s => { const b = document.createElement("button"); b.textContent = D.labels[s]; b.setAttribute("role", "tab");
  b.onclick = () => setStyle(s); seg.appendChild(b); });
const seen = new Set();
function setStyle(s) {
  style = s; pause(); document.body.classList.toggle("light", !D.dark.includes(s));
  [...seg.children].forEach((b, i) => b.classList.toggle("on", D.styles[i] === s));
  S.forEach(o => { o.view = null; o.ready = false; o.stage.querySelector("iframe,video")?.remove(); if (seen.has(o)) makeView(o); });
}
const io = new IntersectionObserver(es => es.forEach(e => { const o = S.find(x => x.el === e.target);
  if (e.isIntersecting && !seen.has(o)) { seen.add(o); makeView(o); } }), {rootMargin: "400px 0px"});
S.forEach(o => { io.observe(o.el); paint(o, o.t); });
const io2 = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) S.forEach(o => o.link.classList.toggle("on", o.el === e.target)); }),
  {rootMargin: "-40% 0px -55% 0px"});
S.forEach(o => io2.observe(o.el));
(D.downloads || []).forEach(f => { const a = document.createElement("a"); a.href = f; a.download = ""; a.textContent = "⬇ " + f; document.getElementById("dl").appendChild(a); });
setStyle(style);
</script></body></html>
"""
