// thaki-vid blocks: an LLM-inference diagram library for the canvas styles.
// Scope: the Learn Inference topics only — tokens and the generation loop, matrices,
// transformer layers, KV cache, GPU memory, batching, benchmarking, roofline, quantization,
// speculative decoding, prefix caching, parallelism, image/audio/embedding models,
// autoscaling and rollouts. Every block is a pure function of t:
//     B.<name>(ctx, t, {x, y, ..., t0})      t0 = when it starts (use cue("s03","name"))
// Colours come from the theme (HUMAIN by default): pass mode:"light"|"dark", or nothing to
// follow the style's PAL. Need something else? Write your own block in <work>/blocks/*.js
// (B.myBlock = (c, t, o) => { ... }) — see CONTRIBUTING.md.
const BLOCK_FONTS = ["600 26px Inter", "700 30px Inter", "500 22px Inter", "600 22px 'JetBrains Mono'", "700 28px 'JetBrains Mono'"];
const B = {};
const BF = (w, s) => `${w} ${s}px Inter`, BM = (w, s) => `${w} ${s}px 'JetBrains Mono'`;

// normalised palette: primary, accent, fg, sub, card, muted, border, bg, error, onPrimary
function bp(o = {}) {
  let mode = o.mode;
  if (!mode && typeof PAL !== "undefined" && PAL.bg) { const n = parseInt(PAL.bg.slice(1), 16); mode = ((n >> 16) + (n >> 8 & 255) + (n & 255)) / 3 > 128 ? "light" : "dark"; }
  mode = mode || "dark";
  const fall = mode === "dark"
    ? { bg: "#0A0F0D", card: "#141A17", muted: "#1E2622", border: "#2A3530", fg: "#E8EEEB", sub: "#93A49C", primary: "#D0F94A", accent: "#00D49C", glow2: "#95B432", error: "#F87171", onPrimary: "#0A0F0D" }
    : { bg: "#F5F5F5", card: "#FFFFFF", muted: "#EEEEEE", border: "#E0E0E0", fg: "#0A0F0D", sub: "#6B6B6B", primary: "#00795A", accent: "#00D49C", glow2: "#009B72", error: "#B91C1C", onPrimary: "#FFFFFF" };
  return Object.assign({}, fall, (THEME && THEME[mode]) || {}, o.pal || {}, { mode });
}
const T0 = o => o.t0 || 0;
function chipB(c, x, y, label, col, p, K, o = {}) {           // a rounded token chip; returns its width
  const f = o.font || BM(600, o.size || 22), w = measure(c, label, f) + 28, h = (o.size || 22) * 2;
  if (p <= 0) return w;
  c.save(); c.globalAlpha *= clamp(p); rr(c, x, y - h / 2, w, h, 10); c.fillStyle = o.fill || K.card; c.fill();
  c.lineWidth = 2; c.strokeStyle = col; c.stroke(); txt(c, label, x + 14, y + 1, { font: f, color: o.text || K.fg, base: "middle" }); c.restore();
  return w;
}
function labelB(c, s, x, y, p, K, o = {}) { if (p > 0) txt(c, s, x, y, Object.assign({ font: BF(500, 22), color: K.sub, alpha: p }, o)); }

