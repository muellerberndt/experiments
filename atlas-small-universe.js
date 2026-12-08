// Figures for the complete small spheres of the Reciprocal Seam law
// (release 20261203-electric-seams-v1, registered seed 2026120113).
// The functions that draw SVG are pure. The static copies inside the pages were made with the
// same functions, so every figure reads the same with scripts off. Scripts add the controls.

// Sequential ramp for the tick on the chosen observer's own clock: tick 0 is the lightest step.
export const tickRamp = ['#83fbff', '#6ceff4', '#5de1e8', '#4dd4dc', '#3cc6d1', '#29b9c5', '#08acb9',
  '#039fac', '#0b919e', '#078491', '#037784', '#086a77', '#055d6a', '#02515d'];
const darkInk = 7; // steps from here on carry light text
const ink = tick => (tick >= darkInk ? '#e9ffff' : '#04161a');
const color = tick => tickRamp[Math.min(tick, tickRamp.length - 1)];

const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const unit = a => { const m = Math.hypot(a[0], a[1], a[2]); return [a[0] / m, a[1] / m, a[2] / m]; };
const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
const scale = (a, s) => [a[0] * s, a[1] * s, a[2] * s];
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const fmt = n => (Math.round(n * 10) / 10).toString();
const number = n => n.toLocaleString('en-US');

export function sphereModel(data) {
  const {vertices, faces, gateways} = data;
  const centroid = faces.map(f => unit(f.map(i => vertices[i]).reduce(add)));
  const adjacency = faces.map(() => []);
  const closed = [];
  for (const [a, b, enrolled] of gateways) {
    if (enrolled) { adjacency[a].push(b); adjacency[b].push(a); }
    else closed.push([a, b]);
  }
  return {vertices, faces, centroid, adjacency, closed, owners: faces.length};
}

// Journal normal form: after r recorded ticks an owner holds the home records within r enrolled gateways.
export function enrolledDistances(model, observer) {
  const distance = new Array(model.owners).fill(-1);
  distance[observer] = 0;
  const queue = [observer];
  for (let head = 0; head < queue.length; head++) {
    for (const next of model.adjacency[queue[head]]) {
      if (distance[next] < 0) { distance[next] = distance[queue[head]] + 1; queue.push(next); }
    }
  }
  return distance;
}

export function journalSummary(model, observer) {
  const distance = enrolledDistances(model, observer);
  const reached = distance.filter(d => d >= 0);
  const last = Math.max(...reached);
  const arriving = Array.from({length: last + 1}, (_, t) => reached.filter(d => d === t).length);
  return {distance, last, seal: last + 1, arriving, reached: reached.length};
}

