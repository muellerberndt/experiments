// The registered Level 2 chart has 160 face units. The measured single
// loop has weight one. Other slider settings are predictions by weight.
const panel = document.querySelector('#loop-area [data-loop-model]');
const slider = panel.querySelector('#loop-size');
const larger = panel.querySelector('[data-larger]');

function update() {
  const weight = Number(slider.value);
  const share = weight / 160;
  const loop = 1 - share;
  const predicted = 1 - share / (larger.checked ? 4 : 1);
  panel.querySelector('output').textContent =
    weight + '/160 (' + (share * 100).toFixed(3).replace(/\.?0+$/, '') + '%)';
  panel.querySelector('[data-loop-value]').textContent = loop.toFixed(6);
  panel.querySelector('[data-clock-value]').textContent = predicted.toFixed(6);
  panel.querySelector('[data-meaning]').textContent = larger.checked
    ? 'The clock prediction is higher by ' + (predicted - loop).toFixed(6) +
      '. The loop still measures the same fraction of the chart.'
    : 'The readings should agree if the calibrated chart covers exactly one horizon.';
}

slider.addEventListener('input', update);
larger.addEventListener('change', update);
update();
panel.hidden = false;
