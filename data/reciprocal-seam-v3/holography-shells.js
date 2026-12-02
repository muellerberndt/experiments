(() => {
  // In the 80-cell first_receipts archive, each key below is a one-hop
  // supplier. Its two origins first reach the receiver through it at version 2.
  const suppliers = {
    7: [[4, [0, 8]], [5, [2, 21]], [6, [9, 20]]],
    64: [[46, [47, 49]], [67, [65, 66]]]
  };

  function svgElement(name, attributes, text) {
    const element = document.createElementNS('http://www.w3.org/2000/svg', name);
    for (const [key, value] of Object.entries(attributes)) {
      element.setAttribute(key, value);
    }
    if (text !== undefined) element.textContent = text;
    return element;
  }

  function position(radius, degrees) {
    const angle = degrees * Math.PI / 180;
    return {x: 200 + radius * Math.cos(angle), y: 150 + radius * Math.sin(angle)};
  }

  function draw(diagram, receiver, version) {
    const branches = suppliers[receiver];
    const home = {id: receiver, depth: 0, x: 200, y: 150};
    const origins = [home];
    for (const [index, [supplier, forwarded]] of branches.entries()) {
      const angle = branches.length === 2 ? index * 180 : index * 120 - 90;
      const peer = {id: supplier, parent: home, depth: 1, ...position(72, angle)};
      origins.push(peer);
      forwarded.forEach((id, offset) => {
        origins.push({id, parent: peer, depth: 2, ...position(127, angle - 20 + offset * 40)});
      });
    }

    const fragment = document.createDocumentFragment();
    for (const node of origins) {
      if (!node.parent) continue;
      const pending = node.depth > version;
      fragment.append(svgElement('line', {
        x1: node.parent.x, y1: node.parent.y, x2: node.x, y2: node.y,
        stroke: pending ? '#51717a' : '#4cabaf', 'stroke-width': 2,
        'stroke-dasharray': pending ? '5 5' : 'none'
      }));
    }
    for (const node of origins) {
      const pending = node.depth > version;
      const first = node.depth === version;
      const group = svgElement('g', {});
      const circle = {cx: node.x, cy: node.y, r: 15};
      group.append(svgElement('circle', {
        ...circle, stroke: pending ? '#718d93' : first ? '#ffba6b' : '#57d8dc',
        fill: pending ? '#071115' : first ? '#392716' : '#113437',
        'stroke-width': 2, 'stroke-dasharray': pending ? '3 4' : 'none'
      }));
      if (first) {
        group.append(svgElement('circle', {
          ...circle, r: 19, stroke: '#ffba6b', 'stroke-width': 1.4, fill: 'none'
        }));
      }
      if (!pending) {
        group.append(svgElement('text', {
          x: node.x, y: node.y + 5.5, fill: first ? '#ffdaa3' : '#c9fbfb',
          'font-size': 16, 'font-weight': 600, 'font-family': 'ui-monospace, monospace',
          'text-anchor': 'middle'
        }, String(node.id)));
      }
      fragment.append(group);
    }
    diagram.replaceChildren(fragment);
    const arrivals = origins.filter(node => node.depth === version).map(node => node.id).sort((a, b) => a - b);
    const total = origins.filter(node => node.depth <= version).length;
    const summary = version === 0
      ? `Observer ${receiver} starts with its own report. It holds 1 report.`
      : `Observer ${receiver} first receives reports from ${arrivals.join(', ')} at version ${version}. It holds ${total} reports.`;
    diagram.setAttribute('aria-label', `First-receipt diagram. ${summary}`);
    return summary;
  }

  function initialize() {
    const controls = document.getElementById('shell-controls');
    const diagram = document.getElementById('shell-diagram');
    const summary = document.getElementById('shell-summary');
    if (!controls || !diagram || !summary) return;

    const observerButtons = Array.from(controls.querySelectorAll('button[data-shell-observer]'));
    const versionButtons = Array.from(controls.querySelectorAll('button[data-shell-version]'));
    let receiver = 7;
    let version = 2;
    function update() {
      summary.textContent = draw(diagram, receiver, version);
      for (const button of observerButtons) {
        button.setAttribute('aria-pressed', String(Number(button.dataset.shellObserver) === receiver));
      }
      for (const button of versionButtons) {
        button.setAttribute('aria-pressed', String(Number(button.dataset.shellVersion) === version));
      }
    }
    for (const button of observerButtons) {
      button.addEventListener('click', () => {
        receiver = Number(button.dataset.shellObserver);
        update();
      });
    }
    for (const button of versionButtons) {
      button.addEventListener('click', () => {
        version = Number(button.dataset.shellVersion);
        update();
      });
    }
    update();
    controls.hidden = false;
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initialize, {once: true});
  } else {
    initialize();
  }
})();
