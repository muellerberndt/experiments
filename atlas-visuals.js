const motion = matchMedia('(prefers-reduced-motion: reduce)');
const palette = {gold:'#ffb547', blue:'#4af1f2', dim:'#87a9ae', grid:'#28444b'};

for (const figure of document.querySelectorAll('[data-orbit]')) {
  const canvas = figure.querySelector('canvas');
  const ctx = canvas.getContext('2d');
  const input = figure.querySelector('input');
  const play = figure.querySelector('[data-play]');
  const buttons = [...figure.querySelectorAll('[data-mass]')];
  let mass = 1;
  let angle = -.65;
  let playing = false;
  let lastFrame = 0;
  let request;
  function radius() { return Number(input.value); }
  function draw() {
    const r = radius();
    const x = 229;
    const y = 133;
    const orbit = 43 + r * 25;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.strokeStyle = palette.grid;
    for (let i = 1; i <= 4; i++) {
      ctx.beginPath();
      ctx.ellipse(x, y, 43 + i * 25, (43 + i * 25) * .66, 0, 0, Math.PI * 2);
      ctx.stroke();
    }
    ctx.strokeStyle = palette.blue;
    ctx.beginPath();
    ctx.ellipse(x, y, orbit, orbit * .66, 0, 0, Math.PI * 2);
    ctx.stroke();
    ctx.fillStyle = palette.gold;
    ctx.beginPath();
    ctx.arc(x, y, 10, 0, Math.PI * 2);
    ctx.fill();
    const starX = x + orbit * Math.cos(angle);
    const starY = y + orbit * .66 * Math.sin(angle);
    ctx.fillStyle = palette.blue;
    ctx.beginPath();
    ctx.arc(starX, starY, 6, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = palette.dim;
    ctx.font = '15px system-ui';
    ctx.fillText('Centre', x + 15, y + 7);
    ctx.fillText('Orbiting star', 26, 34);
    ctx.beginPath();
    ctx.moveTo(124, 29);
    ctx.lineTo(starX, starY);
    ctx.strokeStyle = palette.grid;
    ctx.stroke();
  }
  function update() {
    figure.querySelector('[data-radius]').textContent = radius() + ' ×';
    figure.querySelector('[data-acceleration]').textContent = (mass / radius() ** 2).toFixed(2) + ' ×';
    figure.querySelector('[data-speed]').textContent = Math.sqrt(mass / radius()).toFixed(2) + ' ×';
    buttons.forEach(button => button.setAttribute('aria-pressed', Number(button.dataset.mass) === mass));
    draw();
  }
  function animate(time) {
    if (!playing) return;
    if (lastFrame) angle += Math.min(time - lastFrame, 50) * .0027 * Math.sqrt(mass / radius() ** 3);
    lastFrame = time;
    draw();
    request = requestAnimationFrame(animate);
  }
  function pause() {
    playing = false;
    lastFrame = 0;
    cancelAnimationFrame(request);
    play.textContent = 'Play orbit';
  }
  play.addEventListener('click', () => {
    if (motion.matches) {
      angle += .6 * Math.sqrt(mass / radius() ** 3);
      draw();
    } else if (playing) pause();
    else {
      playing = true;
      play.textContent = 'Pause orbit';
      request = requestAnimationFrame(animate);
    }
  });
  motion.addEventListener('change', () => { pause(); play.textContent = motion.matches ? 'Advance orbit' : 'Play orbit'; });
  document.addEventListener('visibilitychange', () => { if (document.hidden) pause(); });
  if (motion.matches) play.textContent = 'Advance orbit';
  input.addEventListener('input', update);
  for (const button of buttons) button.addEventListener('click', () => { mass = Number(button.dataset.mass); update(); });
  figure.querySelector('.visual-controls').hidden = false;
  update();
}

for (const figure of document.querySelectorAll('[data-agreement]')) {
  const buttons = [...figure.querySelectorAll('[data-counts]')];
  const tiles = [...figure.querySelectorAll('.board-tile')];
  function update(button) {
    const counts = button.dataset.counts.split(',').map(Number);
    buttons.forEach(choice => choice.setAttribute('aria-pressed', choice === button));
    tiles.forEach((tile, i) => {
      tile.querySelector('[data-count]').textContent = counts[i];
      tile.querySelector('.board-dots').replaceChildren(
        ...Array.from({length: counts[i]}, () => document.createElement('i'))
      );
    });
    figure.querySelector('[data-match]').textContent = counts[0] + counts[3] + ' of 16';
    figure.querySelector('dd[data-entropy]').textContent = button.dataset.entropy;
  }
  buttons.forEach(button => button.addEventListener('click', () => update(button)));
  figure.querySelector('.visual-controls').hidden = false;
  update(buttons[0]);
}

for (const figure of document.querySelectorAll('[data-source-score]')) {
  const buttons = [...figure.querySelectorAll('[data-pair-share]')];
  const bars = [...figure.querySelectorAll('.ow-bars label')];
  for (const button of buttons) button.addEventListener('click', () => {
    const f = Number(button.dataset.pairShare);
    const scores = [f / 4 * Math.log((2 + f) / (2 - f)), f / 4 * Math.log(3)];
    buttons.forEach(choice => choice.setAttribute('aria-pressed', choice === button));
    bars.forEach((bar, i) => {
      bar.querySelector('meter').value = scores[i];
      bar.querySelector('b').textContent = scores[i].toFixed(4);
    });
  });
  figure.querySelector('.visual-controls').hidden = false;
}
