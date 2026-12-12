// Conditional flat dust + constant vacuum. Velocities are first derivatives
// scaled to ten Julian years of the telescope's own calibrated clock.
const panel = document.querySelector('#two-spectra');
const slider = panel.querySelector('input[type=range]');
const weight = panel.querySelector('input[type=checkbox]');
const scale = 2.99792458e10 * 315576000 / 3.0856775814913673e19;
const sensitivity = x => 1 - x * x / Math.sqrt(1 + 0.3153 * (x ** 3 - 1));
const k = sensitivity(1.934) / sensitivity(5);

function display(value) {
  return value.toFixed(4).replace('-', '−');
}

function renderSpectra() {
  const matter = Number(slider.value);
  panel.querySelector('output').textContent = (100 * matter).toFixed(2) + '%';
  const gain = weight.checked ? k : 1;
  function forecast(rate) {
    const v = x => scale * rate / Math.sqrt(1 - matter)
      * (1 - Math.sqrt(1 + matter * (x ** 3 - 1)) / x);
    return [v(1.934), v(5), v(1.934) - gain * v(5)];
  }
  const rows = [forecast(55.26744968982199), forecast(67.4 * Math.sqrt(1 - 0.3153))];
  panel.querySelectorAll('tbody tr').forEach((tr, i) => {
    tr.querySelectorAll('td').forEach((td, j) => {
      td.textContent = display(rows[j][i]);
    });
  });
  panel.querySelector('[data-comparison]').textContent = weight.checked ? 'A − 0.39755… × B' : 'A − B';
  panel.querySelector('[data-effect]').textContent = weight.checked
    ? 'The weighted ranges stay apart even when each model uses a different matter fraction.'
    : 'The simple difference cancels a shared instrument offset. Its ranges overlap when the matter fractions vary.';
}
panel.addEventListener('input', renderSpectra);
renderSpectra();
panel.querySelector('[data-calculator]').hidden = false;
