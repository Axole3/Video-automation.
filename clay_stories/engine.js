// Clay-look 2D renderer. Every part is painted flat once, lit once as a soft bumpy solid, then reused as a sprite.
const W = 1080, H = 1920, PAD = 44;
const mk = (w, h) => { const c = document.createElement('canvas'); c.width = Math.ceil(w); c.height = Math.ceil(h); return c; };
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const lerp = (a, b, t) => a + (b - a) * t;
const ease = t => { t = clamp(t); return t * t * (3 - 2 * t); };
const ramp = (t, a, b) => ease((t - a) / (b - a));
const TAU = Math.PI * 2;
function rng(s) { return () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

const N = 512, NZ = (() => {
  const h = new Float32Array(N * N), r = rng(7);
  for (const [cell, amp] of [[64, 5], [26, 2.6], [11, 1.1], [5, .45]]) {
    const g = Math.ceil(N / cell), v = Array.from({ length: g * g }, r);
    for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
      const fx = x / N * g, fy = y / N * g, x0 = fx | 0, y0 = fy | 0, u = ease(fx - x0), w = ease(fy - y0), x1 = (x0 + 1) % g, y1 = (y0 + 1) % g;
      h[y * N + x] += amp * lerp(lerp(v[y0 * g + x0], v[y0 * g + x1], u), lerp(v[y1 * g + x0], v[y1 * g + x1], u), w);
    }
  }
  const gx = new Float32Array(N * N), gy = new Float32Array(N * N);
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    gx[y * N + x] = (h[y * N + (x + 1) % N] - h[y * N + (x + N - 1) % N]) / 2;
    gy[y * N + x] = (h[((y + 1) % N) * N + x] - h[((y + N - 1) % N) * N + x]) / 2;
  }
  return { gx, gy };
})();

const cache = new Map();
/** paint(ctx) draws flat colour in a w*h box. r = edge roundness, d = puffiness, tex = surface lumps, sh = drop shadow. */
function clay(key, w, h, paint, { r = 14, d = 1, tex = 1, sh = .42, blur = 16 } = {}) {
  if (cache.has(key)) return cache.get(key);
  const cw = Math.ceil(w + PAD * 2), ch = Math.ceil(h + PAD * 2), src = mk(cw, ch), sx = src.getContext('2d', { willReadFrequently: true });
  sx.translate(PAD, PAD); paint(sx); sx.setTransform(1, 0, 0, 1, 0, 0);
  const bl = mk(cw, ch), bx = bl.getContext('2d', { willReadFrequently: true });
  bx.filter = `blur(${r}px)`; bx.drawImage(src, 0, 0);
  const im = sx.getImageData(0, 0, cw, ch), p = im.data, b = bx.getImageData(0, 0, cw, ch).data, z = new Float32Array(cw * ch);
  for (let i = 0; i < z.length; i++) { const a = clamp((b[i * 4 + 3] / 255 - .42) / .58); z[i] = Math.sqrt(a * (2 - a)) * r * 1.5 * d; }
  const off = (key.length * 37) % N;
  for (let y = 1; y < ch - 1; y++) for (let x = 1; x < cw - 1; x++) {
    const i = y * cw + x, k = i * 4; if (!p[k + 3]) continue;
    const n = ((y + off) % N) * N + (x + off) % N;
    const gx = (z[i + 1] - z[i - 1]) / 2 + NZ.gx[n] * tex, gy = (z[i + cw] - z[i - cw]) / 2 + NZ.gy[n] * tex;
    const l = 1 / Math.hypot(gx, gy, 1), dif = Math.max(0, (gx * .46 + gy * .62 + .64) * l);
    const s = .36 + .92 * dif, sp = Math.pow(Math.max(0, (gx * .3 + gy * .42 + .86) * l), 26) * 13;
    p[k] = p[k] * s + sp; p[k + 1] = p[k + 1] * s + sp; p[k + 2] = p[k + 2] * (s * .97 + .03) + sp;
  }
  sx.putImageData(im, 0, 0);
  const out = mk(cw, ch), o = out.getContext('2d');
  if (sh) { o.shadowColor = `rgba(0,0,10,${sh})`; o.shadowBlur = blur; o.shadowOffsetX = 5; o.shadowOffsetY = 9; }
  o.drawImage(src, 0, 0);
  cache.set(key, out); return out;
}
const put = (c, s, x, y) => c.drawImage(s, x - PAD, y - PAD);
const rr = (c, x, y, w, h, r) => { c.beginPath(); c.roundRect(x, y, w, h, r); c.fill(); };
const el = (c, x, y, a, b, rot = 0) => { c.beginPath(); c.ellipse(x, y, a, b, rot, 0, TAU); c.fill(); };
/** clay rounded box */
function box(c, x, y, w, h, col, o = {}) { put(c, clay(`b${w | 0},${h | 0},${col},${o.rad ?? 18},${JSON.stringify(o)}`, w, h, g => { g.fillStyle = col; rr(g, 0, 0, w, h, o.rad ?? 18); }, o), x, y); }
function ball(c, x, y, a, b, col, o = {}) { put(c, clay(`e${a | 0},${b | 0},${col}${JSON.stringify(o)}`, a * 2, b * 2, g => { g.fillStyle = col; el(g, a, b, a, b); }, { r: Math.min(a, b) * .55, ...o }), x - a, y - b); }
/** static layer, drawn once, oversized by M on each side so the camera can move */
const M = 60;
function layer(key, paint) { const k = 'L' + key; if (!cache.has(k)) { const c = mk(W + 2 * M, H + 2 * M), g = c.getContext('2d'); g.translate(M, M); paint(g); cache.set(k, c); } return cache.get(k); }
const putL = (c, l, dx = 0) => c.drawImage(l, -M + dx, -M);
function camera(c, z, cx, cy) { const mx = W / 2 / z - M + 8, my = H / 2 / z - M + 8; cx = clamp(cx, mx, W - mx); cy = clamp(cy, my, H - my); // never show past the layer edge
  c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-cx, -cy); }
