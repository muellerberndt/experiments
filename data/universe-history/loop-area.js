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

// Level 202. Each counter below is in units of 1/54 of the launch charge.
// The inverse takes only the exterior readings, never the slider values.
const circuits = document.querySelector('[data-circuit-model]');
if (circuits) {
  const inputs = Array.from(circuits.querySelectorAll('input'));
  function receive(first, second, third) {
    const c = -first / 3;
    const a = second / 3 - 2 * c;
    const b = 4 * a - 3 * c - third;
    return [a, b, c];
  }
  function updateTurns() {
    const [a, b, c] = inputs.map(input => {
      input.labels[0].querySelector('output').textContent = input.value;
      return Number(input.value);
    });
    const readings = [-3 * c, 3 * a + 6 * c, 4 * a - b - 3 * c];
    circuits.querySelector('[data-outside]').textContent = readings.join(', ');
    circuits.querySelector('[data-decoded]').textContent = receive(...readings).join(', ');
  }
  inputs.forEach(input => input.addEventListener('input', updateTurns));
  updateTurns();
  circuits.hidden = false;
}
