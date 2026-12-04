const widget = document.querySelector('[data-causal-view]');
if (widget) loadCausalView(widget).catch(() => {
  widget.querySelector('[data-view-message]').textContent = 'The diagrams below show both checked placements. Download the records to inspect the exact pairs.';
});

async function loadCausalView(root) {
  const response = await fetch('data/universe-history/causal-chart.json');
  if (!response.ok) throw Error('Causal record unavailable');
  const dataset = await response.json();
  const {events, direct_links: links, centre} = dataset;
  const order = events.map(() => new Set());
  for (const [from, to] of links) {
    order[to].add(from);
    order[from].forEach(i => order[to].add(i));
  }
  function checkedCount(withDepth) {
    let count = 0;
    events.forEach((a, i) => events.slice(i + 1).forEach((b, j) => {
      const [t, x, y, z] = b.point.map((n, k) => n - a.point[k]);
      const interval = t ** 2 - x ** 2 - y ** 2 - (withDepth ? z ** 2 : 0);
      const expected = order[i + j + 1].has(i);
      if (interval !== 0 && (t > 0 && interval > 0) === expected) count++;
    }));
    return count;
  }
  const planarCount = checkedCount(false);
  const raisedCount = checkedCount(true);
  if (events.length !== 19 || planarCount !== 171 || raisedCount !== 171) throw Error('The chart and order disagree');
  const stages = root.querySelector('[data-version]');
  const eventSelect = root.querySelector('select');
  const buttons = [...root.querySelectorAll('[data-placement]')];
  const owners = [...new Set(events.map(event => event.observer))].sort((a,b) => a-b);
  let raised = true;
  function observerLabel(observer) {
    return observer === centre ? 'Observer 0' : 'Observer ' + observer.toString().slice(-4);
  }
  function addChoices() {
    const version = Number(stages.value);
    const current = eventSelect.value;
    eventSelect.replaceChildren();
    events.forEach((event, index) => {
      if (event.version > version) return;
      const option = new Option(observerLabel(event.observer) + ' · record ' + event.version, index);
      eventSelect.add(option);
    });
    if (eventSelect.querySelector('[value="' + current + '"]')) eventSelect.value = current;
    else eventSelect.selectedIndex = eventSelect.length - 1;
  }
  function plot(canvas, points, selected, version) {
    const ctx = canvas.getContext('2d');
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.font = '13px system-ui';
    ctx.fillStyle = '#7899a0';
    ctx.fillText(canvas.dataset.plot === 'order' ? 'Local record number' : 'Assigned chart time', 14, 20);
    for (let row = 0; row <= 4; row++) {
      const y = 247 - row * 48;
      ctx.fillText(String(row), 16, y + 4);
      ctx.strokeStyle = '#214047';
      ctx.beginPath(); ctx.moveTo(33, y); ctx.lineTo(401, y); ctx.stroke();
    }
    for (const [a,b] of links) {
      if (events[b].version > version) continue;
      ctx.strokeStyle = b === selected ? '#4af1f2' : '#365f68';
      ctx.lineWidth = b === selected ? 2 : 1;
      ctx.beginPath(); ctx.moveTo(...points[a]); ctx.lineTo(...points[b]); ctx.stroke();
    }
    points.forEach(([x,y],i) => {
      if (events[i].version > version) return;
      ctx.beginPath(); ctx.arc(x, y, i === selected ? 7 : 4.5, 0, Math.PI * 2);
      ctx.fillStyle = events[i].observer === centre ? '#ffb547' : '#4af1f2';
      ctx.fill();
      if (i === selected) {
        ctx.strokeStyle = '#fff'; ctx.lineWidth = 1.5; ctx.stroke();
      }
    });
  }
  function draw() {
    const version = Number(stages.value);
    const selected = Number(eventSelect.value);
    const event = events[selected];
    const orderPoints = events.map(e => [63 + owners.indexOf(e.observer) * 40, 247 - e.version * 48]);
    const chartPoints = events.map(({point: [t,x,y,z]}) => [218 + x * .88 + y * .32 + (raised ? z * .62 : 0), 247 - t * .48 + y * .16 - (raised ? z * .36 : 0)]);
    plot(root.querySelector('[data-plot="order"]'), orderPoints, selected, version);
    plot(root.querySelector('[data-plot="chart"]'), chartPoints, selected, version);
    root.querySelector('[data-version-label]').textContent = version;
    root.querySelector('[data-count]').textContent = events.filter(e => e.version <= version).length + ' of 19 events shown';
    const parents = links.filter(([,to]) => to === selected).map(([from]) => {
      const parent = events[from];
      return observerLabel(parent.observer) + ', record ' + parent.version;
    });
    root.querySelector('[data-view-message]').textContent = observerLabel(event.observer) + ', record ' + event.version
      + (parents.length ? ' reads ' + parents.join(' and ') + '.' : ' starts this interval.');
    buttons.forEach(button => button.setAttribute('aria-pressed', (button.dataset.placement === 'raised') === raised));
  }
  stages.addEventListener('input', () => { addChoices(); draw(); });
  eventSelect.addEventListener('change', draw);
  buttons.forEach(button => button.addEventListener('click', () => { raised = button.dataset.placement === 'raised'; draw(); }));
  addChoices();
  draw();
  root.querySelectorAll('[data-view-ui]').forEach(element => { element.hidden = false; });
}
