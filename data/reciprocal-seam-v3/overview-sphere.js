(() => {
  function initialize() {
    const image = document.getElementById('overview-globe');
    const controls = document.getElementById('globe-levels');
    const label = document.getElementById('globe-level');
    const count = document.getElementById('globe-count');
    if (!image || !controls || !label || !count) return;

    const base = image.src;
    const buttons = Array.from(controls.querySelectorAll('button[data-level]'));
    const number = new Intl.NumberFormat('en-US');
    let requested = 2;

    function select(level) {
      requested = level;
      const file = level === 2 ? 'overview-sphere.svg' : `overview-sphere-level-${level}.svg`;
      const url = new URL(file, base).href;
      if (image.src === url) return;

      const next = new Image();
      next.onload = () => {
        if (requested !== level) return;
        const cells = number.format(20 * 4 ** level);
        image.src = url;
        image.alt = `Level ${level} screen with ${cells} triangular observer cells. One amber face shares its three sides with three teal neighbors.`;
        label.textContent = `Level ${level}`;
        count.textContent = `${cells} observers`;
        for (const button of buttons) {
          button.setAttribute('aria-pressed', String(Number(button.dataset.level) === level));
        }
      };
      next.src = url;
    }

    for (const button of buttons) {
      const level = Number(button.dataset.level);
      if (!Number.isInteger(level) || level < 0 || level > 3) continue;
      button.setAttribute('aria-pressed', String(level === 2));
      button.addEventListener('click', () => select(level));
    }
    controls.hidden = false;
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initialize, { once: true });
  } else {
    initialize();
  }
})();