/** light: dark multiply with a warm or cool pool of light */
function grade(c, key, x, y, r, inner, outer) {
  const l = layer('g' + key, g => { const q = g.createRadialGradient(x, y, r * .1, x, y, r); q.addColorStop(0, inner); q.addColorStop(1, outer); g.fillStyle = q; g.fillRect(-M, -M, W + 2 * M, H + 2 * M); });
  c.save(); c.setTransform(1, 0, 0, 1, 0, 0); c.globalCompositeOperation = 'multiply'; putL(c, l); c.restore();
}

// ---------- characters ----------
const HAIR = {
  mop(g, k) { g.beginPath(); g.moveTo(28, 210); g.bezierCurveTo(10, 60, 110, 8, 200, 14); g.bezierCurveTo(310, 6, 390, 80, 372, 212); g.bezierCurveTo(352, 190, 350, 160, 330, 142); g.lineTo(296, 168); g.lineTo(268, 134); g.lineTo(224, 170); g.lineTo(190, 132); g.lineTo(146, 168); g.lineTo(112, 134); g.lineTo(70, 160); g.bezierCurveTo(50, 176, 50, 192, 28, 210); g.fill(); },
  curly(g) { const r = rng(5); for (let i = 0; i < 40; i++) { const a = Math.PI * (1.02 + i % 20 / 19 * .96), q = i < 20 ? 1 : .78; el(g, 200 + Math.cos(a) * 158 * q, 190 + Math.sin(a) * 142 * q, 34 + r() * 14, 32 + r() * 12); } el(g, 200, 90, 130, 50); },
  neat(g) { g.beginPath(); g.moveTo(34, 196); g.bezierCurveTo(16, 70, 90, 34, 170, 26); g.bezierCurveTo(290, -8, 384, 60, 368, 196); g.bezierCurveTo(352, 170, 350, 140, 318, 118); g.bezierCurveTo(240, 128, 150, 128, 88, 108); g.bezierCurveTo(56, 130, 52, 166, 34, 196); g.fill(); },
  long(g) { g.beginPath(); g.moveTo(26, 260); g.bezierCurveTo(-6, 60, 100, 6, 200, 10); g.bezierCurveTo(300, 6, 406, 60, 374, 260); g.bezierCurveTo(356, 220, 350, 150, 262, 92); g.bezierCurveTo(200, 150, 90, 150, 60, 190); g.bezierCurveTo(48, 214, 44, 236, 26, 260); g.fill(); },
  bun(g) { el(g, 200, -4, 56, 50); HAIR.neat(g); },
};
function headSprite(k) {
  return clay('head' + k.id, 400, 400, g => {
    g.fillStyle = k.earC || k.skin; el(g, 34, 236, 36, 46); el(g, 366, 236, 36, 46);
    g.fillStyle = k.skin; g.beginPath(); const w = k.jaw ?? 128;
    g.moveTo(44, 190); g.bezierCurveTo(44, 60, 356, 60, 356, 190); g.bezierCurveTo(360, 300, 200 + w, 384, 200, 384); g.bezierCurveTo(200 - w, 384, 40, 300, 44, 190); g.fill();
    if (k.freckles) { g.fillStyle = 'rgba(150,62,50,.55)'; const r = rng(3); for (let i = 0; i < 9; i++) { const s = i % 2 ? 1 : -1; el(g, 200 + s * (62 + r() * 72), 236 + r() * 84, 6, 6); } }
  }, { r: 34, d: .95, sh: .5, blur: 20 });
}
const tint = (c, f) => { const n = parseInt(c.slice(1), 16); return `rgb(${[n >> 16, n >> 8 & 255, n & 255].map(v => clamp(v * f, 0, 255) | 0)})`; };
function face(c, k, p, T) {
  // blink every ~3.4 s, offset per character
  const bt = (T + k.id.length * 1.37 + (k.blink || 0)) % 3.4, bl = bt < .16 && T > 1.5 ? Math.sin(bt / .16 * Math.PI) : 0;
  const lid = Math.min(.84, Math.max(p.lid ?? .12, bl)), [lx, ly] = p.look || [0, 0], brow = p.brow ?? 0, m = p.mouth ?? 0, op = p.open ?? 0;
  for (const s of [-1, 1]) {
    c.save(); c.translate(s * 62, 14);
    c.fillStyle = tint(k.skin, .62); el(c, 0, 3, 35, 37);
    c.fillStyle = '#f5efe6'; el(c, 0, 0, 32, 34);
    c.save(); c.beginPath(); c.ellipse(0, 0, 32, 34, 0, 0, TAU); c.clip();
    c.fillStyle = k.eye || '#33251f'; el(c, lx * 14, ly * 14, 17, 18); c.fillStyle = '#0d0a0a'; el(c, lx * 14, ly * 14, 10, 11);
    c.fillStyle = '#fff'; el(c, lx * 14 - 6, ly * 14 - 7, 5, 5);
    const g = c.createLinearGradient(0, -34, 0, 0); g.addColorStop(0, 'rgba(30,10,20,.42)'); g.addColorStop(1, 'rgba(30,10,20,0)'); c.fillStyle = g; c.fillRect(-36, -36, 72, 40);
    c.fillStyle = tint(k.skin, .9); c.beginPath(); c.rect(-40, -40, 80, lid > .78 ? 90 : 6 + 70 * lid); c.fill();
    if (lid > .2) { c.strokeStyle = tint(k.skin, .5); c.lineWidth = 5; c.beginPath(); c.moveTo(-36, -34 + 70 * lid); c.quadraticCurveTo(0, -28 + 70 * lid, 36, -34 + 70 * lid); c.stroke(); }
    c.restore();
    if (k.lashes) { c.strokeStyle = '#1c1212'; c.lineWidth = 5; c.lineCap = 'round'; c.beginPath(); for (let i = 0; i < 3; i++) { c.moveTo(s * (20 + i * 6), -24 + i * 9); c.lineTo(s * (32 + i * 7), -36 + i * 10); } c.stroke(); }
    c.save(); c.translate(0, -58 + (p.browY || 0)); c.rotate(-s * (brow * .32 - .02)); put(c, clay('brow' + k.hairC + (k.lashes ? 1 : 0), 74, k.lashes ? 13 : 21, g => { g.fillStyle = tint(k.hairC, .85); rr(g, 0, 0, 74, k.lashes ? 13 : 21, 10); }, { r: 5, sh: .25, blur: 6 }), -37, -10); c.restore();
    if (p.blush) { c.fillStyle = `rgba(225,80,80,${.3 * p.blush})`; el(c, s * 24, 66, 32, 20); }
    c.restore();
  }
  const ns = k.nose ?? 1; ball(c, 0, 66, 25 * ns, 22 * ns, tint2(k.skin, k.noseC || 1.06), { d: 1, sh: .35 });
  if (k.stache) put(c, clay('st' + k.hairC, 130, 44, g => { g.fillStyle = k.hairC; g.beginPath(); g.moveTo(65, 6); g.bezierCurveTo(30, -8, 0, 14, 2, 40); g.quadraticCurveTo(36, 30, 65, 30); g.quadraticCurveTo(94, 30, 128, 40); g.bezierCurveTo(130, 14, 100, -8, 65, 6); g.fill(); }, { r: 8, sh: .3, blur: 6 }), -65, 84);
  c.lineCap = 'round'; c.lineJoin = 'round';
  const my = k.stache ? 136 : 126, mw = 44 * (1 - op * .3);
  if (op > .06) {
    c.fillStyle = '#4b1720'; c.beginPath(); c.moveTo(-mw, my - 8 * m); c.quadraticCurveTo(0, my - 14 + 10 * m * .5, mw, my - 8 * m); c.quadraticCurveTo(mw * .8, my + 22 + 40 * op, 0, my + 16 + 46 * op); c.quadraticCurveTo(-mw * .8, my + 22 + 40 * op, -mw, my - 8 * m); c.fill();
    c.save(); c.clip(); c.fillStyle = '#f3ece0'; c.fillRect(-60, my - 26, 120, 24); c.fillStyle = '#c4565c'; el(c, 0, my + 30 + 40 * op, 34, 22); c.restore();
  } else { c.strokeStyle = '#5e2527'; c.lineWidth = 9; c.beginPath(); c.moveTo(-mw, my - 14 * m); c.quadraticCurveTo(0, my + 22 * m, mw, my - 14 * m); c.stroke(); }
  if (p.tear) { const q = p.tear; c.fillStyle = 'rgba(150,205,250,.92)'; for (const s of p.tears2 ? [-1, 1] : [1]) { const y = 54 + 100 * q; c.beginPath(); c.moveTo(s * 70, y - 26); c.quadraticCurveTo(s * 70 + 17, y + 4, s * 70, y + 10); c.quadraticCurveTo(s * 70 - 17, y + 4, s * 70, y - 26); c.fill(); c.fillStyle = 'rgba(255,255,255,.8)'; el(c, s * 70 - 4, y, 3, 5); c.fillStyle = 'rgba(150,205,250,.92)'; } }
}
const _t2 = {}; function tint2(c, f) { return _t2[c + f] ??= (() => { const n = parseInt(c.slice(1), 16); return '#' + [n >> 16, n >> 8 & 255, n & 255].map((v, i) => clamp(v * f - (i ? 8 : -8), 0, 255) | 0).map(v => v.toString(16).padStart(2, '0')).join(''); })(); }

