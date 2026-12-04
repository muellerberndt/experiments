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
  figure.querySelector('figcaption').after(controls);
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
