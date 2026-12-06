/* SSU Interactive Lecture Note — helper library (의존성 없음, ES2020)
   노트 HTML 안에 <script> 로 인라인해 사용함. 외부 파일로 링크하지 않음. */

/* ---------- 기본 유틸 ---------- */
const SVGNS = 'http://www.w3.org/2000/svg';
const fmt = (v, d = 2) => (Number.isFinite(v) ? v.toFixed(d) : '—');
const fmtSci = (v, d = 2) =>
  !Number.isFinite(v) ? '—'
  : (Math.abs(v) >= 1e4 || (Math.abs(v) < 1e-3 && v !== 0)) ? v.toExponential(d) : v.toFixed(d);
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

function el(tag, attrs = {}, ...kids) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === 'class') n.className = v;
    else if (k === 'html') n.innerHTML = v;
    else if (k.startsWith('on')) n.addEventListener(k.slice(2), v);
    else n.setAttribute(k, v);
  }
  kids.flat().forEach(c => n.append(c?.nodeType ? c : document.createTextNode(c)));
  return n;
}
function svg(tag, attrs = {}) {
  const n = document.createElementNS(SVGNS, tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  return n;
}

/* 시드 고정 난수 — 강의 중 같은 그림이 재현되어야 하므로 Math.random 을 쓰지 않음 */
function rng(seed = 42) {
  let a = seed >>> 0;
  const u = () => { a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  u.normal = (mu = 0, sd = 1) => {              // Box-Muller
    const u1 = Math.max(u(), 1e-12), u2 = u();
    return mu + sd * Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  u.pick = arr => arr[Math.floor(u() * arr.length)];
  return u;
}

/* ---------- 컨트롤 ---------- */
/* Slider(container, {key,label,min,max,step,value,unit,state,onchange,log}) */
function Slider(host, o) {
  const wrap = el('div', { class: 'ctl' });
  const out = el('span', { class: 'val' });
  const lab = el('label', {}, el('span', {}, o.label), out);
  const inp = el('input', {
    type: 'range', min: o.log ? Math.log10(o.min) : o.min,
    max: o.log ? Math.log10(o.max) : o.max,
    step: o.log ? 0.01 : (o.step ?? 0.01),
    value: o.log ? Math.log10(o.value) : o.value,
    'aria-label': o.label, 'data-key': o.key
  });
  inp.dataset.log = o.log ? '1' : '';
  const read = () => o.log ? Math.pow(10, +inp.value) : +inp.value;
  const show = () => { out.textContent = fmtSci(read(), o.digits ?? 2) + (o.unit ? ' ' + o.unit : ''); };
  inp.addEventListener('input', () => {          // input = 연속 갱신. change 를 쓰지 않음
    o.state[o.key] = read(); show(); o.onchange();
  });
  show();
  wrap.append(lab, inp); host.append(wrap);
  return inp;
}

/* Select(container, {key,label,options:[[value,label]],value,state,onchange}) */
function Select(host, o) {
  const wrap = el('div', { class: 'ctl' });
  const sel = el('select', { 'aria-label': o.label, 'data-key': o.key });
  o.options.forEach(([v, t]) => sel.append(el('option', { value: v }, t ?? v)));
  sel.value = o.value;
  sel.addEventListener('change', () => { o.state[o.key] = sel.value; o.onchange(); });
  wrap.append(el('label', {}, el('span', {}, o.label)), sel);
  host.append(wrap);
  return sel;
}

/* Toggle(container, {key,label,value,state,onchange}) */
function Toggle(host, o) {
  const wrap = el('div', { class: 'ctl' });
  const box = el('input', { type: 'checkbox', 'aria-label': o.label, 'data-key': o.key });
  box.checked = !!o.value;
  box.addEventListener('change', () => { o.state[o.key] = box.checked; o.onchange(); });
  wrap.append(el('label', {}, el('span', {}, o.label), box));
  host.append(wrap);
  return box;
}

/* 초기값 복원 — 모든 위젯에 필수 */
function syncControls(root, state) {
  root.querySelectorAll('[data-key]').forEach(c => {
    const v = state[c.dataset.key];
    if (v === undefined) return;
    if (c.type === 'checkbox') c.checked = !!v;
    else if (c.dataset.log) c.value = Math.log10(v);
    else c.value = v;
    c.dispatchEvent(new Event('input', { bubbles: false }));
  });
}
function ResetButton(host, root, init, state, render) {
  const b = el('button', { type: 'button', class: 'reset' }, '초기값');
  b.addEventListener('click', () => { Object.assign(state, init); syncControls(root, state); render(); });
  host.append(b);
  return b;
}

/* ---------- 플롯 (SVG) ---------- */
class Plot {
  constructor(host, o = {}) {
    this.o = Object.assign({ w: 640, h: 360, pad: { l: 56, r: 16, t: 14, b: 44 },
      xlim: [0, 1], ylim: [0, 1], xlabel: '', ylabel: '', grid: true,
      xlog: false, desc: '그래프' }, o);
    this.svg = svg('svg', {
      viewBox: `0 0 ${this.o.w} ${this.o.h}`, role: 'img',
      'aria-label': this.o.desc, preserveAspectRatio: 'xMidYMid meet'
    });
    host.innerHTML = ''; host.append(this.svg);
    this.layer = svg('g'); this.axes = svg('g', { class: 'axis' });
    this.svg.append(this.axes, this.layer);
    this.drawAxes();
  }
  get iw() { const p = this.o.pad; return this.o.w - p.l - p.r; }
  get ih() { const p = this.o.pad; return this.o.h - p.t - p.b; }
  /* 축 범위는 상태와 무관하게 고정함. 자동 스케일은 변화를 감춤. */
  X(v) { const [a, b] = this.o.xlim;
    const t = this.o.xlog ? (Math.log10(v) - Math.log10(a)) / (Math.log10(b) - Math.log10(a))
                          : (v - a) / (b - a);
    return this.o.pad.l + t * this.iw; }
  Y(v) { const [a, b] = this.o.ylim; return this.o.pad.t + (1 - (v - a) / (b - a)) * this.ih; }
  ticks(lim, n = 5, log = false) {
    const out = [];
    if (log) { const [a, b] = lim.map(Math.log10);
      for (let e = Math.ceil(a); e <= Math.floor(b); e++) out.push(Math.pow(10, e)); return out; }
    const [a, b] = lim, step = (b - a) / n;
    for (let i = 0; i <= n; i++) out.push(a + i * step);
    return out;
  }
  drawAxes() {
    const p = this.o.pad, g = this.axes;
    g.append(svg('line', { x1: p.l, y1: this.o.h - p.b, x2: p.l + this.iw, y2: this.o.h - p.b }));
    g.append(svg('line', { x1: p.l, y1: p.t, x2: p.l, y2: this.o.h - p.b }));
    const grid = svg('g', { class: 'grid' }); this.svg.insertBefore(grid, this.axes);
    for (const t of this.ticks(this.o.xlim, 5, this.o.xlog)) {
      const x = this.X(t);
      if (this.o.grid) grid.append(svg('line', { x1: x, y1: p.t, x2: x, y2: this.o.h - p.b }));
      const tx = svg('text', { x, y: this.o.h - p.b + 16, 'text-anchor': 'middle' });
      tx.textContent = this.o.xlog ? fmtSci(t, 0) : fmt(t, Math.abs(t) < 10 ? 1 : 0);
      g.append(tx);
    }
    for (const t of this.ticks(this.o.ylim, 4)) {
      const y = this.Y(t);
      if (this.o.grid) grid.append(svg('line', { x1: p.l, y1: y, x2: p.l + this.iw, y2: y }));
      const tx = svg('text', { x: p.l - 8, y: y + 4, 'text-anchor': 'end' });
      tx.textContent = fmt(t, Math.abs(t) < 10 ? 2 : 0);
      g.append(tx);
    }
    if (this.o.xlabel) { const t = svg('text', { class: 'axis-label', x: p.l + this.iw / 2,
      y: this.o.h - 6, 'text-anchor': 'middle' }); t.textContent = this.o.xlabel; g.append(t); }
    if (this.o.ylabel) { const t = svg('text', { class: 'axis-label', x: 12, y: p.t + this.ih / 2,
      'text-anchor': 'middle', transform: `rotate(-90 12 ${p.t + this.ih / 2})` });
      t.textContent = this.o.ylabel; g.append(t); }
  }
  clear() { this.layer.innerHTML = ''; }
  sample(f, a, b, n = 240, log = false) {
    const pts = [];
    for (let i = 0; i <= n; i++) {
      const t = i / n;
      const x = log ? Math.pow(10, Math.log10(a) + t * (Math.log10(b) - Math.log10(a))) : a + t * (b - a);
      const y = f(x);
      if (Number.isFinite(y)) pts.push([x, y]);      // 정의역 밖은 버림 — 선이 튀지 않게
    }
    return pts;
  }
  /* 클리핑: ylim 밖 점은 잘라내되 선을 끊어 표시 */
  line(pts, o = {}) {
    const [lo, hi] = this.o.ylim;
    let d = '', pen = false;
    for (const [x, y] of pts) {
      if (y < lo || y > hi) { pen = false; continue; }
      d += (pen ? 'L' : 'M') + this.X(x).toFixed(1) + ' ' + this.Y(y).toFixed(1) + ' ';
      pen = true;
    }
    const path = svg('path', { d, fill: 'none', 'stroke-width': o.width ?? 2,
      class: 'series-' + (o.color ?? 'acc'), 'stroke-linejoin': 'round' });
    if (o.dash) path.setAttribute('stroke-dasharray', o.dash);
    if (o.opacity) path.setAttribute('opacity', o.opacity);
    this.layer.append(path);
    return path;
  }
  points(pts, o = {}) {
    const g = svg('g');
    for (const [x, y] of pts) {
      if (y < this.o.ylim[0] || y > this.o.ylim[1]) continue;
      g.append(svg('circle', { cx: this.X(x), cy: this.Y(y), r: o.r ?? 3,
        fill: o.fill ?? 'var(--ssu-acc2)', 'fill-opacity': o.opacity ?? .75 }));
    }
    this.layer.append(g); return g;
  }
  bars(items, o = {}) {                       // items: [[label, value]]
    const g = svg('g'), n = items.length, w = this.iw / n * .68;
    items.forEach(([lab, v], i) => {
      const cx = this.o.pad.l + this.iw * (i + .5) / n;
      const y0 = this.Y(clamp(0, ...this.o.ylim)), y1 = this.Y(clamp(v, ...this.o.ylim));
      g.append(svg('rect', { x: cx - w / 2, y: Math.min(y0, y1), width: w,
        height: Math.abs(y1 - y0), fill: o.fill ?? 'var(--ssu-acc)', 'fill-opacity': .85 }));
      const t = svg('text', { class: 'axis-label', x: cx, y: this.o.h - this.o.pad.b + 16,
        'text-anchor': 'middle' }); t.textContent = lab; g.append(t);
    });
    this.layer.append(g); return g;
  }
  band(pts, o = {}) {                          // pts: [[x, lo, hi]]
    let d = 'M' + pts.map(([x, lo]) => `${this.X(x).toFixed(1)} ${this.Y(lo).toFixed(1)}`).join('L');
    d += 'L' + pts.slice().reverse().map(([x, , hi]) => `${this.X(x).toFixed(1)} ${this.Y(hi).toFixed(1)}`).join('L') + 'Z';
    const p = svg('path', { d, fill: o.fill ?? 'var(--ssu-acc3)', 'fill-opacity': o.opacity ?? .22, stroke: 'none' });
    this.layer.append(p); return p;
  }
  vline(x, o = {}) {
    const l = svg('line', { x1: this.X(x), x2: this.X(x), y1: this.o.pad.t,
      y2: this.o.h - this.o.pad.b, stroke: o.stroke ?? 'var(--ssu-acc)',
      'stroke-dasharray': o.dash ?? '4 3', 'stroke-width': 1.5 });
    this.layer.append(l); return l;
  }
  marker(x, y, o = {}) {
    const g = svg('g');
    g.append(svg('circle', { cx: this.X(x), cy: this.Y(y), r: 5,
      fill: 'var(--ssu-paper)', stroke: 'var(--ssu-acc)', 'stroke-width': 2 }));
    if (o.label) { const t = svg('text', { class: 'axis-label', x: this.X(x) + 9,
      y: this.Y(y) - 8 }); t.textContent = o.label; g.append(t); }
    this.layer.append(g); return g;
  }
  legend(items) {                              // [[label,'acc'|'acc2'|'acc3'|'base', dash?]]
    const g = svg('g');
    items.forEach(([lab, cls, dash], i) => {
      const y = this.o.pad.t + 14 + i * 16, x = this.o.pad.l + this.iw - 130;
      const ln = svg('line', { x1: x, x2: x + 22, y1: y, y2: y, class: 'series-' + cls, 'stroke-width': 2 });
      if (dash) ln.setAttribute('stroke-dasharray', dash);
      const t = svg('text', { class: 'axis-label', x: x + 28, y: y + 4 }); t.textContent = lab;
      g.append(ln, t);
    });
    this.layer.append(g); return g;
  }
}

/* ---------- 3D 회전 투영 (라이브러리 의존성 없음) ---------- */
/* Scene3D(host, {az,el,scale,desc}) — 드래그로 회전. .onRotate에 render 콜백을 연결함.
   실제 WebGL이 아니라 3D→2D 투영 + painter's algorithm(깊이순 그리기) 흉내임.
   분자의 실제 3D 구조(원자 좌표·결합 렌더링)를 정밀 재현하는 용도가 아니라
   산점도·표면·궤적처럼 "회전시켜 보면 이해가 쉬운" 데이터용임. */
class Scene3D {
  constructor(host, o = {}) {
    this.o = Object.assign({ w: 480, h: 420, az: 35, el: 20, scale: 60, desc: '3D 시점' }, o);
    this.az = this.o.az * Math.PI / 180;
    this.el = this.o.el * Math.PI / 180;
    this.cx = this.o.w / 2; this.cy = this.o.h / 2;
    this.svg = svg('svg', { viewBox: `0 0 ${this.o.w} ${this.o.h}`, role: 'img',
      'aria-label': this.o.desc, style: 'touch-action:none;cursor:grab;width:100%;height:auto' });
    host.innerHTML = ''; host.append(this.svg);
    this.layer = svg('g'); this.svg.append(this.layer);
    this._bindDrag();
    const hint = el('div', { style: 'font-size:.75rem;color:var(--ssu-mute);margin-top:.35rem' },
      '드래그해 회전할 수 있음');
    host.append(hint);
  }
  /* p = [x,y,z] → 화면 좌표. depth 는 정렬용(클수록 화면에 가까움) */
  project(p) {
    const ca = Math.cos(this.az), sa = Math.sin(this.az);
    const x1 = p[0] * ca - p[2] * sa, z1 = p[0] * sa + p[2] * ca, y1 = p[1];
    const ce = Math.cos(this.el), se = Math.sin(this.el);
    const y2 = y1 * ce - z1 * se, z2 = y1 * se + z1 * ce;
    const persp = 4.2 / (4.2 + z2 * 0.16);
    return { x: this.cx + x1 * this.o.scale * persp,
             y: this.cy - y2 * this.o.scale * persp, depth: -z2, scale: persp };
  }
  _bindDrag() {
    let dragging = false, lastX = 0, lastY = 0;
    const pt = e => { const r = this.svg.getBoundingClientRect();
      const t = e.touches ? e.touches[0] : e;
      return { x: t.clientX - r.left, y: t.clientY - r.top }; };
    const start = e => { dragging = true; const p = pt(e); lastX = p.x; lastY = p.y;
      this.svg.style.cursor = 'grabbing'; };
    const move = e => {
      if (!dragging) return;
      const p = pt(e);
      this.az += (p.x - lastX) * 0.012;
      this.el = clamp(this.el - (p.y - lastY) * 0.012, -1.45, 1.45);
      lastX = p.x; lastY = p.y;
      if (this.onRotate) this.onRotate();
      e.preventDefault && e.preventDefault();
    };
    const end = () => { dragging = false; this.svg.style.cursor = 'grab'; };
    this.svg.addEventListener('pointerdown', start);
    this.svg.addEventListener('pointermove', move);
    window.addEventListener('pointerup', end);
    this.svg.addEventListener('touchstart', start, { passive: true });
    this.svg.addEventListener('touchmove', move, { passive: false });
    window.addEventListener('touchend', end);
  }
  clear() { this.layer.innerHTML = ''; }
  /* 원점 기준 x/y/z 축을 그림. len = 축 길이(데이터 단위) */
  axes(len = 2, labels = ['x', 'y', 'z']) {
    const ends = [[len, 0, 0], [0, len, 0], [0, 0, len]];
    ends.forEach((p, i) => {
      const a = this.project([0, 0, 0]), b = this.project(p);
      this.layer.append(svg('line', { x1: a.x, y1: a.y, x2: b.x, y2: b.y,
        stroke: 'var(--ssu-rule)', 'stroke-width': 1.5 }));
      const t = svg('text', { class: 'axis-label', x: b.x, y: b.y - 4, 'text-anchor': 'middle' });
      t.textContent = labels[i]; this.layer.append(t);
    });
  }
  /* pts: [[x,y,z], ...] 또는 [{p:[x,y,z], fill, r, label}] */
  points(pts, o = {}) {
    const norm = pts.map(p => Array.isArray(p) ? { p } : p);
    const proj = norm.map(n => ({ ...n, s: this.project(n.p) }));
    proj.sort((a, b) => a.s.depth - b.s.depth);      // 먼 것부터 그려 가까운 점이 위에 오게 함
    proj.forEach(n => {
      const r = (n.r ?? o.r ?? 5) * n.s.scale;
      const c = svg('circle', { cx: n.s.x, cy: n.s.y, r,
        fill: n.fill ?? o.fill ?? 'var(--ssu-acc)', 'fill-opacity': o.opacity ?? 0.9 });
      this.layer.append(c);
    });
    return proj;
  }
  /* segs: [[[x1,y1,z1],[x2,y2,z2]], ...] — 와이어프레임 등 */
  lines(segs, o = {}) {
    const withDepth = segs.map(([a, b]) => {
      const A = this.project(a), B = this.project(b);
      return { A, B, depth: (A.depth + B.depth) / 2 };
    });
    withDepth.sort((x, y) => x.depth - y.depth);
    withDepth.forEach(({ A, B }) => this.layer.append(svg('line', {
      x1: A.x, y1: A.y, x2: B.x, y2: B.y, stroke: o.stroke ?? 'var(--ssu-acc2)',
      'stroke-width': o.width ?? 1.5 })));
  }
  /* z = f(x,y) 를 grid×grid 격자로 샘플링해 사각형 메쉬(와이어프레임)로 그림 */
  surface(f, { x: [x0, x1], y: [y0, y1], grid = 14, stroke = 'var(--ssu-acc3)' } = {}) {
    const quads = [];
    for (let i = 0; i < grid; i++) for (let j = 0; j < grid; j++) {
      const xa = x0 + (x1 - x0) * i / grid, xb = x0 + (x1 - x0) * (i + 1) / grid;
      const ya = y0 + (y1 - y0) * j / grid, yb = y0 + (y1 - y0) * (j + 1) / grid;
      const corners = [[xa, ya], [xb, ya], [xb, yb], [xa, yb]]
        .map(([x, y]) => this.project([x, f(x, y), y]));
      const depth = corners.reduce((s, c) => s + c.depth, 0) / 4;
      quads.push({ corners, depth });
    }
    quads.sort((a, b) => a.depth - b.depth);
    quads.forEach(({ corners }) => {
      const d = 'M' + corners.map(c => `${c.x.toFixed(1)} ${c.y.toFixed(1)}`).join('L') + 'Z';
      this.layer.append(svg('path', { d, fill: stroke, 'fill-opacity': 0.12,
        stroke, 'stroke-width': 0.75 }));
    });
  }
}

/* ---------- 히트맵 ---------- */
/* Heatmap(host, {rows,cols,rowLabels,colLabels,desc}) ; .draw(m, tooltipFn) */
class Heatmap {
  constructor(host, o) {
    this.o = Object.assign({ cell: 34, pad: 64, diverging: false, desc: '행렬' }, o);
    const w = this.o.pad + o.cols * this.o.cell, h = this.o.pad + o.rows * this.o.cell;
    this.svg = svg('svg', { viewBox: `0 0 ${w} ${h}`, role: 'img', 'aria-label': this.o.desc });
    host.innerHTML = ''; host.append(this.svg);
    this.tip = el('div', { class: 'readout' }); host.append(this.tip);
  }
  color(t) {                                   // t ∈ [0,1]
    if (this.o.diverging) {                    // acc(음) ↔ 흰색(0) ↔ acc3(양)
      const s = (t - .5) * 2;
      return s < 0 ? `rgba(0,88,124,${(-s).toFixed(3)})` : `rgba(100,204,201,${s.toFixed(3)})`;
    }
    return `rgba(0,88,124,${(0.08 + 0.9 * t).toFixed(3)})`;
  }
  draw(m, tooltip) {
    const { cell, pad } = this.o;
    this.svg.innerHTML = '';
    const flat = m.flat().filter(Number.isFinite);
    const lo = Math.min(...flat), hi = Math.max(...flat), span = (hi - lo) || 1;
    m.forEach((row, i) => row.forEach((v, j) => {
      const x = pad + j * cell, y = pad + i * cell;
      const r = svg('rect', { x, y, width: cell - 1, height: cell - 1,
        fill: this.color((v - lo) / span), stroke: 'var(--ssu-rule)', 'stroke-width': .5 });
      r.addEventListener('mouseenter', () => {
        this.tip.textContent = tooltip ? tooltip(i, j, v) : `[${i},${j}] = ${fmt(v, 2)}`;
      });
      this.svg.append(r);
      if (m.length <= 12 && row.length <= 12) {
        const t = svg('text', { x: x + cell / 2 - .5, y: y + cell / 2 + 4,
          'text-anchor': 'middle', class: 'axis-label' });
        t.textContent = Number.isInteger(v) ? v : fmt(v, 1);
        this.svg.append(t);
      }
    }));
    (this.o.colLabels || []).forEach((lab, j) => {
      const t = svg('text', { x: pad + j * cell + cell / 2, y: pad - 10,
        'text-anchor': 'middle', class: 'axis-label' }); t.textContent = lab; this.svg.append(t);
    });
    (this.o.rowLabels || []).forEach((lab, i) => {
      const t = svg('text', { x: pad - 10, y: pad + i * cell + cell / 2 + 4,
        'text-anchor': 'end', class: 'axis-label' }); t.textContent = lab; this.svg.append(t);
    });
  }
  highlight(cells) {                           // [[i,j]] — 역추적 경로 등
    const { cell, pad } = this.o;
    cells.forEach(([i, j]) => this.svg.append(svg('rect', {
      x: pad + j * cell, y: pad + i * cell, width: cell - 1, height: cell - 1,
      fill: 'none', stroke: 'var(--ssu-acc)', 'stroke-width': 2.5 })));
  }
}

/* ---------- 단계 실행기 ---------- */
/* StepPlayer(host, trace, renderFn) — 전 단계를 미리 계산한 배열을 받아 인덱스만 이동함 */
function StepPlayer(host, trace, renderFn, o = {}) {
  let i = 0, timer = null;
  const status = el('span', { class: 'val' });
  const set = k => { i = clamp(k, 0, trace.length - 1);
    status.textContent = `${i + 1} / ${trace.length}`; renderFn(trace[i], i); };
  const stop = () => { clearInterval(timer); timer = null; play.textContent = '자동재생'; };
  const prev = el('button', { type: 'button' }, '◀ 이전');
  const next = el('button', { type: 'button' }, '다음 ▶');
  const play = el('button', { type: 'button' }, '자동재생');
  const first = el('button', { type: 'button' }, '처음으로');
  prev.onclick = () => { stop(); set(i - 1); };
  next.onclick = () => { stop(); set(i + 1); };
  first.onclick = () => { stop(); set(0); };
  play.onclick = () => {
    if (timer) return stop();
    play.textContent = '정지';
    timer = setInterval(() => { if (i >= trace.length - 1) return stop(); set(i + 1); }, o.ms ?? 600);
  };
  host.append(prev, next, play, first, el('div', { class: 'ctl' },
    el('label', {}, el('span', {}, '단계'), status)));
  set(0);
  return { set, get index() { return i; } };
}

/* ---------- 수식 ---------- */
/* KaTeX 가 있으면 렌더, 없으면 원본 TeX 를 monospace 로 노출함. 노트가 오프라인에서도 읽혀야 함. */
function Tex(host, tex, display = true) {
  host.innerHTML = '';
  if (window.katex) {
    try { window.katex.render(tex, host, { displayMode: display, throwOnError: false }); return; }
    catch (e) { /* fallthrough */ }
  }
  host.append(el('span', { class: 'eq-fallback' }, tex));
}

/* ---------- 목차 스크롤 스파이 ---------- */
function initTOC() {
  if (typeof IntersectionObserver === 'undefined') return;
  const links = [...document.querySelectorAll('.toc a')];
  const map = new Map(links.map(a => [a.getAttribute('href').slice(1), a]));
  const obs = new IntersectionObserver(es => {
    es.forEach(e => { const a = map.get(e.target.id); if (!a) return;
      if (e.isIntersecting) { links.forEach(l => l.classList.remove('active')); a.classList.add('active'); } });
  }, { rootMargin: '-10% 0px -80% 0px' });
  document.querySelectorAll('main section[id]').forEach(s => obs.observe(s));
}
document.addEventListener('DOMContentLoaded', initTOC);