function torso(k) {
  return clay('torso' + k.id, 280, 330, g => {
    g.fillStyle = k.top; g.beginPath(); g.moveTo(92, 0); g.bezierCurveTo(20, 4, 10, 60, 14, 140); g.lineTo(8, 290); g.quadraticCurveTo(10, 326, 50, 328); g.lineTo(230, 328); g.quadraticCurveTo(270, 326, 272, 290); g.lineTo(266, 140); g.bezierCurveTo(270, 60, 260, 4, 188, 0); g.closePath(); g.fill();
    const dk = tint(k.top, .72);
    if (k.style === 'hoodie') { g.fillStyle = dk; g.beginPath(); g.ellipse(140, 14, 84, 40, 0, 0, Math.PI); g.fill(); g.strokeStyle = '#e9e2d4'; g.lineWidth = 8; g.lineCap = 'round'; g.beginPath(); g.moveTo(112, 44); g.lineTo(108, 122); g.moveTo(168, 44); g.lineTo(172, 112); g.stroke(); g.fillStyle = dk; rr(g, 66, 206, 148, 84, 26); g.fillStyle = tint(k.top, .9); rr(g, 72, 206, 136, 76, 22); }
    if (k.style === 'coat') { g.fillStyle = '#efe4d2'; g.beginPath(); g.moveTo(98, 0); g.lineTo(182, 0); g.lineTo(140, 92); g.fill(); g.strokeStyle = dk; g.lineWidth = 7; g.beginPath(); g.moveTo(98, 2); g.lineTo(140, 96); g.lineTo(140, 326); g.moveTo(182, 2); g.lineTo(140, 96); g.stroke(); g.fillStyle = dk; for (const y of [140, 206, 272]) el(g, 162, y, 9, 9); }
    if (k.style === 'jacket') { g.fillStyle = '#e8e2d6'; g.beginPath(); g.moveTo(106, 0); g.lineTo(174, 0); g.lineTo(184, 328); g.lineTo(96, 328); g.fill(); g.strokeStyle = dk; g.lineWidth = 8; g.beginPath(); g.moveTo(104, 0); g.lineTo(94, 328); g.moveTo(176, 0); g.lineTo(186, 328); g.stroke(); }
    if (k.style === 'vest') { g.fillStyle = '#e07b2c'; g.beginPath(); g.moveTo(60, 4); g.lineTo(116, 0); g.lineTo(134, 328); g.lineTo(18, 328); g.lineTo(22, 120); g.fill(); g.beginPath(); g.moveTo(220, 4); g.lineTo(164, 0); g.lineTo(146, 328); g.lineTo(262, 328); g.lineTo(258, 120); g.fill(); g.fillStyle = '#f1ecd0'; g.fillRect(20, 170, 112, 26); g.fillRect(148, 170, 112, 26); g.fillRect(20, 238, 112, 26); g.fillRect(148, 238, 112, 26); }
    if (k.num) { g.font = '700 130px Poppins'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = '#f4ead9'; g.fillText(k.num, 140, 180); }
    if (k.style === 'tee') { g.strokeStyle = dk; g.lineWidth = 9; g.beginPath(); g.ellipse(140, 4, 52, 28, 0, 0, Math.PI); g.stroke(); g.fillStyle = dk; g.fillRect(8, 306, 266, 8); }
  }, { r: 26, d: .9, sh: .45 });
}
const seg = (col, w, l) => clay(`s${col}${w},${l}`, w, l + w, g => { g.fillStyle = col; rr(g, 0, 0, w, l + w, w / 2); }, { r: w * .3, sh: .4, blur: 12 });
function limb(c, col, w, x0, y0, x1, y1) { const l = Math.hypot(x1 - x0, y1 - y0), q = Math.max(20, Math.round(l / 10) * 10); c.save(); c.translate(x0, y0); c.rotate(Math.atan2(y1 - y0, x1 - x0) - Math.PI / 2); put(c, seg(col, w, q), -w / 2, -w / 2); c.restore(); }
function arm(c, k, s, tx, ty, bend = 1) {
  const x0 = s * 104, y0 = 52, L = 122; let dx = tx - x0, dy = ty - y0, D = Math.hypot(dx, dy); if (D > 2 * L - 2) { dx *= (2 * L - 2) / D; dy *= (2 * L - 2) / D; D = 2 * L - 2; }
  const h = Math.sqrt(L * L - D * D / 4), ex = x0 + dx / 2 + s * bend * h * Math.abs(dy / D) + (Math.abs(dy) < 40 ? 0 : 0), ey = y0 + dy / 2 + h * Math.abs(dx / D);
  limb(c, k.top, 62, x0, y0, ex, ey); limb(c, k.top, 56, ex, ey, x0 + dx, y0 + dy);
  ball(c, x0 + dx, y0 + dy + 6, 34, 34, k.skin, { sh: .4 });
}
/** x,y is the base of the neck. L/R are hand targets relative to it (L = screen left). */
function person(c, k, p, T) {
  c.save(); c.translate(p.x, p.y + Math.sin(T * 1.9 + k.id.length) * 2.2); c.scale(p.s ?? 1, p.s ?? 1); if (p.rot) c.rotate(p.rot);
  const hx = p.hx || 0, hy = -148 + (p.hy || 0), hr = p.hrot || 0;
  if (k.hair === 'long') { c.save(); c.translate(hx, hy); c.rotate(hr); put(c, clay('hb' + k.id, 400, 520, g => { g.fillStyle = tint(k.hairC, .8); rr(g, 14, 40, 372, 470, 130); }, { r: 30 }), -200, -200); c.restore(); }
  if (p.legs !== 'none') {
    if (p.legs === 'sit') for (const s of [-1, 1]) { limb(c, tint2(k.pants, .8), 84, s * 62, 372, s * 66, 470); ball(c, s * 68, 536, 56, 32, k.shoe || '#d9d3c8'); ball(c, s * 64, 330, 66, 60, k.pants); }
    else for (const s of [-1, 1]) { const w = p.walk ? Math.sin(p.walk + (s > 0 ? Math.PI : 0)) : 0; limb(c, k.pants, 84, s * 58, 300, s * 60 + w * 34, 470 - Math.max(0, w) * 22); ball(c, s * 62 + w * 44, 536 - Math.max(0, w) * 26, 58, 32, k.shoe || '#d9d3c8'); }
  }
  const L = p.L || [-124, 268], R = p.R || [124, 268];
  if (p.backL) arm(c, k, -1, ...L, p.bendL); if (p.backR) arm(c, k, 1, ...R, p.bendR);
  ball(c, 0, 0, 46, 40, tint2(k.skin, .85), { sh: 0 });
  put(c, torso(k), -140, -8);
  if (p.lap) p.lap(c);
  c.save(); c.translate(hx, hy); c.rotate(hr);
  put(c, headSprite(k), -200, -200);
  if (p.back) { put(c, clay('bk' + k.id, 400, 400, g => { g.fillStyle = k.hairC; g.beginPath(); g.moveTo(30, 200); g.bezierCurveTo(20, 20, 380, 20, 370, 200); g.bezierCurveTo(376, 330, 310, 372, 200, 372); g.bezierCurveTo(90, 372, 24, 330, 30, 200); g.fill(); HAIR[k.hair](g); }, { r: 26 }), -200, -200); }
  else { face(c, k, p, T); put(c, clay('hr' + k.id, 400, 280, g => { g.fillStyle = k.hairC; HAIR[k.hair](g); }, { r: 13, d: 1.1, tex: 1.6, blur: 12 }), -200, -200); if (k.glasses) { c.strokeStyle = '#20191a'; c.lineWidth = 9; for (const s of [-1, 1]) { c.beginPath(); c.ellipse(s * 62, 16, 47, 45, 0, 0, TAU); c.stroke(); } c.beginPath(); c.moveTo(-16, 10); c.quadraticCurveTo(0, 0, 16, 10); c.stroke(); } }
  if (p.cans === 'on') cans(c); if (p.onHead) p.onHead(c); c.restore();
  if (p.cans === 'neck') { c.save(); c.translate(0, 34); c.scale(.8, .55); cans(c, true); c.restore(); }
  if (p.front) p.front(c);
  if (!p.backL) arm(c, k, -1, ...L, p.bendL); if (!p.backR) arm(c, k, 1, ...R, p.bendR);
  if (p.held) p.held(c);
  c.restore();
}
function cans(c, neck) {
  if (!neck) put(c, clay('band', 420, 230, g => { g.strokeStyle = '#e9e4da'; g.lineWidth = 26; g.beginPath(); g.ellipse(210, 222, 188, 200, 0, Math.PI, TAU); g.stroke(); }, { r: 9 }), -210, -204);
  for (const s of [-1, 1]) { ball(c, s * 180, 32, 42, 58, '#d8574f'); ball(c, s * 190, 32, 22, 34, '#f0ebe1', { sh: .2 }); }
}