// Draw the whole sphere as a disc around one observer. Distance from the centre is angular distance on
// the sphere; near the rim the scale is compressed so that the single face opposite the observer
// becomes a thin outer ring.
export function journalMap(model, observer, tick, {radius = 150} = {}) {
  const {distance, seal} = journalSummary(model, observer);
  const c = model.centroid[observer];
  const top = model.vertices[model.faces[observer][0]];
  const w = unit(sub(top, scale(c, dot(top, c))));
  const u = cross(w, c);
  const angle = p => Math.atan2(Math.hypot(...cross(p, c)), dot(p, c));
  let far = 0;
  model.centroid.forEach((q, f) => { if (angle(q) > angle(model.centroid[far])) far = f; });
  const bend = Math.min(...model.faces[far].map(i => angle(model.vertices[i])));
  const squeeze = 0.3;
  const k = radius / (bend + (Math.PI - bend) * squeeze);
  const project = p => {
    const t = angle(p);
    const r = k * (t <= bend ? t : bend + (t - bend) * squeeze);
    const x = dot(p, u), y = dot(p, w), m = Math.hypot(x, y) || 1;
    return [r * x / m, -r * y / m];
  };
  const arcs = new Map();
  const arc = (a, b) => {
    const key = a < b ? a + ',' + b : b + ',' + a;
    if (!arcs.has(key)) {
      const [i, j] = a < b ? [a, b] : [b, a];
      const split = (p, q, P, Q, depth) => {
        const m = unit(add(p, q)), M = project(m);
        if (depth > 9 || Math.hypot(M[0] - (P[0] + Q[0]) / 2, M[1] - (P[1] + Q[1]) / 2) < .3) return [];
        return [...split(p, m, P, M, depth + 1), M, ...split(m, q, M, Q, depth + 1)];
      };
      const p = model.vertices[i], q = model.vertices[j], P = project(p), Q = project(q);
      arcs.set(key, [P, ...split(p, q, P, Q, 0), Q].map(([x, y]) => fmt(x) + ' ' + fmt(y)));
    }
    const points = arcs.get(key);
    return a < b ? points : [...points].reverse();
  };
  const outline = f => {
    const [a, b, d] = model.faces[f];
    return 'M' + [...arc(a, b).slice(0, -1), ...arc(b, d).slice(0, -1), ...arc(d, a).slice(0, -1)].join('L') + 'Z';
  };
  const state = f => (distance[f] < 0 ? 'unreached' : distance[f] > tick ? 'future' : distance[f] === tick ? 'new' : 'known');
  const fill = f => (state(f) === 'future' || state(f) === 'unreached' ? 'none' : color(distance[f]));
  const tip = f => 'Observer ' + f + (distance[f] < 0 ? ' · never reached' : ' · ' + distance[f] + ' enrolled gateway' + (distance[f] === 1 ? '' : 's') + ' away · arrives at tick ' + distance[f]);
  const parts = [];
  parts.push(`<circle class="su-face su-far is-${state(far)}" r="${radius}" fill="${fill(far)}" data-face="${far}" data-tip="${tip(far)} (outer ring)"/>`);
  model.faces.forEach((_, f) => {
    if (f === far) return;
    parts.push(`<path class="su-face is-${state(f)}" d="${outline(f)}" fill="${fill(f)}" data-face="${f}" data-tip="${tip(f)}"/>`);
  });
  const cuts = model.closed.map(([a, b]) => {
    const shared = model.faces[a].filter(v => model.faces[b].includes(v));
    return 'M' + arc(shared[0], shared[1]).join('L');
  });
  parts.push(`<path class="su-cut" d="${cuts.join('')}"/>`);
  const front = model.faces.map((_, f) => f).filter(f => f !== far && f !== observer && distance[f] === tick);
  if (front.length) parts.push(`<path class="su-front" d="${front.map(outline).join('')}"/>`);
  model.faces.forEach((_, f) => {
    if (f === far || distance[f] < 0 || distance[f] > tick) return;
    const [x, y] = project(model.centroid[f]);
    parts.push(`<text x="${fmt(x)}" y="${fmt(y)}" dy=".35em" fill="${ink(distance[f])}">${distance[f]}</text>`);
  });
  parts.push(`<path class="su-self" d="${outline(observer)}"/>`);
  const known = distance.filter(d => d >= 0 && d <= tick).length;
  const label = `Map of all ${model.owners} observers around observer ${observer} at tick ${tick} of its own clock. `
    + `${known} home records are known. ` + (tick >= seal ? 'The journal has sealed.' : '');
  return {svg: `<svg class="su-map" viewBox="${-radius - 6} ${-radius - 6} ${2 * radius + 12} ${2 * radius + 12}" role="img" aria-label="${label}">${parts.join('')}</svg>`, seal, known};
}

export function journalTable(summary, owners) {
  let total = 0;
  const rows = summary.arriving.map((count, t) => {
    total += count;
    return `<tr><th scope="row">${t}</th><td>${t === 0 ? 'own home record' : number(count)}</td><td>${number(total)} of ${number(owners)}</td></tr>`;
  });
  rows.push(`<tr><th scope="row">${summary.seal}</th><td>none: seal</td><td>${number(total)} of ${number(owners)}</td></tr>`);
  return rows.join('');
}

