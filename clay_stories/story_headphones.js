const HE = { id: 'he', skin: '#c98a66', hair: 'curly', hairC: '#3a2620', top: '#4f6f8f', style: 'hoodie', pants: '#3b4257', freckles: true, nose: 1.25 };
const SHE = { id: 'she1', skin: '#e0a683', hair: 'long', hairC: '#6b3527', top: '#b8483f', style: 'coat', pants: '#2f2b3c', lashes: true, nose: .7, jaw: 100, eye: '#4b6b3c', shoe: '#5a2d2a' };
const GUY = { id: 'guy01', skin: '#d79a72', hair: 'neat', hairC: '#7a4a25', top: '#5e7d58', style: 'jacket', pants: '#3a3a48', nose: .9, jaw: 150, blink: 1 };
function town(c, t, sp, mode) {
  const sky = { morning: ['#e9a27c', '#7d8fb8'], cold: ['#aebccb', '#74859c'], grey: ['#8a93a5', '#5a6378'], dusk: ['#d9826a', '#54507f'] }[mode], g = c.createLinearGradient(0, 300, 0, 800); g.addColorStop(0, sky[1]); g.addColorStop(1, sky[0]); c.fillStyle = g; c.fillRect(-60, 250, 1200, 620);
  const strip = clay('town' + mode, 1500, 420, g => { const r = rng(11); for (let x = 0; x < 1500; x += 150) { const h = 180 + r() * 220; g.fillStyle = ['#6b5f7d', '#7d6a72', '#59688a', '#84766b'][r() * 4 | 0]; rr(g, x, 420 - h, 138, h, 12); g.fillStyle = r() > .4 ? '#ffd98a' : '#46506c'; for (let y = 440 - h; y < 390; y += 58) for (const q of [24, 82]) { g.fillStyle = r() > .5 ? '#f7cf83' : '#454c68'; rr(g, x + q, y, 32, 34, 5); } } }, { r: 7 });
  const o = (t * sp) % 1500; put(c, strip, -o - 60, 430); put(c, strip, 1440 - o, 430);
  if (mode === 'cold') { c.fillStyle = 'rgba(255,255,255,.9)'; for (let i = 0; i < 60; i++) el(c, ((i * 197 - t * (sp + 90 + i % 7 * 20)) % 1200 + 1200) % 1200 - 60, ((i * 131 + t * (120 + i % 5 * 30)) % 560) + 280, 4 + i % 4, 4 + i % 4); }
  if (mode === 'grey') { c.strokeStyle = 'rgba(215,228,245,.6)'; c.lineWidth = 4; c.beginPath(); for (let i = 0; i < 60; i++) { const x = ((i * 197 - t * 420) % 1200 + 1200) % 1200 - 60, y = ((i * 131 + t * 760) % 600) + 260; c.moveTo(x, y); c.lineTo(x - 12, y + 40); } c.stroke(); }
}
function bus(c, t, mode, sp = 240, back = false) {
  town(c, t, sp, mode); const j = Math.sin(t * 9) * 1.6;
  putL(c, layer('busw' + back, g => {
    put(g, clay('buswall', 1300, 2140, q => { q.fillStyle = '#5b7f85'; q.beginPath(); q.rect(0, 0, 1300, 2140); q.roundRect(170, 380, 960, 520, 60); q.fill('evenodd'); }, { r: 16 }), -110, -110);
    box(g, 520, 270, 40, 540, '#4d6d73', { rad: 8, r: 8 });
    box(g, -80, 120, 1240, 36, '#d9b25a', { rad: 18, r: 9 });
    box(g, -100, 1330, 1300, 700, '#4a4552', { rad: 10, r: 10 });
    for (const x of [110, 550]) { box(g, x, 770, 420, 420, back ? '#4d5f8f' : '#a8504a', { rad: 70, r: 22 }); box(g, x + 28, 800, 364, 300, back ? '#5d72a6' : '#bd6156', { rad: 56, r: 18, sh: .2 }); }
    box(g, 90, 1130, 900, 120, back ? '#435482' : '#99463f', { rad: 50, r: 22 });
  }), 0);
  for (const x of [240, 540, 840]) { c.save(); c.translate(x, 150); c.rotate(Math.sin(t * 2.1 + x) * .07); box(c, -10, 0, 20, 90, '#33313c', { rad: 6, r: 4 }); c.strokeStyle = '#e8dfcf'; c.lineWidth = 15; c.beginPath(); c.arc(0, 128, 38, 0, TAU); c.stroke(); c.restore(); } return j;
}
const bagSprite = () => clay('bag', 220, 250, g => { g.strokeStyle = '#8a6a2c'; g.lineWidth = 20; g.beginPath(); g.ellipse(110, 36, 42, 30, 0, Math.PI, TAU); g.stroke(); g.fillStyle = '#c99a3e'; rr(g, 8, 30, 204, 216, 58); g.fillStyle = '#a87c2c'; rr(g, 36, 132, 148, 90, 26); g.fillStyle = '#c99a3e'; rr(g, 42, 138, 136, 78, 20); g.fillStyle = '#8a6a2c'; rr(g, 40, 100, 140, 10, 5); }, { r: 18 });
const bag = (c, x, y, s = 1, rot = 0) => { c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s); put(c, bagSprite(), -110, -125); c.restore(); };
function cord(c, x0, y0, x1, y1, sag, w = 8) { for (const [col, q, d] of [['rgba(0,0,0,.35)', w + 2, 5], ['#f2ede3', w, 0]]) { c.strokeStyle = col; c.lineWidth = q; c.lineCap = 'round'; c.beginPath(); c.moveTo(x0 + d, y0 + d); c.bezierCurveTo(x0 - 20 + d, y0 + sag + d, x1 + 40 + d, y1 - sag * .3 + d, x1 + d, y1 + d); c.stroke(); } }
const seat = { y: 800, s: 1.02, legs: 'sit' };
const sheSit = (c, T, p = {}) => person(c, SHE, { x: 740, ...seat, s: .98, cans: 'on', L: [-70, 250], R: [86, 250], look: [.7, 0], mouth: 0, front: g => cord(g, -176, -70, -72, 236, 200), ...p }, T);
const heSit = (c, T, p = {}) => person(c, HE, { x: 340, ...seat, L: [-60, 262], R: [66, 262], mouth: .1, ...p }, T);
const light = { morning: ['m', '#fff2e2', '#8a84a8'], cold: ['c', '#e9f1ff', '#70809f'], grey: ['gr', '#dbe2f0', '#5f6883'], dusk: ['d', '#ffe6d8', '#6f6490'] };
const lit = (c, m) => grade(c, 'bus' + light[m][0], 540, 760, 1150, light[m][1], light[m][2]);
function busDay(c, t, d, T, mode, label, he, she, z = 0) { camera(c, 1.02 + .03 * t / d + z, 540, 960); c.translate(0, bus(c, T, mode)); if (mode === 'cold') heater(c, T); heSit(c, T, he); sheSit(c, T, she); lit(c, mode); c.setTransform(1, 0, 0, 1, 0, 0); if (label) tag(c, label); }
function heater(c, T) { box(c, 960, 900, 130, 250, '#8b8f98', { rad: 16, r: 8 }); c.fillStyle = '#ff9a4d'; for (let i = 0; i < 4; i++) { c.globalAlpha = .7 + .2 * Math.sin(T * 5 + i); rr(c, 984, 940 + i * 46, 80, 18, 8); } c.globalAlpha = 1; c.strokeStyle = 'rgba(255,190,130,.5)'; c.lineWidth = 7; for (let i = 0; i < 3; i++) { c.beginPath(); for (let y = 0; y < 110; y += 8) c.lineTo(990 + i * 30 + Math.sin(y / 18 + T * 4 + i) * 8, 880 - y); c.stroke(); } }
window.STORY = [
  { at: 0, draw(c, t, d, L, T) { const go = ramp(t, L(2) - .1, L(2) + .9), a = ramp(t, L(2) + .5, L(2) + 1.5);
      camera(c, 1.13 - .08 * ramp(t, 0, L(2)), 540, 930); c.translate(0, bus(c, T, 'morning', 240 * 1)); const wave = 0;
      heSit(c, T, { look: [lerp(.8, .55, go), lerp(.1, -.35, a)], mouth: .35 + .5 * a, brow: -.3, R: [lerp(150, 62, go), lerp(180, 214, go)], L: [-60, lerp(262, 210, go)], lap: g => go > .98 && 0, held: g => {} });
      if (a > 0) { c.save(); c.globalAlpha = 1; person(c, SHE, { x: lerp(1330, 740, a), y: lerp(690, 800, ramp(t, L(2) + 1.1, L(2) + 1.6)), s: .98, legs: a > .95 ? 'sit' : 'stand', walk: a < .95 ? t * 9 : 0, cans: 'on', look: [-.2, .1], mouth: 0, L: [-70, 250], R: [86, 250], front: g => cord(g, -176, -70, -72, 236, 200) }, T); c.restore(); }
      bag(c, lerp(740, 342, go), lerp(1040, 1010, go) - Math.sin(go * Math.PI) * 120, lerp(1.1, .82, go), Math.sin(go * Math.PI) * -.2);
      if (go > .5) for (const [x, y] of [[262, 1016], [420, 1016]]) ball(c, x, y, 35, 35, HE.skin);
      lit(c, 'morning'); } },
  { at: 3, draw(c, t, d, L, T) { const o = ramp(t, L(4) - .3, L(4) + .2) * (1 - ramp(t, L(4) + .9, L(4) + 1.2)); camera(c, 1.25 + .06 * t / d, 560, 800); c.translate(0, bus(c, T, 'morning')); heSit(c, T, { look: [.9 * (1 - ramp(t, L(4) + 1, L(4) + 1.4)), .3 * ramp(t, L(4) + 1, L(4) + 1.4)], open: o * .35, mouth: .1 - .5 * ramp(t, L(4) + 1, L(4) + 1.5), brow: -.8, lap: null, held: g => bag(g, 4, 206, .8) }); sheSit(c, T, { look: [.8, -.1], hrot: Math.sin(T * 3.2) * .03 }); lit(c, 'morning'); } },
  { at: 5, draw(c, t, d, L, T) { busDay(c, t, d, T, 'morning', 'DAY 47', { look: [.8, 0], mouth: .7, held: g => bag(g, 4, 206, .8) }, { look: [.9, -.4], mouth: .5, hrot: .08, hx: 10 }); } },
  { at: 6, draw(c, t, d, L, T) { busDay(c, t, d, T, 'grey', 'DAY 82', { look: [.8, .1], mouth: -.3, brow: -.7, held: g => bag(g, 4, 206, .8) }, { look: [0, .6], lid: .5, mouth: -.7, brow: -.5, hy: 14, hrot: -.06 }); } },
  { at: 7, draw(c, t, d, L, T) { busDay(c, t, d, T, 'cold', 'DAY 151', { look: [.8, 0], mouth: .6, brow: -.4, x: 340 + Math.sin(T * 34) * 2.4, blush: .8, L: [-40, 150], R: [44, 176] }, { look: [.4, .2], lid: .3, mouth: .5, blush: .7 }); } },
  { at: 8, draw(c, t, d, L, T) { mirror(c, t, T, L); } },
  { at: 10, draw(c, t, d, L, T) { const a = t / d, x = lerp(1420, -420, clamp(a * 1.05)); camera(c, 1.04, 540, 940); c.translate(0, bus(c, T, 'grey')); heSit(c, T, { look: [clamp((x - 340) / 400, -1, 1), -.25], mouth: lerp(.7, -.7, ramp(a, .45, .75)), brow: -ramp(a, .4, .7), browY: -8, L: [-60, 214], R: [66, 214], held: g => bag(g, 4, 206, .8) });
      lit(c, 'grey'); person(c, SHE, { x, y: 740, s: 1.42, walk: t * 8, cans: 'on', look: [-.8, 0], mouth: 0, L: [-90, 240], R: [110, 250], front: g => cord(g, -176, -70, -84, 230, 200) }, T); } },
  { at: 11, draw(c, t, d, L, T) { const off = ramp(t, L(12) + .5, L(12) + 1.3), lau = ramp(t, L(12) + 1.5, L(12) + 1.9); camera(c, lerp(1.02, 1.16, t / d), 520, 830); c.translate(0, bus(c, T, 'grey', 240, true));
      person(c, GUY, { x: 740, ...seat, look: [-.8, 0], mouth: .8, open: .25 + .3 * Math.abs(Math.sin(T * 5)) * (1 - lau * .6), L: [-60, 262], R: [80, 230] }, T);
      sheSit(c, T, { x: 340, look: [.9 * ramp(t, .4, 1), 0], cans: off < .55 ? 'on' : 'neck', mouth: .2 + .8 * off, open: lau * (.35 + .3 * Math.abs(Math.sin(T * 9))), lid: .12 + lau * .45, hrot: -.05 * lau + lau * Math.sin(T * 9) * .025, L: off > 0 && off < 1 ? [-150, lerp(200, -90, Math.sin(off * Math.PI))] : [-70, 250], R: off > 0 && off < 1 ? [170, lerp(200, -90, Math.sin(off * Math.PI))] : [86, 250], front: g => cord(g, off < .55 ? -176 : -140, off < .55 ? -70 : 50, -72, 236, 160) }); lit(c, 'grey'); } },
  { at: 13, draw(c, t, d, L, T) { const z = lerp(1, 1.08, t / d); camera(c, z, 540, 900); c.save(); c.filter = 'blur(9px)'; putL(c, layer('blurbus', g => { g.filter = 'blur(12px)'; bus(g, 0, 'grey'); })); c.restore();
      person(c, HE, { x: 540, y: 1030, s: 1.95, legs: 'none', look: [lerp(.9, 0, ramp(t, 1.6, 2.2)), lerp(-.1, .5, ramp(t, 1.6, 2.2))], brow: -1, mouth: lerp(.35, -.4, ramp(t, 1.2, 2.2)), lid: lerp(.1, .38, ramp(t, 1.4, 2.2)) }, T); lit(c, 'grey'); } },
  { at: 14, draw(c, t, d, L, T) { cordShot(c, t, d, L, T); } },
  { at: 16, draw(c, t, d, L, T) { const g = ramp(t, 1.5, 2.4); camera(c, lerp(1.12, 1.02, t / d), 540, 920); c.translate(0, bus(c, T, 'dusk')); heSit(c, T, { look: [.8, .3], lid: .3, mouth: -.5 + .2 * g, brow: -1, tear: t > .5 && t < 2.6 ? ramp(t, .5, 2.6) : 0, R: [lerp(66, 170, g), lerp(262, 216, g)] }); bag(c, lerp(342, 740, g), lerp(1010, 1040, g) - Math.sin(g * Math.PI) * 60, lerp(.82, 1.1, g)); lit(c, 'dusk'); } },
];
function mirror(c, t, T, L) {
  const b = L(9), say = t > b ? (t - b < 1.5 ? 1 : 2) : 0; camera(c, 1 + .025 * t / 6, 540, 900);
  putL(c, layer('bath', g => { put(g, clay('tiles', 1300, 2140, q => { q.fillStyle = '#5f8a8c'; for (let y = 0; y < 2140; y += 150) for (let x = 0; x < 1300; x += 150) rr(q, x + 4, y + 4, 142, 142, 14); }, { r: 7, sh: .5 }), -110, -110); box(g, 150, 250, 780, 960, '#7a5236', { rad: 70, r: 18 }); box(g, 190, 290, 700, 880, '#8fb0b5', { rad: 46, r: 6, tex: .15, sh: 0 }); box(g, -60, 1210, 1200, 90, '#d9d3c6', { rad: 30, r: 16 }); box(g, -40, 1300, 1160, 700, '#6d5141', { rad: 20, r: 14 }); box(g, 760, 1070, 90, 150, '#d2716a', { rad: 22 }); box(g, 780, 980, 18, 130, '#f1ead9', { rad: 8, r: 5 }); box(g, 812, 1000, 18, 110, '#6fb0c9', { rad: 8, r: 5 }); }));
  c.save(); c.beginPath(); c.roundRect(192, 292, 696, 876, 44); c.clip(); const w = say === 1 ? ramp(t, b + .1, b + .4) * (1 - ramp(t, b + 1.1, b + 1.4)) : 0;
  person(c, HE, { x: 540, y: 850, s: 1.22, legs: 'none', look: [say === 2 ? .7 * Math.sin(T * 3) : 0, say === 2 ? .35 : 0], brow: say === 2 ? -.9 : -.2, mouth: say === 2 ? -.2 : .7, open: w * .5 + (say === 2 ? .12 : 0), blush: say === 2 ? 1 : .2, L: [-110, 268], R: [lerp(110, 190, w), lerp(268, -60, w) + Math.sin(T * 14) * 12 * w], held: null }, T);
  c.fillStyle = 'rgba(255,255,255,.09)'; c.beginPath(); c.moveTo(250, 1170); c.lineTo(620, 290); c.lineTo(740, 290); c.lineTo(370, 1170); c.fill(); c.restore();
  bubble(c, t, 660, 425, ['Hi! I\'m...'], -1, say === 1 ? ramp(t, b + .15, b + .4) : 0); bubble(c, t, 660, 425, ['...hi.'], -1, say === 2 ? ramp(t, b + 1.5, b + 1.75) : 0);
  grade(c, 'bath', 540, 640, 1150, '#fff8ea', '#6f7f98'); tag(c, 'DAY 213', 150);
}
function cordShot(c, t, d, L, T) {
  const f = L(15), z = lerp(1, 1.13, ramp(t, f - .4, d)), drop = ramp(t, .5, 1.2), sw = Math.sin((t - 1) * 3.4) * Math.exp(-Math.max(0, t - 1) * .32) * drop;
  camera(c, z, 540, 900);
  putL(c, layer('door', g => { g.filter = 'blur(7px)'; box(g, -100, -100, 1300, 2140, '#4e6c74', { r: 14 }); box(g, 60, 120, 440, 1300, '#a9b7c4', { rad: 40, r: 14 }); box(g, 580, 120, 440, 1300, '#a9b7c4', { rad: 40, r: 14 }); box(g, 508, 60, 64, 1400, '#2e3a42', { rad: 14 }); box(g, 150, 100, 40, 1500, '#d9b25a', { rad: 20 }); box(g, -100, 1430, 1300, 700, '#3f3b48', { r: 12 }); }));
  put(c, clay('coatbig', 820, 1500, g => { g.fillStyle = SHE.top; g.beginPath(); g.moveTo(170, -40); g.bezierCurveTo(60, 200, 20, 600, 0, 1000); g.quadraticCurveTo(0, 1080, 90, 1080); g.lineTo(820, 1080); g.lineTo(820, -40); g.fill(); g.strokeStyle = '#7e2f2a'; g.lineWidth = 12; g.beginPath(); g.moveTo(560, -40); g.lineTo(540, 1080); g.stroke(); g.fillStyle = '#7e2f2a'; for (const y of [160, 420, 680, 940]) el(g, 640, y, 26, 26); g.fillStyle = '#93372f'; rr(g, 150, 470, 330, 300, 40); g.fillStyle = SHE.top; rr(g, 162, 508, 306, 250, 34); }, { r: 34, tex: 1.6 }), 250, -40);
  limb(c, SHE.pants, 210, 520, 1120, 520, 1900); limb(c, SHE.pants, 210, 820, 1120, 820, 1900);
  limb(c, SHE.top, 190, 960, -60, 985, 520); ball(c, 985, 640, 88, 96, SHE.skin);
  // the cord hangs out of the pocket, ending in a bare plug
  const px = 470, py = 470, ex = 330 + sw * 95, ey = lerp(560, 1080, drop); c.lineCap = 'round';
  for (const [col, w, o] of [['rgba(0,0,0,.35)', 24, 10], ['#f2ede3', 20, 0], ['rgba(255,255,255,.5)', 5, -4]]) { c.strokeStyle = col; c.lineWidth = w; c.beginPath(); c.moveTo(560 + o, -40); c.bezierCurveTo(400 + o, 120, 560 + o, 330, px + o, py + o); if (drop > 0) { c.moveTo(px - 60 + o, py + o); c.bezierCurveTo(px - 130 + o, py + 130 * drop, ex + 20 + o, ey - 220 * drop, ex + o, ey); } c.stroke(); }
  if (drop > 0) { c.save(); c.translate(ex, ey); c.rotate(-sw * .22); box(c, -26, -10, 52, 104, '#d8574f', { rad: 18, r: 12 }); box(c, -11, 88, 22, 78, '#e6c56a', { rad: 9, r: 7 }); c.fillStyle = '#3a3030'; c.fillRect(-11, 112, 22, 5); c.fillRect(-11, 134, 22, 5); c.restore(); }
  put(c, clay('lip', 330, 60, g => { g.fillStyle = '#a63f37'; rr(g, 0, 0, 330, 52, 24); }, { r: 12 }), 398, 440 );
  const q = ramp(t, f, f + 1); grade(c, 'cord', 380, 980, 1050, '#fff3e8', '#4c4c70'); if (q) { c.globalAlpha = q * .55; const g = c.createRadialGradient(330, 1130, 150, 330, 1130, 800); g.addColorStop(0, 'rgba(4,3,12,0)'); g.addColorStop(1, 'rgba(4,3,12,1)'); c.fillStyle = g; c.fillRect(-200, -200, 1500, 2400); c.globalAlpha = 1; }
}