// ---------- props, text ----------
function bubble(c, t, x, y, lines, tail, a = 1) {
  if (a <= 0) return; const f = 44, w = Math.max(...lines.map(l => l.length)) * 25 + 80, h = lines.length * 58 + 48; const s = .6 + .4 * ease(a);
  c.save(); c.globalAlpha = clamp(a * 1.6); c.translate(x, y); c.scale(s, s);
  put(c, clay('bub' + lines.join() + tail, w, h + 50, g => { g.fillStyle = '#efe9dd'; rr(g, 0, 0, w, h, 34); g.beginPath(); const q = w / 2 + tail * w * .3; g.moveTo(q - 26, h - 12); g.lineTo(q + tail * 34, h + 44); g.lineTo(q + 26, h - 12); g.fill(); }, { r: 9, tex: .7 }), -w / 2, -h / 2);
  c.font = `600 ${f}px Poppins`; c.fillStyle = '#2a2326'; c.textAlign = 'center'; c.textBaseline = 'middle'; lines.forEach((l, i) => c.fillText(l, 0, (i - (lines.length - 1) / 2) * 58 + 3)); c.restore();
}
function tag(c, txt, y = 235) { const w = txt.length * 34 + 90; c.save(); c.translate(W / 2, y); c.rotate(-.025); box(c, -w / 2, -52, w, 104, '#e9dfb4', { rad: 12, r: 6 }); c.fillStyle = '#33291f'; c.font = '700 56px Poppins'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(txt, 0, 4); c.restore(); }
function caption(c, line, t, first) {
  c.save(); c.setTransform(1, 0, 0, 1, 0, 0); c.font = '700 60px Poppins'; c.textBaseline = 'middle'; c.lineJoin = 'round';
  const ws = line.words.map(([w, s]) => ({ k: w.includes('*'), w: w.replaceAll('*', ''), s })), sp = 17, rows = [[]]; let x = 0;
  const wd = ws.map(w => c.measureText(w.w).width), rowsAt = m => { let n = 1, q = 0; for (const v of wd) { if (q + v > m && q) { n++; q = 0; } q += v + sp; } return n; }, best = rowsAt(840); let maxw = 420; while (rowsAt(maxw) > best) maxw += 10; // fewest rows, evenly filled
  for (const w of ws) { w.wd = c.measureText(w.w).width; if (x + w.wd > maxw && rows.at(-1).length) { rows.push([]); x = 0; } rows.at(-1).push(w); x += w.wd + sp; }
  rows.forEach((r, i) => {
    let px = 520 - (r.reduce((a, w) => a + w.wd + sp, 0) - sp) / 2; const y = 1400 + (i - (rows.length - 1) / 2) * 76;
    for (const w of r) { const a = first ? 1 : ramp(t, w.s - .1, w.s + .06); if (a > 0) { c.globalAlpha = a; c.strokeStyle = 'rgba(8,6,14,.85)'; c.lineWidth = 13; c.strokeText(w.w, px, y); c.fillStyle = w.k ? '#ffc94a' : '#fff'; c.fillText(w.w, px, y); } px += w.wd + sp; }
  }); c.restore();
}
function phoneFrame(c, x, y, w, h, screen) { box(c, x - 22, y - 22, w + 44, h + 44, '#23232b', { rad: 66, r: 10 }); c.save(); c.beginPath(); c.roundRect(x, y, w, h, 48); c.clip(); screen(c, x, y, w, h); c.restore(); }
const txt = (c, s, x, y, size, col = '#fff', w = 500, al = 'center') => { c.font = `${w} ${size}px Poppins`; c.fillStyle = col; c.textAlign = al; c.textBaseline = 'middle'; c.fillText(s, x, y); };
function heart(c, x, y, s, col = '#e2504f') { c.fillStyle = col; c.beginPath(); c.moveTo(x, y + s * .9); c.bezierCurveTo(x - s * 1.6, y - s * .1, x - s * .8, y - s * 1.1, x, y - s * .3); c.bezierCurveTo(x + s * .8, y - s * 1.1, x + s * 1.6, y - s * .1, x, y + s * .9); c.fill(); }