// ---- tokens & the generation loop -------------------------------------------------------------
// tokens: chips appearing one by one. {words:[...], ids:[...]?, step:.35, hot:i}
B.tokens = (c, t, o) => {
  const K = bp(o); let x = o.x;
  (o.words || []).forEach((w, i) => {
    const p = P(t, T0(o) + i * (o.step ?? .35), .3), col = i === o.hot ? K.primary : (i % 2 ? K.accent : K.primary);
    const wd = chipB(c, x, o.y + 10 * (1 - clamp(p)), w, col, p, K, o);
    if (o.ids && o.ids[i] != null) labelB(c, String(o.ids[i]), x + wd / 2, o.y + 52, P(t, T0(o) + .6 + i * (o.step ?? .35), .3), K, { align: "center", font: BM(600, 18), color: K.primary });
    x += wd + 10;
  });
  return x;
};
// layers: a stack of transformer layers; pulses: [t,...] each sends a wave through them
B.layers = (c, t, o) => {
  const K = bp(o), n = o.n || 8, gap = 12, sw = (o.w - gap * (n - 1)) / n;
  for (let k = 0; k < n; k++) {
    const a = P(t, T0(o) + k * .06, .4);
    const L = (o.pulses || []).reduce((m, s0) => { const f = (t - s0) / (o.pulseDur || 1.4); return f > 0 && f < 1.15 ? Math.max(m, clamp(1 - Math.abs(f * n - k - .5) / 1.1)) : m; }, 0);
    if (a <= 0) continue;
    c.save(); c.globalAlpha *= a; rr(c, o.x + k * (sw + gap), o.y, sw, o.h, 8); c.fillStyle = mix(K.card, K.primary, L * .55); c.fill();
    c.lineWidth = 2; c.strokeStyle = L > .05 ? K.primary : K.border; c.stroke(); c.restore();
  }
  if (o.label) labelB(c, o.label, o.x + o.w / 2, o.y + o.h + 34, P(t, T0(o) + .4, .5), K, { align: "center" });
};
// softmax: logits morph into probabilities at tProbs; pick highlights the winner at tPick
B.softmax = (c, t, o) => {
  const K = bp(o), lg = o.logits, z = lg.map(Math.exp), Z = z.reduce((a, b) => a + b), pr = z.map(v => v / Z);
  const m = P(t, o.tProbs ?? 1e9, 1, Ez.inOut), bw = o.barW || 60, gap = 20, top = Math.max(...lg);
  o.labels.forEach((lab, i) => {
    const a = P(t, T0(o) + i * .08, .5), hgt = lerp(lg[i] / top, pr[i] / pr[0], m) * o.h * a, X = o.x + i * (bw + gap), hot = i === 0 && t >= (o.tPick ?? 1e9);
    c.save(); rr(c, X, o.y + o.h - hgt, bw, hgt, 6); c.fillStyle = hot ? K.primary : hexA(K.accent, .8); c.fill(); c.restore();
    labelB(c, lab, X + bw / 2, o.y + o.h + 28, a, K, { align: "center", font: BM(600, 18), color: hot ? K.primary : K.sub });
    labelB(c, m > .5 ? fmt(pr[i] * 100) + "%" : fmt(lg[i], 1), X + bw / 2, o.y + o.h - hgt - 10, a, K, { align: "center", font: BM(600, 18), color: K.fg });
  });
};

// ---- matrices ----------------------------------------------------------------------------------
// matrix: rows x cols cells; fill(r,k,t) -> 0..1 (default: sweep left to right from t0)
B.matrix = (c, t, o) => {
  const K = bp(o), s = o.cell || 26, g = 4, col = o.color || K.accent;
  for (let r = 0; r < o.rows; r++) for (let k = 0; k < o.cols; k++) {
    const f = o.fill ? o.fill(r, k, t) : P(t, T0(o) + k * .08, .3);
    c.save(); rr(c, o.x + k * (s + g), o.y + r * (s + g), s, s, 4);
    c.fillStyle = f > 0 ? hexA(col, .2 + .7 * f) : K.muted; c.fill(); c.strokeStyle = K.border; c.lineWidth = 1; c.stroke(); c.restore();
  }
  const w = o.cols * (s + g) - g, h = o.rows * (s + g) - g;
  if (o.label) labelB(c, o.label, o.x + w / 2, o.y - 14, P(t, T0(o), .4), K, { align: "center", font: BM(600, 20), color: K.fg });
  return { w, h };
};
// matmul: A [m x k] · B [k x n] = C [m x n]; C fills as the sweep passes. {m,k,n,cell,labels:["X","W","Y"]}
B.matmul = (c, t, o) => {
  const K = bp(o), s = o.cell || 22, g = 4, lab = o.labels || ["X", "W", "Y"], dur = o.dur || 2;
  const a = B.matrix(c, t, { x: o.x, y: o.y, rows: o.m, cols: o.k, cell: s, t0: T0(o), color: K.accent, label: `${lab[0]}  ${o.m}×${o.k}`, mode: o.mode });
  const bx = o.x + a.w + 50;
  txt(c, "×", bx - 34, o.y + a.h / 2 + 12, { font: BF(700, 36), color: K.sub, alpha: P(t, T0(o), .4) });
  const b = B.matrix(c, t, { x: bx, y: o.y, rows: o.k, cols: o.n, cell: s, t0: T0(o) + .2, color: K.primary, label: `${lab[1]}  ${o.k}×${o.n}`, mode: o.mode });
  const cx = bx + b.w + 60;
  txt(c, "=", cx - 40, o.y + a.h / 2 + 12, { font: BF(700, 36), color: K.sub, alpha: P(t, T0(o) + .4, .4) });
  const sw = (t - T0(o) - .8) / dur;
  B.matrix(c, t, { x: cx, y: o.y, rows: o.m, cols: o.n, cell: s, color: K.primary, label: `${lab[2]}  ${o.m}×${o.n}`, mode: o.mode,
    fill: (r, k) => clamp((sw * (o.m + o.n) - r - k) / 2) });
  if (o.flops) labelB(c, o.flops, o.x, o.y + Math.max(a.h, b.h) + 44, P(t, T0(o) + 1, .5), K, { font: BM(600, 20), color: K.fg });
};

