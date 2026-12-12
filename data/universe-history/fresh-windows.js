// Integrated weights on the flat expanding dust + constant vacuum branch.
// Only the first four entries go to predict(). The fifth is the control.
const panel = document.querySelector('#fresh-windows');
const source = panel.querySelector('select');
const change = panel.querySelector('input');
const records = {
  dust: [7, 19, 37, 61, 91],
  mixed: [2321, 4241, 8273, 16433, 32801],
  vacuum: [128, 256, 512, 1024, 2048]
};

function predict([a, b, c, d]) {
  const k = (d - c + b - a) / (2 * (c - b));
  return {rate: Math.acosh(k) / 3, fifth: d + 2 * k * (d - c) - (c - b)};
}

function render() {
  const row = records[source.value];
  const {rate, fifth} = predict(row.slice(0, 4));
  const seen = row[4] + Number(change.checked);
  const rows = panel.querySelectorAll('tbody tr');
  rows.forEach((r, j) => {
    const count = j === 4 ? seen : row[j];
    r.querySelector('td').textContent = count.toLocaleString('en-US');
    const meter = r.querySelector('meter');
    meter.max = seen;
    meter.value = count;
  });
  const text = source.value === 'dust'
    ? 'The counts grow, yet the vacuum rate is zero.'
    : 'The vacuum term gives a rate of ' + rate.toFixed(5) + ' per window.';
  panel.querySelector('[data-result]').textContent = text + ' The first four predict ' +
    fifth.toLocaleString('en-US') + ' for the fifth. ' +
    (seen === fifth ? 'The held reading agrees.' : 'The held reading is one higher, so the prediction fails.');
}
panel.addEventListener('change', render);
render();
panel.querySelector('[data-interactive]').hidden = false;