// ---------- playback ----------
let TM, STORY; const cv = mk(W, H), C = cv.getContext('2d');
function setup(timing, story) {
  TM = timing; STORY = story; const L = TM.lines;
  STORY.forEach((s, i) => { s.t0 = i === 0 ? 0 : L[s.at].start - .22 + (s.off || 0); });
  STORY.forEach((s, i) => { s.t1 = i + 1 < STORY.length ? STORY[i + 1].t0 : TM.total; });
}
function frame(t) {
  const s = STORY.findLast(s => t >= s.t0) || STORY[0], L = i => TM.lines[i].start - s.t0;
  C.setTransform(1, 0, 0, 1, 0, 0); C.globalAlpha = 1; C.globalCompositeOperation = 'source-over'; C.fillStyle = '#000'; C.fillRect(0, 0, W, H);
  C.save(); s.draw(C, t - s.t0, s.t1 - s.t0, L, t); C.restore();
  const v = layer('vig', g => { const q = g.createRadialGradient(540, 860, 620, 540, 900, 1330); q.addColorStop(0, 'rgba(4,3,12,0)'); q.addColorStop(1, 'rgba(4,3,12,.72)'); g.fillStyle = q; g.fillRect(-M, -M, W + 2 * M, H + 2 * M); const b = g.createLinearGradient(0, 1180, 0, 1920); b.addColorStop(0, 'rgba(5,4,12,0)'); b.addColorStop(.35, 'rgba(5,4,12,.5)'); b.addColorStop(1, 'rgba(5,4,12,.82)'); g.fillStyle = b; g.fillRect(-M, 1180, W + 2 * M, 900); });
  putL(C, v);
  const i = TM.lines.findLastIndex(l => t >= l.start - .1), li = Math.max(0, i), l = TM.lines[li], nx = TM.lines[li + 1];
  const hold = Math.min(nx ? nx.start - .12 : 1e9, l.end + 1.3); if (t < hold) caption(C, l, t, li === 0);
  return cv;
}