// ---- KV cache -----------------------------------------------------------------------------------
// kvCache: grid layers x tokens; prompt columns fill at tPrefill, then one column per decode step in steps:[t,...]
B.kvCache = (c, t, o) => {
  const K = bp(o), s = o.cell || 20, g = 4, L = o.layers || 6, n0 = o.prompt || 8, steps = o.steps || [];
  const cols = n0 + steps.filter(s0 => t >= s0).length;
  for (let k = 0; k < cols; k++) for (let r = 0; r < L; r++) {
    const isDec = k >= n0, f = isDec ? P(t, steps[k - n0], .3) : P(t, (o.tPrefill ?? T0(o)) + r * .12, .3);
    c.save(); rr(c, o.x + k * (s + g), o.y + r * (s + g), s, s, 3); c.fillStyle = hexA(isDec ? K.primary : K.accent, .25 + .65 * f); c.fill(); c.restore();
  }
  labelB(c, o.label || "KV cache", o.x, o.y - 16, P(t, T0(o), .4), K, { font: BM(600, 20), color: K.accent });
  if (o.bytesPerToken) labelB(c, `${cols} tokens × ${o.bytesPerToken} = ${fmt(cols * parseFloat(o.bytesPerToken))} ${o.bytesPerToken.replace(/[\d.\s]/g, "")}`,
    o.x, o.y + L * (s + g) + 28, P(t, T0(o) + .3, .4), K, { font: BM(500, 18) });
};

// ---- GPU --------------------------------------------------------------------------------------
// gpu: memory hierarchy HBM -> L2/SRAM -> compute, bytes flowing while flow(t) is truthy
B.gpu = (c, t, o) => {
  const K = bp(o), a = P(t, T0(o), .6), w = o.w || 900, h = o.h || 360, X = o.x, Y = o.y;
  if (a <= 0) return;
  c.save(); c.globalAlpha *= a;
  rr(c, X, Y, w, h, 22); c.strokeStyle = K.border; c.lineWidth = 2; c.stroke();
  const boxes = [["HBM", o.hbm || "80 GB · 3.35 TB/s", .30, K.accent], ["L2 / SRAM", o.sram || "50 MB · ~10× faster", .20, K.glow2 || K.accent], ["compute", o.compute || "989 TFLOP/s", .26, K.primary]];
  let bx = X + 30; const pts = [];
  boxes.forEach(([n, d, fw, col]) => { const bw = w * fw; rr(c, bx, Y + 50, bw, h - 100, 14); c.fillStyle = K.card; c.fill(); c.strokeStyle = col; c.lineWidth = 2; c.stroke();
    txt(c, n, bx + 16, Y + 90, { font: BF(700, 26), color: col }); txt(c, d, bx + 16, Y + 124, { font: BM(500, 18), color: K.sub });
    pts.push([bx, bx + bw]); bx += bw + w * .06; });
  c.restore();
  for (let i = 0; i < 2; i++) { const x0 = pts[i][1], x1 = pts[i + 1][0], yy = Y + h / 2 + 20;
    c.save(); c.globalAlpha *= a; c.strokeStyle = hexA(K.accent, .4); c.lineWidth = 8; c.beginPath(); c.moveTo(x0, yy); c.lineTo(x1, yy); c.stroke(); c.restore();
    if (!o.flow || o.flow(t)) for (let j = 0; j < 4; j++) { const f = ((t * (o.speed || .8)) + j / 4) % 1; c.save(); c.fillStyle = K.accent; c.globalAlpha *= a; c.fillRect(lerp(x0, x1, f) - 6, yy - 6, 12, 12); c.restore(); } }
};
// memoryBudget: one bar split into parts [[label, GB, "primary"|"accent"|"error"|hex], ...] of total GB
B.memoryBudget = (c, t, o) => {
  const K = bp(o), W = o.w || 900, Hh = o.h || 56; let x = o.x, acc = 0;
  labelB(c, o.label || `GPU memory · ${o.total} GB`, o.x, o.y - 16, P(t, T0(o), .4), K, { font: BM(600, 20), color: K.fg });
  rr(c, o.x, o.y, W, Hh, 10); c.fillStyle = K.muted; c.fill();
  o.parts.forEach(([lab, gb, col], i) => { const p = P(t, T0(o) + .3 + i * .5, .6, Ez.inOut), w = W * gb / o.total * p; if (w <= 0) return;
    const cc = K[col] || col || K.accent; c.save(); rr(c, x, o.y, w, Hh, 8); c.fillStyle = cc; c.fill(); c.restore();
    if (w > 90) txt(c, `${lab} ${gb} GB`, x + 12, o.y + Hh / 2 + 1, { font: BF(600, 18), color: K.onPrimary, base: "middle" });
    x += W * gb / o.total; acc += gb; });
  if (P(t, T0(o) + .3 + o.parts.length * .5, .4) > 0) labelB(c, `${fmt(o.total - acc)} GB free`, o.x + W, o.y + Hh + 30, 1, K, { align: "right", font: BM(500, 18) });
};
// roofline: perf = min(bw*I, peak); points [[label, intensity]] placed on it; log axes
B.roofline = (c, t, o) => {
  const K = bp(o), W = o.w || 800, Hh = o.h || 420, X = o.x, Y = o.y, ridge = o.ridge || 295;
  const lx = i => X + W * Math.log10(i) / 4, ly = v => Y + Hh - Hh * clamp(v);    // intensity 1..10^4
  const perf = i => Math.min(i / ridge, 1);
  c.save(); c.strokeStyle = K.sub; c.lineWidth = 2; polyline(c, [[X, Y], [X, Y + Hh], [X + W, Y + Hh]], P(t, T0(o), .8)); c.restore();
  const pts = Array.from({ length: 60 }, (_, k) => { const i = Math.pow(10, 4 * k / 59); return [lx(i), ly(perf(i) * .9)]; });
  c.save(); c.strokeStyle = K.primary; c.lineWidth = 5; polyline(c, pts, P(t, T0(o) + .5, 1.4, Ez.inOut)); c.restore();
  labelB(c, "ops / byte (log)", X + W, Y + Hh + 34, P(t, T0(o), .5), K, { align: "right", font: BM(500, 18) });
  labelB(c, "memory-bound", X + W * .18, Y + Hh * .62, P(t, T0(o) + 1.5, .5), K, { color: K.accent, font: BF(600, 20) });
  labelB(c, "compute-bound", X + W * .7, Y + Hh * .06, P(t, T0(o) + 1.7, .5), K, { color: K.primary, font: BF(600, 20) });
  (o.points || []).forEach(([lab, i, tp], k) => { const p = P(t, tp ?? T0(o) + 2 + k * .5, .5, Ez.back); if (p <= 0) return;
    const x = lx(i), y = ly(perf(i) * .9); c.save(); c.fillStyle = K.fg; c.beginPath(); c.arc(x, y, 10 * clamp(p, 0, 1.2), 0, 7); c.fill(); c.restore();
    labelB(c, lab, x + 16, y - 14, clamp(p), K, { color: K.fg, font: BF(600, 20) }); });
};

