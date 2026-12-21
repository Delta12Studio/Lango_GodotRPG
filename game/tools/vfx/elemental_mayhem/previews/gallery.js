// The player of gallery.html. Works offline: it loads the exported PNG files themselves and stacks them with the same rules the game uses.
(function () {
const $ = i => document.getElementById(i), D = window.EM;
const EL = {F: '#f0762c', I: '#9fe0f5', L: '#a06cf0', E: '#c99a5b', W: '#3f8fe8'}, ORDER = ['NW', 'N', 'NE', 'W', '', 'E', 'SW', 'S', 'SE'];
const MODES = {forward: 'Forward', area: 'Area', sword: 'Sword', bow: 'Bow', reaction: 'Reaction'}, SPEED = [.1, .25, .5, 1, 1.5, 2], K = .62;
const BG = {Sand: [203, 166, 102], Grass: [96, 134, 78], Dark: [30, 28, 44], Bright: [232, 226, 210], Grey: [110, 110, 110]};
if (!D || !D.anims.length) { $('wrap').innerHTML = '<p id="empty">No animation data found. Run tools/build_gallery.py once, then open this page again.</p>'; return; }
const S = {a: D.anims[0], dir: 'E', all: false, scale: 2, speed: 3, play: true, t: 0, part: '', off: new Set(), bg: 'Sand', tier: 0};

// ---------------------------------------------------------------- pictures
const imgs = new Map(), queue = []; let pending = 0, total = 0, busy = 0;
function load() { $('load').hidden = !pending; if (pending) $('load').textContent = `Loading pictures: ${total - pending} of ${total}`; }
function pump() {                                                     // 40 at a time; a picture that fails is asked for again, up to three times
  while (busy < 40 && queue.length) {
    const [i, src, n] = queue.shift(); busy++;
    i.onload = () => { busy--; pending--; if (!pending) total = 0; load(); if (!S.play && !pending) paint(); pump(); };
    i.onerror = () => { busy--; if (n < 3) { queue.push([i, src, n + 1]); setTimeout(pump, 120); } else { pending--; console.warn('missing picture', src); load(); pump(); } };
    i.src = n ? src + '?' + n : src;
  }
}
function img(src) { let i = imgs.get(src); if (!i) { i = new Image(); imgs.set(src, i); pending++; total++; queue.push([i, src, 0]); load(); pump(); } return i; }
const num3 = f => String(f).padStart(3, '0'), hsrc = (a, b, f) => `../source/kiana/${a}/${b}/frame_${num3(f)}.png`, fsrc = (p, l, f) => `../${p}/${l}/frame_${num3(f)}.png`;
const sum = a => a.reduce((x, y) => x + y, 0);

// ---------------------------------------------------------------- time
function line(dn) {                                                   // what plays for one direction: the whole spell, or one part again and again
  const A = S.a, T = A.tl[dn]; if (!S.part) return T;
  const p = A.phases[dn][S.part], m = D.parts[p], len = sum(m.frame_durations_ms), c = T.clips.find(q => q.p === p), pos = c && m.origin !== 'caster_feet' ? [c.x, c.y] : [0, 0];
  return {len: m.loop ? len : len + 300, clips: [{p, n: S.part, at: 0, until: null, x: pos[0], y: pos[1], vx: 0, vy: 0, z: 0, fall: 0, skip: 0}], hero: T.hero && [[0, T.hero.length > 1 ? T.hero[1][1] : T.hero[0][1]]], sprites: T.sprites.map(s => ({...s, at: 0, until: null}))};
}
function frameAt(ms, t, loop) {
  const s = sum(ms); if (loop) t = t % s; else if (t >= s) return -1;
  for (let i = 0; i < ms.length; i++) { if (t < ms[i]) return i; t -= ms[i]; }
  return ms.length - 1;
}
function heroFrame(h, t, n) {
  const ms = t - h[0];
  if (h[2]) { let r = ms, k = h[2].length - 1; for (let i = 0; i < h[3].length; i++) { if (r < h[3][i]) { k = i; break; } r -= h[3][i]; } return Math.min(n - 1, h[2][k]); }
  const k = Math.floor(ms / 1000 * (D.rate[h[1]] || 10)); return D.once.includes(h[1]) ? Math.min(k, n - 1) : k % n;
}
function active(T, t) {
  const o = [];
  for (const c of T.clips) {
    const m = D.parts[c.p], t0 = t - c.at; if (t0 < 0 || (c.until && t >= c.until)) continue;
    const i = frameAt(m.frame_durations_ms, t0 + c.skip, m.loop); if (i < 0) continue;
    o.push({c, m, i, px: c.x + c.vx * t0 / 1000, py: c.y + c.vy * t0 / 1000, z: Math.max(0, c.z - c.fall * t0 / 1000), an: m.anchors[m.origin] || (m.anchors_per_frame[m.origin] || [])[i] || [0, 0]});
  }
  return o;
}
function frames(dn) {                                                 // all moments at which some picture changes
  const T = line(dn), s = new Set([0]);
  for (const c of T.clips) {
    const m = D.parts[c.p], ms = m.frame_durations_ms, end = Math.min(T.len, c.until || (m.loop ? T.len : 1e9)); let t = c.at - c.skip, i = 0;
    while (t < end) { if (t >= c.at) s.add(Math.round(t)); if (i >= ms.length) { if (!m.loop) break; i = 0; } t += ms[i++]; }
  }
  return [...s].filter(t => t < T.len).sort((a, b) => a - b);
}

// ---------------------------------------------------------------- one direction
function cell(g, dn, t, fx, fy, w, h) {                               // drawing order of the game: ground, light, behind Kiana, Kiana, in front
  const T = line(dn), q = [], A = active(T, t), marks = [];
  g.save(); g.beginPath(); g.rect(0, 0, w, h); g.clip(); g.fillStyle = `rgb(${BG[S.bg]})`; g.fillRect(0, 0, w, h);
  if ($('grid').checked) {
    g.fillStyle = S.bg === 'Dark' ? 'rgba(255,255,255,.035)' : 'rgba(0,0,0,.045)';
    for (let y = (fy % 16) - 16; y < h; y += 16) for (let x = (fx % 16) - 16; x < w; x += 16) if ((Math.round((x - fx) / 16) + Math.round((y - fy) / 16)) & 1) g.fillRect(x, y, 16, 16);
  }
  for (const {c, m, i, px, py, z, an} of A) {
    const x = Math.round(fx + px - an[0]), y = Math.round(fy + py - an[1]);
    for (const [id, ord, add, dep] of m.layers) {
      if (S.off.has(id)) continue;
      const gr = ord <= 3, ys = dep === 'y_sorted', before = ys ? py < 0 : ord < 6;
      q.push([gr ? 0 : before ? 1 : 3, ys && !gr ? 5 + py / 1e3 : ord, q.length, img(fsrc(c.p, id, i)), x, gr ? y : y - Math.round(z), add]);
    }
  }
  if ($('hero').checked) {
    if (T.hero) { let k = T.hero[0]; for (const n of T.hero) if (t >= n[0]) k = n; const b = D.body[dn]; q.push([2, 0, 0, img(hsrc(k[1], b, heroFrame(k, t, D.hero[k[1]][b]))), fx - 34, fy - 56, false]); }
    for (const s of T.sprites || []) { if (t < (s.at || 0) || (s.until && t >= s.until)) continue; const p = s.pos || [0, 0], o = D.sprites[s.png]; q.push([2, p[1] / 1e3, 0, img('../source/' + s.png), Math.round(fx + p[0] - o[0]), Math.round(fy + p[1] - o[1]), false]); }
  }
  q.sort((a, b) => a[0] - b[0] || a[1] - b[1] || a[2] - b[2]);
  for (const e of q) { if (!e[3].complete || !e[3].naturalWidth) continue; g.globalCompositeOperation = e[6] ? 'lighter' : 'source-over'; g.drawImage(e[3], e[4], e[5]); }
  g.globalCompositeOperation = 'source-over';
  if ($('coll').checked) for (const a of A) for (const [s, col] of [[a.m.ground_footprint, '#39e58c'], [a.m.collision, '#ff4d6d']]) for (const k of Array.isArray(s) ? s : [s]) if (k) shape(g, k, col, dn, fx + a.px, fy + a.py);
  if ($('anch').checked) for (const {m, i, px, py, z, an} of A) {
    const pts = {...m.anchors}; for (const k in m.anchors_per_frame) if (m.anchors_per_frame[k][i]) pts[k] = m.anchors_per_frame[k][i];
    for (const k in pts) {
      if (!pts[k]) continue;
      const up = /ground|feet|shadow|target|impact/.test(k) ? 0 : z, x = Math.round(fx + px - an[0] + pts[k][0]), y = Math.round(fy + py - an[1] + pts[k][1] - up);
      g.fillStyle = '#000'; g.fillRect(x - 3, y - 1, 7, 3); g.fillRect(x - 1, y - 3, 3, 7); g.fillStyle = '#5dff9d'; g.fillRect(x - 2, y, 5, 1); g.fillRect(x, y - 2, 1, 5); marks.push([x, y, k]);
    }
  }
  g.restore(); return [A, marks];
}
function shape(g, s, col, dn, x, y) {                                 // suggested shapes, as they lie on the ground
  const v = D.vec[dn], gy = v[1] / K, n = Math.hypot(v[0], gy), ax = -gy / n, ay = v[0] / n * K, P = (u, w) => [x + v[0] * u + ax * w, y + v[1] * u + ay * w];
  const path = p => { g.beginPath(); p.forEach((q, i) => i ? g.lineTo(q[0], q[1]) : g.moveTo(q[0], q[1])); g.closePath(); g.stroke(); }, num = (...k) => { for (const i of k) if (typeof s[i] === 'number') return s[i]; return 0; };
  const L = num('length_px', 'reach_px', 'length'), r = num('radius_px', 'radius', 'r'), kind = s.shape || ''; g.strokeStyle = col; g.lineWidth = 1; g.setLineDash([3, 2]);
  if (kind === 'cone') { const hw = num('half_width_at_end_px') || L * .6, t = Math.atan2(hw, L * .86), p = [[x, y]]; for (let i = -12; i <= 12; i++) { const a = i / 12 * t; p.push(P(L * Math.cos(a), L * Math.sin(a))); } path(p); }
  else if (L && /rect|lane|front|band|capsule|box|strip|line/.test(kind)) { const a = num('half_width_start_px', 'half_width_at_start_px', 'half_width_px', 'half_width') || num('width_px') / 2 || 10, b = num('half_width_end_px', 'half_width_at_end_px') || a, o = num('start_px', 'from_px'); path([P(o, -a), P(o + L, -b), P(o + L, b), P(o, a)]); }
  else { const rx = num('rx_px', 'radius_x_px', 'rx') || num('width_px') / 2 || r, ry = num('ry_px', 'radius_y_px', 'ry') || num('height_px') / 2 || rx * (s.plane === 'screen' ? 1 : K), o = s.offset_px || [0, 0]; if (rx) { g.beginPath(); g.ellipse(x + (o[0] || 0), y + (o[1] || 0), rx, ry, 0, 0, 7); g.stroke(); } }
  g.setLineDash([]);
}

// ---------------------------------------------------------------- the picture
const one = () => S.a.any ? 'E' : S.dir, all = () => S.all && !S.a.any;
function text(g, s, x, y, px) { g.font = `${px}px ui-monospace, Consolas, monospace`; g.lineWidth = 3; g.strokeStyle = 'rgba(10,8,20,.85)'; g.strokeText(s, x, y); g.fillStyle = '#fff'; g.fillText(s, x, y); }
function paint() {
  const A = S.a, ds = all() ? ORDER : [one()], cam = $('cam').checked, v = A.view[one()] || A.view.E, w = cam ? 480 : v[0][0], h = cam ? 270 : v[0][1], cols = ds.length > 1 ? 3 : 1, gap = ds.length > 1 ? 2 : 0;
  const dpr = window.devicePixelRatio || 1, k = Math.max(1, Math.round(S.scale * dpr)), cv = $('cv'), W = cols * w + (cols - 1) * gap, H = cols * h + (cols - 1) * gap;
  if (cv.width !== W * k || cv.height !== H * k) { cv.width = W * k; cv.height = H * k; }
  cv.style.width = W * k / dpr + 'px'; cv.style.height = H * k / dpr + 'px';
  const g = cv.getContext('2d'); g.setTransform(1, 0, 0, 1, 0, 0); g.fillStyle = '#12101c'; g.fillRect(0, 0, cv.width, cv.height); let info = null;
  ds.forEach((dn, i) => {
    if (!dn) return;
    const ox = (i % cols) * (w + gap) * k, oy = Math.floor(i / cols) * (h + gap) * k, f = cam ? [240, 157] : A.view[dn][1];
    g.setTransform(k, 0, 0, k, ox, oy); g.imageSmoothingEnabled = false; const [a, marks] = cell(g, dn, S.t, f[0], f[1], w, h);
    g.setTransform(1, 0, 0, 1, ox, oy); if (!info || dn === S.dir) info = a; if (cols > 1) text(g, dn, 8 * dpr, 18 * dpr, 13 * dpr);
    if (S.scale > 1) for (const s of marks) text(g, s[2], (s[0] + 4) * k, (s[1] - 2) * k, 11 * dpr);
  });
  const ev = []; info.forEach(a => (a.m.events || []).forEach(e => { if (e.frame === a.i) ev.push(e.type); }));
  $('info').textContent = `${Math.round(S.t)} ms   ` + info.map(a => `${a.c.n} ${a.i + 1}/${a.m.frame_durations_ms.length}`).join('   ') + (ev.length ? '   event: ' + [...new Set(ev)].join(', ') : '');
  strip(); if (A.original && $('cmp').checked) $('orig').style.width = 480 * k / dpr + 'px';
}
function strip() {                                                    // the parts of the spell along time; bright ticks are hits
  const c = $('tl'), dpr = window.devicePixelRatio || 1, T = line(one()), W = c.clientWidth, ends = [], row = [];
  const span = T.clips.map(q => { const m = D.parts[q.p]; return Math.min(T.len, q.until || (m.loop ? T.len : q.at + sum(m.frame_durations_ms) - q.skip)); });
  T.clips.forEach((q, i) => { let r = ends.findIndex(v => v <= q.at); if (r < 0) { r = ends.length; ends.push(0); } ends[r] = span[i]; row[i] = r; });
  const rh = ends.length > 5 ? 11 : 18, H = ends.length * rh + 4, pw = Math.round(W * dpr), ph = Math.round(H * dpr); if (c.width !== pw || c.height !== ph) { c.width = pw; c.height = ph; c.style.height = H + 'px'; }
  const g = c.getContext('2d'), X = t => t / T.len * W, col = EL[S.a.id[0]] || EL.I; g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, W, H);
  T.clips.forEach((q, i) => {
    const m = D.parts[q.p], x = X(q.at), w = Math.max(2, X(span[i]) - x - 1), y = row[i] * rh, ms = m.frame_durations_ms;
    g.globalAlpha = m.loop ? 1 : .55; g.fillStyle = m.loop ? '#4a4270' : col; g.fillRect(x, y, w, rh - 2); g.globalAlpha = 1;
    for (const e of m.events || []) { const a = q.at - q.skip + sum(ms.slice(0, e.frame)); if (a < span[i] && a >= q.at) { g.fillStyle = /impact|damage/.test(e.type) ? '#ffe08a' : '#b9b2cf'; g.fillRect(X(a), y, 2, rh - 2); } }
    if (w > 46 && rh > 12) { g.save(); g.beginPath(); g.rect(x, 0, w - 3, H); g.clip(); g.fillStyle = '#fff'; g.font = '11px "Segoe UI",sans-serif'; g.fillText(q.n + (m.loop ? ' (loop)' : ''), x + 5, y + 12); g.restore(); }
  });
  g.fillStyle = '#fff'; g.fillRect(Math.round(X(S.t)), 0, 2, H);
}

// ---------------------------------------------------------------- controls
function btn(txt, on, fn, label) { const b = document.createElement('button'); b.textContent = txt; b.setAttribute('aria-pressed', on); if (label) b.setAttribute('aria-label', label); b.onclick = fn; return b; }
function ui() {
  const ids = [], A = S.a, dn = one(); D.anims.forEach(a => { if (!ids.some(q => q.id === a.id)) ids.push(a); }); const ts = [...new Set(ids.map(a => a.tier))];
  $('tiers').replaceChildren(btn('All', !S.tier, () => { S.tier = 0; ui(); }, 'All tiers'), ...ts.filter(t => t).map(t => btn('T' + t, S.tier === t, () => { S.tier = t; ui(); }, 'Tier ' + t)));
  const box = [];
  for (const t of ts) {
    if (S.tier && t !== S.tier) continue;
    const h = document.createElement('h2'); h.textContent = t ? 'Tier ' + t : 'Reactions'; box.push(h);
    for (const a of ids.filter(a => a.tier === t)) {
      const b = btn('', a.id === A.id, () => pick(D.anims.find(q => q.id === a.id && q.anim === A.anim) || a)), d = document.createElement('span'); b.className = 'spell'; d.className = 'dots'; b.style.setProperty('--c', EL[a.id[0]] || EL.I);
      for (const c of t ? a.id : 'I') { const i = document.createElement('i'); i.style.background = EL[c]; d.append(i); } b.append(d, a.name); box.push(b);
    }
  }
  $('spells').replaceChildren(...box); $('title').textContent = A.name; $('modes').replaceChildren(...D.anims.filter(a => a.id === A.id).map(a => btn(MODES[a.anim] || a.anim, a === A, () => pick(a))));
  $('part').replaceChildren(new Option('Whole animation', ''), ...Object.keys(A.phases[dn]).map(p => new Option('Only ' + p + (D.parts[A.phases[dn][p]].loop ? ' (loop)' : ''), p))); $('part').value = S.part;
  $('compass').replaceChildren(...ORDER.map(d => { const b = d ? btn(d, !S.all && d === S.dir, () => { S.dir = d; S.all = false; go(); }) : btn('All 8', S.all, () => { S.all = !S.all; if (S.all) S.scale = 1; go(); }); b.disabled = A.any; return b; }));
  $('sizes').replaceChildren(...[1, 2, 3, 4].map(k => btn(k === 1 ? '1× game' : k + '×', S.scale === k, () => { S.scale = k; ui(); paint(); }))); $('bgs').replaceChildren(...Object.keys(BG).map(k => btn(k, S.bg === k, () => { S.bg = k; ui(); paint(); })));
  const ls = new Map(); Object.values(A.phases[dn]).concat(A.tl[dn].clips.map(c => c.p)).forEach(p => D.parts[p].layers.forEach(l => ls.set(l[0], l)));
  $('layers').replaceChildren(...[...ls.values()].sort((a, b) => a[1] - b[1]).map(l => {
    const b = document.createElement('label'), i = document.createElement('input'), s = document.createElement('span'); b.className = 'c'; i.type = 'checkbox'; i.checked = !S.off.has(l[0]); i.onchange = () => { i.checked ? S.off.delete(l[0]) : S.off.add(l[0]); paint(); }; s.textContent = l[2] ? 'additive' : 'normal'; b.append(i, l[0], s); return b;
  }));
  $('cap').textContent = `${A.any ? 'Same in every direction' : S.all ? 'All eight directions, each one drawn separately' : 'Direction ' + S.dir}. ${S.scale === 1 ? 'Real game size.' : 'Enlarged ' + S.scale + ' times, no smoothing.'}`;
  const o = $('cmp').checked && A.original; $('origfig').hidden = !o; if (o && !$('orig').src.endsWith('original/' + A.original)) $('orig').src = 'original/' + A.original;
}
function preload() { for (const dn of all() ? Object.keys(D.vec) : [one()]) for (const p of new Set(line(dn).clips.map(c => c.p))) for (const l of D.parts[p].layers) D.parts[p].frame_durations_ms.forEach((_, i) => img(fsrc(p, l[0], i))); }
function go() { ui(); preload(); paint(); }
function pick(a) { S.a = a; S.t = 0; S.part = ''; S.off.clear(); history.replaceState(null, '', '#' + a.id + '_' + a.anim); go(); }
function setPlay(p) { S.play = p; $('play').textContent = p ? 'Pause' : 'Play'; }
function step(k) { setPlay(false); const f = frames(one()); let i = f.findIndex(t => t > S.t + .01); if (i < 0) i = f.length; S.t = f[k > 0 ? i % f.length : (i - 2 + f.length) % f.length]; paint(); }
$('play').onclick = () => setPlay(!S.play); $('next').onclick = () => step(1); $('prev').onclick = () => step(-1);
$('speed').oninput = e => { S.speed = +e.target.value; $('sp').textContent = SPEED[S.speed] * 100 + ' %'; };
$('part').onchange = e => { S.part = e.target.value; S.t = 0; go(); };
for (const i of ['hero', 'grid', 'anch', 'coll', 'cmp', 'cam']) $(i).onchange = () => { ui(); paint(); };
const seek = e => { const r = $('tl').getBoundingClientRect(); S.t = Math.max(0, Math.min(.9999, (e.clientX - r.left) / r.width)) * line(one()).len; setPlay(false); paint(); };
$('tl').onpointerdown = e => { $('tl').setPointerCapture(e.pointerId); seek(e); $('tl').onpointermove = seek; }; $('tl').onpointerup = () => { $('tl').onpointermove = null; };
addEventListener('keydown', e => {
  if (/INPUT|SELECT/.test(e.target.tagName)) return;
  if (e.key === ' ' && e.target.tagName !== 'BUTTON') { e.preventDefault(); setPlay(!S.play); } if (e.key === '.') step(1); if (e.key === ',') step(-1);
});
addEventListener('resize', paint);
let last = 0;
function tick(n) {
  const dt = Math.min(100, n - last); last = n;
  if (S.play && !pending) { S.t += dt * SPEED[S.speed]; const l = line(one()).len; if (S.t >= l) { if ($('rep').checked) S.t %= l; else { S.t = l - 1; setPlay(false); } } paint(); }
  requestAnimationFrame(tick);
}
window.GALLERY = {S, D, paint, pick, go, step, setPlay};
const h = location.hash.slice(1); pick(D.anims.find(a => a.id + '_' + a.anim === h) || D.anims.find(a => a.id === 'FFF') || D.anims[0]); requestAnimationFrame(tick);
})();
