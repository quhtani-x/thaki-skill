// Shared runtime for the canvas styles. Contract used by render_html.py:
//   await init(timeline)   builds once (fonts loaded before the first paint)
//   setTime(t)             paints every pixel from t alone (deterministic frames)
// A style page defines: FONTS (array of CSS font specs), PAL, bg(ctx,t), and
// SCENES = {s01:(ctx,t,S)=>..., ...} where S is the scene row (start, dur, cues, words).
// Scenes are drawn on their own layer and cross-faded at every boundary.
const W = 1920, H = 1080;
// ---- theme: HUMAIN unless <work>/theme.json overrides it --------------------------------
const THEME = window.THAKI_THEME || null;
const ALIAS = { lime: "primary", green: "primary", mint: "accent", ink: "fg", red: "error", onp: "onPrimary", g2: "glow2", g3: "glow3", mid: "glow2" };
// a style's palette with every key the theme defines replaced by the theme's value
function themed(mode, pal) {
  const t = THEME && THEME[mode]; if (!t) return pal;
  const out = {}; for (const k in pal) { const tk = ALIAS[k] || k; out[k] = t[tk] || pal[k]; } return out;
}
// ---- images from <work>/assets, preloaded so every frame is deterministic ----------------
const IMG = {};
async function loadAssets() {
  const a = window.THAKI_ASSETS || {};
  await Promise.all(Object.entries(a).map(([k, src]) => new Promise(res => { const im = new Image(); im.onload = () => { IMG[k] = im; res(); }; im.onerror = res; im.src = src; })));
}
function img(c, name, x, y, w, h, alpha = 1) { const im = IMG[name]; if (!im || alpha <= 0) return; c.save(); c.globalAlpha *= alpha; c.drawImage(im, x, y, w, h); c.restore(); }
let TL = null, SC = [];
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const lerp = (a, b, t) => a + (b - a) * t;
const Ez = {
  lin: t => t,
  out: t => 1 - Math.pow(1 - t, 3),
  in: t => t * t * t,
  inOut: t => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2,
  back: t => { const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2); },
  elastic: t => t <= 0 ? 0 : t >= 1 ? 1 : Math.pow(2, -10 * t) * Math.sin((t * 10 - .75) * (2 * Math.PI / 3)) + 1,
};
// progress of an animation that starts at t0 and lasts d seconds
const P = (t, t0, d = .6, e = Ez.out) => e(clamp((t - t0) / d));
const between = (t, a, b) => t >= a && t < b;
const fmt = (x, n = 0) => x.toFixed(n);

function sceneRow(id) { return SC.find(s => s.id === id); }
function cue(id, n) { const s = sceneRow(id); if (!s || !(n in s.cues)) throw new Error(`no cue ${id}.${n}`); return s.cues[n]; }
// the words of a scene spoken by time t
function spoken(S, t) { return S.words.filter(w => w[1] <= t).map(w => w[0]).join(" "); }

// ---- canvas helpers -------------------------------------------------------
function rr(c, x, y, w, h, r) { r = Math.min(r, w / 2, h / 2); c.beginPath(); c.moveTo(x + r, y); c.arcTo(x + w, y, x + w, y + h, r);
  c.arcTo(x + w, y + h, x, y + h, r); c.arcTo(x, y + h, x, y, r); c.arcTo(x, y, x + w, y, r); c.closePath(); }
function txt(c, s, x, y, o = {}) {
  c.save(); c.font = o.font || "500 32px Inter"; c.fillStyle = o.color || "#000"; c.textAlign = o.align || "left";
  c.textBaseline = o.base || "alphabetic"; if (o.alpha != null) c.globalAlpha *= o.alpha;
  if (o.ls) c.letterSpacing = o.ls + "px";
  if (o.glow) { c.shadowColor = o.glow; c.shadowBlur = o.blur || 18; }
  c.fillText(s, x, y); const w = c.measureText(s).width; c.restore(); return w; }