// ---- batching & benchmarking ----------------------------------------------------------------------
// batching: slots x steps grid; requests [length,...] queue; policy "static" | "continuous" (not `mode`: that is the theme); t0..t0+dur plays all steps
B.batching = (c, t, o) => {
  const K = bp(o), S = o.slots || 4, N = o.steps || 16, cw = o.cell || 26, g = 4, reqs = o.requests || [5, 9, 3, 12, 4, 6, 8, 2];
  const step = Math.floor(clamp((t - T0(o)) / (o.dur || 6)) * N);
  // schedule: static waits for the whole batch to finish; continuous refills a slot the moment it frees
  const grid = Array.from({ length: S }, () => Array(N).fill(-1)); let q = 0;
  if (o.policy === "static") { let s0 = 0; while (q < reqs.length && s0 < N) { const batch = reqs.slice(q, q + S); batch.forEach((L, i) => { for (let k = 0; k < L && s0 + k < N; k++) grid[i][s0 + k] = q + i; }); s0 += Math.max(...batch); q += S; } }
  else { const free = Array(S).fill(0); while (q < reqs.length) { const i = free.indexOf(Math.min(...free)); if (free[i] >= N) break; for (let k = 0; k < reqs[q] && free[i] + k < N; k++) grid[i][free[i] + k] = q; free[i] += reqs[q]; q++; } }
  labelB(c, o.title || (o.policy === "static" ? "static batching" : "continuous batching"), o.x, o.y - 18, P(t, T0(o), .4), K, { color: K.fg, font: BF(700, 24) });
  let busy = 0;
  for (let r = 0; r < S; r++) for (let k = 0; k < N; k++) { const id = grid[r][k], on = k < step && id >= 0; if (on) busy++;
    c.save(); rr(c, o.x + k * (cw + g), o.y + r * (cw + g), cw, cw, 4);
    c.fillStyle = on ? hexA(id % 2 ? K.accent : K.primary, .85) : K.muted; c.fill(); c.restore(); }
  const used = step ? busy / (S * step) : 0;
  labelB(c, `slots busy ${fmt(used * 100)}%`, o.x, o.y + S * (cw + g) + 30, P(t, T0(o), .4), K, { font: BM(600, 20), color: used > .85 ? K.primary : K.sub });
};
// bars: benchmark bars [[label, value]] with a unit; best = highlighted index
B.bars = (c, t, o) => {
  const K = bp(o), W = o.w || 700, rowH = o.rowH || 54, mx = Math.max(...o.data.map(d => d[1]));
  if (o.title) labelB(c, o.title, o.x, o.y - 18, P(t, T0(o), .4), K, { color: K.fg, font: BF(700, 24) });
  o.data.forEach(([lab, v], i) => { const p = P(t, T0(o) + .2 + i * .25, .8, Ez.inOut), y = o.y + i * rowH;
    labelB(c, lab, o.x, y + 26, clamp(p * 3), K, { color: K.fg, font: BF(600, 20) });
    const bx = o.x + (o.labelW || 180), bw = (W - (o.labelW || 180) - 110) * v / mx * p;
    c.save(); rr(c, bx, y + 6, Math.max(2, bw), rowH - 18, 6); c.fillStyle = i === o.best ? K.primary : hexA(K.accent, .75); c.fill(); c.restore();
    labelB(c, `${fmt(v * p, o.digits || 0)} ${o.unit || ""}`, bx + bw + 12, y + 28, clamp(p * 3), K, { font: BM(600, 18), color: K.fg }); });
};
// tradeoff: latency (y) vs throughput (x) curve as batch size grows; marks [[label, batch]]
B.tradeoff = (c, t, o) => {
  const K = bp(o), W = o.w || 700, Hh = o.h || 380, X = o.x, Y = o.y;
  const curve = b => [X + W * (1 - Math.exp(-b / 24)), Y + Hh - Hh * (.12 + .8 * Math.pow(b / 128, 1.6))];
  c.save(); c.strokeStyle = K.sub; c.lineWidth = 2; polyline(c, [[X, Y], [X, Y + Hh], [X + W, Y + Hh]], P(t, T0(o), .7)); c.restore();
  labelB(c, "throughput (tokens/s) →", X + W, Y + Hh + 32, P(t, T0(o), .5), K, { align: "right", font: BM(500, 18) });
  labelB(c, "latency per token ↑", X + 10, Y - 10, P(t, T0(o), .5), K, { font: BM(500, 18) });
  const pts = Array.from({ length: 50 }, (_, k) => curve(1 + 127 * k / 49));
  c.save(); c.strokeStyle = K.primary; c.lineWidth = 5; polyline(c, pts, P(t, T0(o) + .4, 1.5, Ez.inOut)); c.restore();
  (o.marks || []).forEach(([lab, b, tp], k) => { const p = P(t, tp ?? T0(o) + 2 + k * .4, .4); if (p <= 0) return; const [x, y] = curve(b);
    c.save(); c.fillStyle = K.fg; c.globalAlpha *= p; c.beginPath(); c.arc(x, y, 9, 0, 7); c.fill(); c.restore(); labelB(c, lab, x + 14, y + 6, p, K, { color: K.fg, font: BF(600, 18) }); });
};

