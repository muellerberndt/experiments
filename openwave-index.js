(() => {
  const filter = document.querySelector('[data-bench-filter]');
  if (!filter) return;

  const buttons = Array.from(filter.querySelectorAll('button'));
  const rows = Array.from(document.querySelectorAll('.openwave-tests tr[data-grade]'));
  const groups = Array.from(document.querySelectorAll('.benchmark-overview > section'));
  const navigation = document.querySelector('.openwave-sections');
  const feedback = filter.querySelector('[data-filter-status]');

  function select(grade, announce = true) {
    let visible = 0;
    for (const row of rows) {
      row.hidden = grade !== 'all' && !row.querySelector('.row-number .test-grade[data-grade="' + grade + '"]');
      if (!row.hidden) visible++;
    }
    for (const group of groups) {
      group.hidden = !group.querySelector('tr[data-grade]:not([hidden])');
    }
    for (const button of buttons) {
      button.setAttribute('aria-pressed', String(button.value === grade));
    }
    if (announce) {
      const standing = grade === 'all' ? 'all grades' : grade;
      feedback.textContent = visible + ' ' + (visible === 1 ? 'test' : 'tests') + ' shown, ' + standing + '.';
    }
  }

  function reveal(destination) {
    const target = document.getElementById(destination.slice(1));
    if (target && (target.hidden || target.closest('section[hidden]'))) {
      select('all');
      target.scrollIntoView();
    }
  }
  for (const button of buttons) {
    button.addEventListener('click', () => select(button.value));
  }
  navigation.addEventListener('click', event => {
    const link = event.target.closest('a[href^="#"]');
    if (link) reveal(link.hash);
  });
  window.addEventListener('hashchange', () => reveal(location.hash));
  filter.hidden = false;
  select('all', false);
})();