function measure(c, s, font) { c.save(); c.font = font; const w = c.measureText(s).width; c.restore(); return w; }
// a polyline drawn up to fraction p of its length; returns the tip
function polyline(c, pts, p = 1) {
  if (p <= 0 || pts.length < 2) return pts[0];
  const seg = [0]; for (let i = 1; i < pts.length; i++) seg.push(seg[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  const L = seg[seg.length - 1] * clamp(p); c.beginPath(); c.moveTo(pts[0][0], pts[0][1]); let tip = pts[0], ang = 0;
  for (let i = 1; i < pts.length; i++) {
    const [ax, ay] = pts[i - 1], [bx, by] = pts[i]; ang = Math.atan2(by - ay, bx - ax);
    if (seg[i] <= L) { c.lineTo(bx, by); tip = [bx, by]; continue; }
    const f = (L - seg[i - 1]) / (seg[i] - seg[i - 1] || 1); tip = [ax + f * (bx - ax), ay + f * (by - ay)]; c.lineTo(tip[0], tip[1]); break;
  }
  c.stroke(); return [tip[0], tip[1], ang];
}
function arrow(c, pts, p, head = 16) {
  if (p <= 0) return; const r = polyline(c, pts, p); if (!r || r.length < 3) return;
  const [x, y, a] = r; c.beginPath(); c.moveTo(x - head * Math.cos(a - .45), y - head * Math.sin(a - .45)); c.lineTo(x, y);
  c.lineTo(x - head * Math.cos(a + .45), y - head * Math.sin(a + .45)); c.stroke();
}
// point at fraction f along a polyline
function along(pts, f) {
  const seg = [0]; for (let i = 1; i < pts.length; i++) seg.push(seg[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  const L = seg[seg.length - 1] * clamp(f);
  for (let i = 1; i < pts.length; i++) if (seg[i] >= L) { const g = (L - seg[i - 1]) / (seg[i] - seg[i - 1] || 1);
    return [lerp(pts[i - 1][0], pts[i][0], g), lerp(pts[i - 1][1], pts[i][1], g)]; }
  return pts[pts.length - 1];
}
// deterministic pseudo-random in [0,1)
function rnd(i) { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); }
function hexA(hex, a) { const n = parseInt(hex.slice(1), 16); return `rgba(${n >> 16 & 255},${n >> 8 & 255},${n & 255},${a})`; }
function mix(h1, h2, f) { const a = parseInt(h1.slice(1), 16), b = parseInt(h2.slice(1), 16);
  const ch = s => Math.round(lerp(a >> s & 255, b >> s & 255, f)); return `rgb(${ch(16)},${ch(8)},${ch(0)})`; }

// ---- runtime --------------------------------------------------------------
let cv, cx, layers = [];
window.init = async function (tl) {
  TL = tl; SC = tl.scenes;
  const fonts = (typeof FONTS !== "undefined" ? FONTS : []).concat(typeof BLOCK_FONTS !== "undefined" ? BLOCK_FONTS : []);
  await Promise.all(fonts.map(f => document.fonts.load(f)));
  await loadAssets();
  cv = document.getElementById("c"); cv.width = W; cv.height = H; cx = cv.getContext("2d");
  layers = [0, 1].map(() => { const o = document.createElement("canvas"); o.width = W; o.height = H; return o; });
  // warm every face on a canvas so the first captured frame never paints a fallback font
  const wc = layers[0].getContext("2d"); fonts.forEach(f => { wc.font = f; wc.fillText("Warm 0123 xyz", 10, 100); });
  await new Promise(r => setTimeout(r, 300)); wc.clearRect(0, 0, W, H);
  if (window.setup) window.setup();
  return { total: tl.total, scenes: SC.length };
};
const XF = 0.35;   // half-width of the cross-fade at each scene boundary
window.setTime = function (t) {
  cx.setTransform(1, 0, 0, 1, 0, 0); cx.globalAlpha = 1; cx.clearRect(0, 0, W, H);
  bg(cx, t);
  const live = [];
  SC.forEach((S, i) => {
    const a = i === 0 ? -1 : S.start - XF, b = i === SC.length - 1 ? 1e9 : S.start + S.dur + XF;
    if (t >= a && t < b) live.push([S, i]);
  });
  live.slice(-2).forEach(([S, i], k) => {
    const fin = i === 0 ? 1 : clamp((t - (S.start - XF)) / (2 * XF));
    const fout = i === SC.length - 1 ? 1 : clamp(((S.start + S.dur + XF) - t) / (2 * XF));
    const alpha = Ez.inOut(Math.min(fin, fout)); if (alpha <= 0) return;
    const L = layers[k], c = L.getContext("2d"); c.setTransform(1, 0, 0, 1, 0, 0); c.globalAlpha = 1; c.clearRect(0, 0, W, H);
    const f = SCENES[S.id] || SCENES._default; if (f) f(c, t, S);   // _default: any scene without its own function
    cx.globalAlpha = alpha; cx.drawImage(L, 0, 0); cx.globalAlpha = 1;
  });
  if (window.overlay) overlay(cx, t);
  return true;
};
