// Each frame is readable as ordinary HTML with scripting disabled.
for (const figure of document.querySelectorAll('.ow-steps')) {
  const frames = Array.from(figure.querySelectorAll(':scope > [data-step]'));
  if (frames.length < 2) continue;

  const controls = document.createElement('div');
  controls.className = 'ow-controls';
  const label = document.createElement('output');
  label.setAttribute('aria-live', 'polite');
  function button(title) {
    const element = document.createElement('button');
    element.type = 'button';
    element.textContent = title;
    controls.append(element);
    return element;
  }
  controls.append(label);
  const previous = button('Previous');
  const play = button('Play');
  const next = button('Next');
  frames[0].before(controls);
  figure.classList.add('is-stepped');

  let index = 0;
  let timer;
  function stop() {
    clearInterval(timer);
    timer = undefined;
    play.textContent = index === frames.length - 1 ? 'Replay' : 'Play';
  }
  function show(number) {
    index = number;
    frames.forEach((frame, i) => { frame.hidden = i !== index; });
    label.textContent = (index + 1) + ' / ' + frames.length + ' · ' + frames[index].dataset.step;
    previous.disabled = index === 0;
    next.disabled = index === frames.length - 1;
    if (next.disabled) stop();
  }
  previous.onclick = () => { show(index - 1); stop(); };
  next.onclick = () => { show(index + 1); stop(); };
  play.onclick = () => {
    if (timer) { stop(); return; }
    if (index === frames.length - 1) show(0);
    play.textContent = 'Pause';
    timer = setInterval(() => show(index + 1), 4000);
  };
  document.addEventListener('visibilitychange', () => { if (document.hidden) stop(); });
  show(0);
}

function revealLinkedEvidence() {
  if (!location.hash) return;
  let id;
  try { id = decodeURIComponent(location.hash.slice(1)); } catch { return; }
  const target = document.getElementById(id);
  if (!target) return;
  let revealed = false;
  for (let item = target; item; item = item.parentElement) {
    if (item instanceof HTMLDetailsElement && !item.open) {
      item.open = true;
      revealed = true;
    }
  }
  if (revealed) target.scrollIntoView();
}
window.addEventListener('hashchange', revealLinkedEvidence);
revealLinkedEvidence();

// The step player of the common explainer. Without scripts the three frames stay a numbered list.
for (const story of document.querySelectorAll('.ow-story')) {
  const frames = Array.from(story.querySelectorAll('.ow-frame'));
  if (frames.length < 2) continue;
  const quiet = window.matchMedia('(prefers-reduced-motion: reduce)');
  const bar = document.createElement('div');
  bar.className = 'ow-player';
  function button(text, name) {
    const element = document.createElement('button');
    element.type = 'button';
    element.textContent = text;
    if (name) element.setAttribute('aria-label', name);
    bar.append(element);
    return element;
  }
  const previous = button('Previous', 'Previous step');
  const play = button('Play the steps');
  const next = button('Next', 'Next step');
  const status = document.createElement('output');
  status.setAttribute('aria-live', 'polite');
  bar.append(status);
  story.prepend(bar);

  let index = -1;
  let timer;
  function stop() {
    clearInterval(timer);
    timer = undefined;
    play.textContent = index === frames.length - 1 ? 'Replay' : 'Play the steps';
  }
  function show(number, scroll) {
    index = number;
    story.classList.add('is-playing');
    frames.forEach((frame, i) => {
      frame.classList.remove('is-active');
      frame.removeAttribute('aria-current');
      if (i === index) {
        void frame.offsetWidth;
        frame.classList.add('is-active');
        frame.setAttribute('aria-current', 'step');
      }
    });
    const sentence = document.createElement('span');
    sentence.className = 'ow-sr';
    sentence.textContent = ' ' + frames[index].querySelector('p').textContent;
    status.replaceChildren('Step ' + (index + 1) + ' of ' + frames.length, sentence);
    previous.disabled = index <= 0;
    next.disabled = index >= frames.length - 1;
    if (scroll) frames[index].scrollIntoView({ block: 'nearest', behavior: quiet.matches ? 'auto' : 'smooth' });
    if (index === frames.length - 1 && timer) stop();
  }
  previous.onclick = () => { stop(); show(Math.max(index - 1, 0), true); };
  next.onclick = () => { stop(); show(Math.min(index + 1, frames.length - 1), true); };
  play.onclick = () => {
    if (timer) { stop(); return; }
    const start = index >= frames.length - 1 ? 0 : index + 1;
    timer = setInterval(() => show(index + 1, true), quiet.matches ? 7000 : 5500);
    play.textContent = 'Pause';
    show(start, true);
  };
  previous.disabled = true;
  document.addEventListener('visibilitychange', () => { if (document.hidden && timer) stop(); });
}

// Hover or focus a bar or column to read its exact value.
const marks = document.querySelectorAll('.ow-page [data-tip]');
if (marks.length) {
  const tip = document.createElement('div');
  tip.className = 'ow-tip';
  tip.setAttribute('role', 'tooltip');
  tip.hidden = true;
  document.body.append(tip);
  function place(x, y) {
    const gap = 12;
    let left = x + gap;
    let top = y - tip.offsetHeight - gap;
    if (left + tip.offsetWidth > window.innerWidth - 8) left = Math.max(8, x - tip.offsetWidth - gap);
    if (top < 8) top = y + gap;
    tip.style.left = left + 'px';
    tip.style.top = top + 'px';
  }
  function open(mark) {
    tip.textContent = mark.dataset.tip;
    tip.hidden = false;
  }
  for (const mark of marks) {
    mark.addEventListener('pointerenter', (event) => { open(mark); place(event.clientX, event.clientY); });
    mark.addEventListener('pointermove', (event) => place(event.clientX, event.clientY));
    mark.addEventListener('pointerleave', (event) => { if (event.pointerType !== 'touch') tip.hidden = true; });
    mark.addEventListener('focus', () => {
      open(mark);
      const box = mark.getBoundingClientRect();
      place(box.left + box.width / 2, box.top);
    });
    mark.addEventListener('blur', () => { tip.hidden = true; });
  }
  document.addEventListener('keydown', (event) => { if (event.key === 'Escape') tip.hidden = true; });
  window.addEventListener('scroll', () => { if (!tip.hidden && !document.activeElement?.dataset?.tip) tip.hidden = true; }, { passive: true });
}