// ---- making it fast ------------------------------------------------------------------------------
// quantize: the same weights at each precision; bits:[16,8,4], tShrink starts the squeeze
B.quantize = (c, t, o) => {
  const K = bp(o), bits = o.bits || [16, 8, 4], W = o.w || 760, params = o.params || 8;
  bits.forEach((b, i) => { const p = P(t, T0(o) + i * .7, .9, Ez.inOut), y = o.y + i * 92, w = W * b / bits[0] * p;
    labelB(c, `${b}-bit`, o.x, y + 34, clamp(p * 3), K, { color: K.fg, font: BM(700, 24) });
    c.save(); rr(c, o.x + 110, y + 8, Math.max(2, w), 44, 8); c.fillStyle = i === 0 ? hexA(K.accent, .8) : K.primary; c.fill(); c.restore();
    labelB(c, `${fmt(params * b / 8)} GB`, o.x + 120 + w, y + 38, clamp(p * 3), K, { font: BM(600, 20), color: K.fg }); });
  if (o.note) labelB(c, o.note, o.x, o.y + bits.length * 92 + 24, P(t, T0(o) + bits.length * .7, .5), K);
};
// speculative: a draft model proposes k tokens, the big model checks them in one pass;
// accepted = how many are kept; then one bonus token from the verifier
B.speculative = (c, t, o) => {
  const K = bp(o), d = o.draft || ["is", "the", "capital", "of", "Spain"], acc = o.accept ?? 3;
  labelB(c, "draft model proposes", o.x, o.y - 16, P(t, T0(o), .4), K, { color: K.fg, font: BF(600, 20) });
  let x = o.x; const xs = [];
  d.forEach((w, i) => { xs.push(x); x += chipB(c, x, o.y + 30, w, K.sub, P(t, T0(o) + .2 + i * .18, .3), K) + 10; });
  const v = P(t, T0(o) + .4 + d.length * .18, .6);
  labelB(c, "big model verifies all of them in ONE pass", o.x, o.y + 110, v, K, { color: K.fg, font: BF(600, 20) });
  let x2 = o.x;      // the checked chips are wider than the drafts, so they get their own row spacing
  d.forEach((w, i) => { const p = P(t, T0(o) + 1.4 + d.length * .18 + i * .15, .3); const ok = i < acc;
    x2 += chipB(c, x2, o.y + 170, (ok ? "✓ " : "✗ ") + w, ok ? K.primary : K.error, p, K) + 10; });
  const b = P(t, T0(o) + 2.4 + d.length * .3, .4);
  labelB(c, `${acc} accepted + 1 from the verifier = ${acc + 1} tokens for one big-model pass`, o.x, o.y + 250, b, K, { color: K.primary, font: BF(700, 22) });
};
// prefixCache: requests sharing a system prompt; the shared part is computed once (hit) then reused
B.prefixCache = (c, t, o) => {
  const K = bp(o), reqs = o.requests || ["How do I reset my password?", "What are your opening hours?", "Can I change my order?"];
  const pw = o.prefixW || 360, rowH = 78;
  reqs.forEach((q, i) => { const y = o.y + i * rowH, p = P(t, T0(o) + i * .6, .5), hit = i > 0;
    c.save(); c.globalAlpha *= p; rr(c, o.x, y, pw, 54, 10); c.fillStyle = hit ? hexA(K.accent, .25) : hexA(K.accent, .8); c.fill(); c.strokeStyle = K.accent; c.lineWidth = 2; c.stroke(); c.restore();
    labelB(c, hit ? "system prompt · cached ✓" : "system prompt · computed", o.x + 14, y + 34, p, K, { color: hit ? K.accent : K.onPrimary, font: BF(600, 18) });
    chipB(c, o.x + pw + 12, y + 27, q, K.primary, P(t, T0(o) + i * .6 + .3, .4), K, { font: BF(500, 18), size: 18 }); });
  labelB(c, o.note || "prefill only the new part → much lower TTFT", o.x, o.y + reqs.length * rowH + 24, P(t, T0(o) + reqs.length * .6, .5), K, { color: K.primary, font: BF(700, 22) });
};
// parallel: how a model is split over GPUs. kind: "tensor" (each layer split), "pipeline" (layers split), "data" (whole copies)
B.parallel = (c, t, o) => {
  const K = bp(o), n = o.gpus || 4, gw = o.gpuW || 180, gh = 220, gap = 26, L = 6;
  labelB(c, o.title || ({ tensor: "tensor parallel: every layer split across GPUs", pipeline: "pipeline parallel: layers split across GPUs", data: "data parallel: a full copy per GPU" }[o.kind || "tensor"]),
    o.x, o.y - 18, P(t, T0(o), .4), K, { color: K.fg, font: BF(700, 22) });
  for (let g = 0; g < n; g++) { const gx = o.x + g * (gw + gap), p = P(t, T0(o) + g * .2, .5);
    c.save(); c.globalAlpha *= p; rr(c, gx, o.y, gw, gh, 14); c.fillStyle = K.card; c.fill(); c.strokeStyle = K.border; c.lineWidth = 2; c.stroke();
    txt(c, `GPU ${g}`, gx + 12, o.y + 28, { font: BM(600, 16), color: K.sub });
    for (let l = 0; l < L; l++) { const ly = o.y + 44 + l * 28;
      if (o.kind === "pipeline") { if (Math.floor(l * n / L) !== g) continue; rr(c, gx + 14, ly, gw - 28, 22, 4); c.fillStyle = K.primary; c.fill(); }
      else if (o.kind === "data") { rr(c, gx + 14, ly, gw - 28, 22, 4); c.fillStyle = hexA(K.accent, .8); c.fill(); }
      else { rr(c, gx + 14, ly, gw - 28, 22, 4); c.fillStyle = K.muted; c.fill(); rr(c, gx + 14 + (gw - 28) * 0, ly, (gw - 28), 22, 4);
        c.fillStyle = hexA(K.primary, .85); c.fillRect(gx + 14, ly, (gw - 28), 22); txt(c, `1/${n}`, gx + gw / 2, ly + 16, { font: BM(600, 14), color: K.onPrimary, align: "center" }); } }
    c.restore(); }
  if (o.kind !== "data") { const p = P(t, T0(o) + n * .2 + .3, .6); c.save(); c.globalAlpha *= p; c.strokeStyle = K.accent; c.lineWidth = 3; c.setLineDash([8, 8]);
    for (let g = 0; g < n - 1; g++) { const x0 = o.x + g * (gw + gap) + gw, x1 = x0 + gap; c.beginPath(); c.moveTo(x0, o.y + gh / 2); c.lineTo(x1, o.y + gh / 2); c.stroke(); } c.restore();
    labelB(c, o.kind === "pipeline" ? "activations hand off between GPUs" : "GPUs exchange partial results every layer (fast links)", o.x, o.y + gh + 34, p, K); }
};

