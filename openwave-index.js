const filter = document.querySelector('[data-bench-filter]');
if (filter) {
  const buttons = [...filter.querySelectorAll('button')];
  const rows = [...document.querySelectorAll('tr[data-grade]')];
  const groups = [...document.querySelectorAll('.openwave-tests')];
  function select(grade) {
    let count = 0;
    for (const row of rows) {
      row.hidden = grade !== 'all' && row.dataset.grade !== grade;
      if (!row.hidden) count++;
    }
    for (const table of groups) table.closest('section').hidden = !table.querySelector('tr[data-grade]:not([hidden])');
    buttons.forEach(button => button.setAttribute('aria-pressed', button.value === grade));
    filter.querySelector('output').textContent = count + (count === 1 ? ' test shown' : ' tests shown');
  }
  buttons.forEach(button => button.addEventListener('click', () => select(button.value)));
  window.addEventListener('hashchange', () => {
    const row = rows.find(item => '#' + item.id === location.hash);
    if (row?.hidden) { select('all'); row.scrollIntoView(); }
  });
  filter.hidden = false;
  select('all');
}
