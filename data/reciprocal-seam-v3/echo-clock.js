const echoClock = document.getElementById('echo-clock');
if (echoClock) {
  const delay = echoClock.querySelector('input');
  const control = echoClock.querySelector('.echo-adjust');
  const hold = echoClock.querySelector('[data-echo-hold]');
  function updateEcho() {
    const wait = Number(delay.value);
    hold.style.width = (wait * 10) + '%';
    hold.hidden = wait === 0;
    hold.textContent = wait === 1 ? '1' : 'Wait';
    echoClock.querySelector('[data-echo-return]').textContent = 8 + wait;
    control.querySelector('output').value = wait;
    echoClock.querySelector('.echo-result').textContent = wait === 0
      ? 'The reply is immediate. The clock counts 6 travel ticks. Divide by two to get 3 light-ticks to the wall.'
      : 'The clock counts ' + (6 + wait) + ' ticks, including ' + wait + ' spent waiting. Take away the wait and divide the 6 travel ticks by two. The wall is still 3 light-ticks away.';
  }
  delay.addEventListener('input', updateEcho);
  updateEcho();
  control.hidden = false;
}