// ---- other models & production ---------------------------------------------------------------------
// modality: what one request looks like for kind "image" (denoising steps), "audio" (waveform <-> tokens), "embedding" (text -> one vector)
B.modality = (c, t, o) => {
  const K = bp(o), k = o.kind || "image", p = P(t, T0(o), .5);
  labelB(c, o.title || { image: "image model: many denoising steps, not tokens", audio: "audio model: sound ↔ audio tokens", embedding: "embedding model: text → one vector, one pass" }[k], o.x, o.y - 18, p, K, { color: K.fg, font: BF(700, 22) });
  if (k === "image") { const n = o.steps || 6;
    for (let i = 0; i < n; i++) { const a = P(t, T0(o) + .3 + i * .35, .4), x = o.x + i * 120, sharp = i / (n - 1);
      c.save(); c.globalAlpha *= a; rr(c, x, o.y, 100, 100, 10); c.fillStyle = K.card; c.fill(); c.clip();
      for (let j = 0; j < 140; j++) { const px = x + rnd(j * 7 + i) * 100, py = o.y + rnd(j * 13 + i * 3) * 100, inC = Math.hypot(px - x - 50, py - o.y - 50) < 34;
        c.fillStyle = inC ? hexA(K.primary, .2 + .8 * sharp) : hexA(K.sub, .6 * (1 - sharp)); c.fillRect(px, py, 5, 5); }
      c.restore(); labelB(c, `step ${i + 1}`, x + 50, o.y + 126, a, K, { align: "center", font: BM(500, 16) }); } }
  else if (k === "audio") { c.save(); c.strokeStyle = K.accent; c.lineWidth = 3; c.globalAlpha *= p; c.beginPath();
    for (let i = 0; i <= 300; i++) { const x = o.x + i * 2, y = o.y + 50 + 40 * Math.sin(i * .21) * Math.sin(i * .037 + 1) ; i ? c.lineTo(x, y) : c.moveTo(x, y); } c.stroke(); c.restore();
    for (let i = 0; i < 12; i++) chipB(c, o.x + i * 52, o.y + 150, String(400 + (i * 37) % 600), K.primary, P(t, T0(o) + .6 + i * .12, .3), K, { size: 14 }); }
  else { chipB(c, o.x, o.y + 40, o.text || "how do I reset my password?", K.accent, p, K, { font: BF(500, 20), size: 20 });
    const vp = P(t, T0(o) + .8, .8); for (let i = 0; i < 16; i++) { const v = Math.sin(i * 1.7) * .5 + .5;
      c.save(); c.globalAlpha *= vp; c.fillStyle = hexA(K.primary, .3 + .7 * v); rr(c, o.x + i * 30, o.y + 110, 24, 24, 4); c.fill(); c.restore(); }
    labelB(c, "[0.12, -0.80, 0.33, …]  768 numbers", o.x, o.y + 170, vp, K, { font: BM(500, 18) }); }
};
// autoscale: traffic load(t)->0..1 drawn as a curve; replicas follow with a lag; window seconds visible
B.autoscale = (c, t, o) => {
  const K = bp(o), W = o.w || 800, Hh = o.h || 300, X = o.x, Y = o.y, win = o.window || 12, maxR = o.max || 8;
  const load = o.load || (s => .25 + .55 * clamp((s - T0(o) - 2) / 3) - .45 * clamp((s - T0(o) - 9) / 3));
  const reps = s => Math.max(1, Math.min(maxR, Math.ceil(load(s - (o.lag || 1.5)) * maxR / .9)));
  c.save(); c.strokeStyle = K.border; c.lineWidth = 2; c.strokeRect(X, Y, W, Hh); c.restore();
  c.save(); c.beginPath(); for (let i = 0; i <= 120; i++) { const s = t - win + win * i / 120, x = X + W * i / 120, y = Y + Hh - Hh * load(s) * .95; i ? c.lineTo(x, y) : c.moveTo(x, y); }
  c.strokeStyle = K.accent; c.lineWidth = 4; c.stroke(); c.restore();
  c.save(); c.beginPath(); for (let i = 0; i <= 120; i++) { const s = t - win + win * i / 120, x = X + W * i / 120, y = Y + Hh - Hh * reps(s) / maxR * .95; i ? c.lineTo(x, y) : c.moveTo(x, y); }
  c.strokeStyle = K.primary; c.lineWidth = 3; c.setLineDash([10, 6]); c.stroke(); c.restore();
  labelB(c, "traffic", X + 12, Y + 28, 1, K, { color: K.accent, font: BF(600, 20) });
  labelB(c, `replicas: ${reps(t)}`, X + W - 12, Y + 28, 1, K, { color: K.primary, font: BM(700, 22), align: "right" });
  for (let r = 0; r < maxR; r++) { const on = r < reps(t); c.save(); rr(c, X + r * 44, Y + Hh + 24, 34, 34, 6); c.fillStyle = on ? K.primary : K.muted; c.fill(); c.restore(); }
};
// rollout: canary stages [1,10,50,100] percent of traffic on the new version; stages advance every `every` s; fail: stage index that rolls back
B.rollout = (c, t, o) => {
  const K = bp(o), st = o.stages || [1, 10, 50, 100], W = o.w || 800, ev = o.every || 1.4;
  const k = Math.min(st.length - 1, Math.floor(Math.max(0, t - T0(o)) / ev)), failed = o.fail != null && k >= o.fail;
  const pct = failed ? 0 : st[k] * P(t, T0(o) + k * ev, .5, Ez.inOut) + (k ? st[k - 1] * (1 - P(t, T0(o) + k * ev, .5, Ez.inOut)) : 0);
  labelB(c, o.title || "canary rollout: new version takes traffic in steps", o.x, o.y - 18, P(t, T0(o), .4), K, { color: K.fg, font: BF(700, 22) });
  rr(c, o.x, o.y, W, 60, 12); c.fillStyle = hexA(K.accent, .35); c.fill();
  c.save(); rr(c, o.x, o.y, Math.max(0, W * pct / 100), 60, 12); c.fillStyle = failed ? K.error : K.primary; c.fill(); c.restore();
  labelB(c, `new ${fmt(pct)}%`, o.x + 14, o.y + 38, 1, K, { color: K.onPrimary, font: BM(700, 20) });
  labelB(c, "old", o.x + W - 14, o.y + 38, 1, K, { color: K.fg, font: BM(700, 20), align: "right" });
  st.forEach((s, i) => { const on = i <= k; chipB(c, o.x + i * 150, o.y + 110, `${s}%`, on ? (failed && i === k ? K.error : K.primary) : K.border, 1, K); });
  if (failed) labelB(c, "error rate up → automatic rollback", o.x, o.y + 180, P(t, T0(o) + o.fail * ev, .4), K, { color: K.error, font: BF(700, 22) });
};