// Illustration: three observers, nine records, one spacetime that fits them.
export const toyRecords = [
  {id: 'A0', who: 0, rank: 0, reads: []}, {id: 'B0', who: 1, rank: 0, reads: []}, {id: 'C0', who: 2, rank: 0, reads: []},
  {id: 'A1', who: 0, rank: 1, reads: ['B0']}, {id: 'B1', who: 1, rank: 1, reads: ['A0', 'C0']}, {id: 'C1', who: 2, rank: 1, reads: ['B0']},
  {id: 'A2', who: 0, rank: 2, reads: ['B1']}, {id: 'B2', who: 1, rank: 2, reads: ['A1', 'C1']}, {id: 'C2', who: 2, rank: 2, reads: ['B1']}
];
const byId = Object.fromEntries(toyRecords.map(r => [r.id, r]));
const direct = r => [...r.reads, ...(r.rank > 0 ? ['ABC'[r.who] + (r.rank - 1)] : [])];
export function toyPast(id) {
  const past = new Set(), stack = [id];
  while (stack.length) for (const p of direct(byId[stack.pop()])) if (!past.has(p)) { past.add(p); stack.push(p); }
  return past;
}
// Positions -1, 0, 1 and time (1 + 1/(2D)) rank with D = 2, as in the realization construction.
export const toyPlace = r => ({x: r.who - 1, t: 1.25 * r.rank});
export function toyCheck() {
  let pairs = 0;
  for (const e of toyRecords) for (const f of toyRecords) {
    if (e === f) continue;
    const a = toyPlace(e), b = toyPlace(f);
    if ((a.t - b.t > Math.abs(a.x - b.x)) !== toyPast(e.id).has(f.id)) throw Error('placement fails at ' + e.id + ', ' + f.id);
    pairs++;
  }
  return pairs / 2;
}

export function toyFigure(selected = 'A2', interactive = true) {
  const past = toyPast(selected);
  const role = id => (id === selected ? 'is-selected' : past.has(id) ? 'is-past' : 'is-other');
  const L = r => [52 + r.who * 88, 250 - r.rank * 92];
  const unitPx = 64;
  const R = r => { const p = toyPlace(r); return [140 + p.x * unitPx, 262 - p.t * unitPx]; };
  const lines = (pos) => toyRecords.flatMap(r => direct(r).map(id => {
    const [x1, y1] = pos(byId[id]), [x2, y2] = pos(r);
    const lit = (r.id === selected || past.has(r.id)) && (past.has(id));
    const own = byId[id].who === r.who;
    return `<line class="${own ? 'su-own' : 'su-read'}${lit ? ' is-lit' : ''}" x1="${fmt(x1)}" y1="${fmt(y1)}" x2="${fmt(x2)}" y2="${fmt(y2)}"/>`;
  })).join('');
  const dots = (pos, labelSide) => toyRecords.map(r => {
    const [x, y] = pos(r);
    const name = `Record ${r.id[1]} of observer ${r.id[0]}`;
    const reads = r.reads.length ? ', reads ' + r.reads.join(' and ') : '';
    const access = interactive ? ` tabindex="0" role="button" aria-pressed="${r.id === selected}" aria-label="${name}${reads}. Show its past."` : '';
    return `<g class="su-event ${role(r.id)}" data-event="${r.id}"${access}><circle cx="${fmt(x)}" cy="${fmt(y)}" r="9"/><text x="${fmt(x + labelSide)}" y="${fmt(y)}" dy=".35em">${r.id}</text></g>`;
  }).join('');
  const [sx, sy] = R(byId[selected]);
  const depth = 300 - sy;
  const left = `<svg class="su-toy" viewBox="0 0 280 300" role="group" aria-label="Journals of observers A, B and C. Lines join each record to the records it read.">`
    + `<text class="su-axis" x="8" y="18">Own record count</text>`
    + ['A', 'B', 'C'].map((n, i) => `<text class="su-col" x="${52 + i * 88}" y="292">${n}</text>`).join('')
    + [0, 1, 2].map(k => `<text class="su-tick" x="8" y="${250 - k * 92}" dy=".35em">${k}</text>`).join('')
    + lines(L) + dots(L, 15) + `</svg>`;
  const right = `<svg class="su-toy" viewBox="0 0 280 300" role="group" aria-label="The same nine records placed in a spacetime with one space direction drawn. The shaded wedge is the past light cone of the selected record.">`
    + `<defs><clipPath id="su-toy-clip"><rect x="14" y="0" width="256" height="276"/></clipPath></defs>`
    + `<polygon class="su-cone" clip-path="url(#su-toy-clip)" points="${fmt(sx)},${fmt(sy)} ${fmt(sx - depth)},${fmt(sy + depth)} ${fmt(sx + depth)},${fmt(sy + depth)}"/>`
    + `<line class="su-axisline" x1="14" y1="276" x2="270" y2="276"/>`
    + `<text class="su-axis" x="8" y="18">Time ↑</text><text class="su-axis" x="272" y="294" text-anchor="end">Space →</text>`
    + ['A', 'B', 'C'].map((n, i) => `<text class="su-col" x="${140 + (i - 1) * unitPx}" y="292">${n}</text>`).join('')
    + lines(R) + dots(R, 15) + `</svg>`;
  return {left, right, past};
}