// ---- serving numbers -------------------------------------------------------------------------
// servingMetric: an inference number that counts up (TTFT, TPOT, tokens/s, GPU count…). {label, from, to, digits, unit}
B.servingMetric = (c, t, o) => {
  const K = bp(o), p = P(t, T0(o), o.dur || 1.2, Ez.out), w = o.w || 260;
  c.save(); c.globalAlpha *= clamp(p * 3); rr(c, o.x, o.y, w, 110, 16); c.fillStyle = K.card; c.fill(); c.strokeStyle = K.border; c.lineWidth = 1.5; c.stroke(); c.restore();
  labelB(c, o.label, o.x + 18, o.y + 34, clamp(p * 3), K, { font: BF(600, 18), ls: 1 });
  labelB(c, fmt(lerp(o.from || 0, o.to, p), o.digits || 0) + (o.unit ? " " + o.unit : ""), o.x + 18, o.y + 86, clamp(p * 3), K, { font: BM(700, 36), color: o.color ? K[o.color] || o.color : K.primary });
};
// requestTimeline: one request's phases (queue, prefill, decode) on a time axis. {phases:[[label, start, end, "accent"|"primary"]], scale: px per unit}
B.requestTimeline = (c, t, o) => {
  const K = bp(o), sc = o.scale || 4;
  c.save(); c.strokeStyle = K.sub; c.lineWidth = 2; polyline(c, [[o.x, o.y + 70], [o.x + (o.w || 900), o.y + 70]], P(t, T0(o), .6)); c.restore();
  o.phases.forEach(([lab, a, b, col], i) => { const p = P(t, T0(o) + .3 + i * .3, .6, Ez.inOut); if (p <= 0) return; const cc = K[col] || col || K.accent;
    c.save(); rr(c, o.x + a * sc, o.y + 10, (b - a) * sc * p, 46, 8); c.fillStyle = cc; c.fill(); c.restore();
    if ((b - a) * sc > 70) txt(c, lab, o.x + a * sc + 10, o.y + 40, { font: BF(600, 16), color: K.onPrimary, alpha: clamp(p * 2) }); });
};