// Page behaviour
function tooltips(root) {
  const tip = document.createElement('div');
  tip.className = 'su-tip';
  tip.hidden = true;
  document.body.append(tip);
  const show = (target, x, y) => {
    tip.textContent = target.dataset.tip;
    tip.hidden = false;
    const box = tip.getBoundingClientRect();
    tip.style.left = Math.min(window.innerWidth - box.width - 8, Math.max(8, x + 12)) + 'px';
    tip.style.top = Math.max(8, y - box.height - 12) + 'px';
  };
  root.addEventListener('pointermove', event => {
    const target = event.target.closest?.('[data-tip]');
    if (target && root.contains(target)) show(target, event.clientX, event.clientY);
    else tip.hidden = true;
  });
  root.addEventListener('pointerleave', () => { tip.hidden = true; });
  root.addEventListener('focusin', event => {
    const target = event.target.closest?.('[data-tip]');
    if (!target) return;
    const box = target.getBoundingClientRect();
    show(target, box.left + box.width / 2, box.top);
  });
  root.addEventListener('focusout', () => { tip.hidden = true; });
}

async function journalFigure(figure) {
  const response = await fetch(figure.dataset.suJournal);
  if (!response.ok) throw Error('Sphere data unavailable');
  const model = sphereModel(await response.json());
  const holder = figure.querySelector('[data-map]');
  const select = figure.querySelector('[data-observer]');
  const range = figure.querySelector('[data-tick]');
  const output = figure.querySelector('[data-tick-label]');
  const play = figure.querySelector('[data-play]');
  const status = figure.querySelector('[data-status]');
  const table = figure.querySelector('[data-table]');
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  for (let o = 0; o < model.owners; o++) select.add(new Option('Observer ' + o, o));
  let observer = Number(figure.dataset.startObserver || 0);
  let summary = journalSummary(model, observer);
  let timer = 0;
  select.value = observer;
  range.max = summary.seal;
  range.value = summary.seal;
  const draw = () => {
    const tick = Number(range.value);
    holder.innerHTML = journalMap(model, observer, tick).svg;
    output.textContent = tick;
    const known = summary.distance.filter(d => d >= 0 && d <= tick).length;
    status.textContent = tick === 0 ? `Tick 0: observer ${observer} holds its own home record.`
      : tick < summary.seal ? `Tick ${tick}: ${summary.arriving[tick]} home records arrive from ${tick} enrolled gateways away. Observer ${observer} knows ${known} of ${model.owners}.`
      : `Tick ${tick}: the comparison adds nothing and observer ${observer}'s journal seals with all ${known} home records. Its catalogue writes no further ticks.`;
  };
  const choose = o => {
    observer = o;
    summary = journalSummary(model, observer);
    select.value = o;
    range.max = summary.seal;
    if (Number(range.value) > summary.seal) range.value = summary.seal;
    table.innerHTML = journalTable(summary, model.owners);
    figure.querySelector('[data-table-observer]').textContent = o;
    draw();
  };
  const stop = () => { clearInterval(timer); timer = 0; play.textContent = motion.matches ? 'Next tick' : 'Play the clock'; play.setAttribute('aria-pressed', 'false'); };
  play.addEventListener('click', () => {
    if (motion.matches) { range.value = Number(range.value) >= summary.seal ? 0 : Number(range.value) + 1; draw(); return; }
    if (timer) { stop(); return; }
    if (Number(range.value) >= summary.seal) range.value = 0;
    draw();
    play.textContent = 'Pause';
    play.setAttribute('aria-pressed', 'true');
    timer = setInterval(() => {
      if (Number(range.value) >= summary.seal) { stop(); return; }
      range.value = Number(range.value) + 1;
      draw();
    }, 650);
  });
  range.addEventListener('input', () => { stop(); draw(); });
  select.addEventListener('change', () => { stop(); choose(Number(select.value)); });
  holder.addEventListener('click', event => {
    const face = event.target.closest?.('[data-face]');
    if (face) { stop(); choose(Number(face.dataset.face)); }
  });
  motion.addEventListener?.('change', stop);
  document.addEventListener('visibilitychange', () => { if (document.hidden) stop(); });
  stop();
  choose(observer);
  figure.querySelectorAll('[data-controls]').forEach(element => { element.hidden = false; });
  tooltips(holder);
}

function toyInteraction(figure) {
  const left = figure.querySelector('[data-toy-left]');
  const right = figure.querySelector('[data-toy-right]');
  const status = figure.querySelector('[data-toy-status]');
  const choose = (id, focus) => {
    const {left: l, right: r, past} = toyFigure(id);
    left.innerHTML = l;
    right.innerHTML = r;
    const list = [...past].sort();
    status.textContent = `Record ${id}: its past holds ${list.length ? list.join(', ') : 'no other record'}. `
      + `In the spacetime, exactly these records lie inside its past light cone.`;
    if (focus) figure.querySelector(`[data-toy-${focus}] [data-event="${id}"]`)?.focus();
  };
  figure.addEventListener('click', event => {
    const target = event.target.closest?.('[data-event]');
    if (target) choose(target.dataset.event, target.closest('[data-toy-left]') ? 'left' : 'right');
  });
  figure.addEventListener('keydown', event => {
    const target = event.target.closest?.('[data-event]');
    if (target && (event.key === 'Enter' || event.key === ' ')) {
      event.preventDefault();
      choose(target.dataset.event, target.closest('[data-toy-left]') ? 'left' : 'right');
    }
  });
  choose(figure.dataset.selected || 'A2');
}

function openTarget() {
  const id = decodeURIComponent(location.hash.slice(1));
  const target = id && document.getElementById(id);
  if (!target) return;
  let opened = false;
  for (let node = target; node; node = node.parentElement) {
    if (node.tagName === 'DETAILS' && !node.open) { node.open = true; opened = true; }
  }
  if (opened) target.scrollIntoView();
}

if (typeof document !== 'undefined') {
  const start = () => {
    document.querySelectorAll('[data-su-journal]').forEach(figure => journalFigure(figure).catch(() => {}));
    document.querySelectorAll('[data-su-toy]').forEach(toyInteraction);
    document.querySelectorAll('[data-su-tips]').forEach(tooltips);
    document.querySelectorAll('[data-js-hint]').forEach(hint => { hint.hidden = false; });
    openTarget();
    addEventListener('hashchange', openTarget);
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start, {once: true});
  else start();
}
