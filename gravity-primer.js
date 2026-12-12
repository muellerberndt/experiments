(() => {
  const figure = document.querySelector("[data-primer]");
  if (!figure) return;

  const isEcho = figure.dataset.primer === "echo";
  const choices = [...figure.querySelectorAll("[data-choice]")];
  const replay = figure.querySelector("[data-play]");
  const next = figure.querySelector("[data-step]");
  const message = figure.querySelector(".gp-live");
  const motion = window.matchMedia("(prefers-reduced-motion: reduce)");
  let choice = choices.find(button => button.getAttribute("aria-pressed") === "true").dataset.choice;
  let position = -1;
  let timer;

  const echo = {
    instant: {home:"1.2", away:"0", events:[[0,"out","Observer 53 sends its mark."],[100,"out","Observer 249 recognizes the mark."],[100,"return","Observer 249 replies immediately."],[0,"return","The reply reaches 53. Its clock has advanced 1.2 radians."]]},
    turnaround: {home:"1.4", away:"0.2", events:[[0,"out","Observer 53 sends its mark."],[100,"out","Observer 249 recognizes the mark."],[100,"out","Observer 249 waits for 0.2 radians on its own clock."],[100,"return","Observer 249 replies."],[0,"return","The reply reaches 53 after 1.4 radians on its clock."]]},
    flight: {home:"1.4", away:"0", events:[[0,"out","Observer 53 sends its mark."],[100,"out","Observer 249 recognizes the mark."],[100,"return","Observer 249 replies immediately."],[50,"return","The returning signal pauses in transit."],[0,"return","The reply reaches 53 after 1.4 radians on its clock."]]}
  };
  const words = {
    a: ["+","-","+","-","+","-","+","-"],
    independent: ["+","+","-","-","+","+","-","-"],
    linked: ["+","-","+","-","+","+","-","-"]
  };
  function drawEcho(index) {
    const result = echo[choice];
    const last = result.events.length-1;
    const [x,leg,description] = result.events[Math.max(index,0)];
    const dot = figure.querySelector(".gp-dot");
    dot.style.left = x+"%";
    dot.dataset.leg = leg;
    const hands = figure.querySelectorAll(".gp-hand");
    hands[0].style.setProperty("--phase",(index===-1||index===last?result.home:0)+"rad");
    hands[1].style.setProperty("--phase",(index===-1||index===last||(choice==="turnaround"&&index>=2)?result.away:0)+"rad");
    figure.querySelector("[data-home]").textContent = result.home+" rad";
    figure.querySelector("[data-away]").textContent = result.away+" rad";
    message.textContent = index>=0 ? description : {
      instant:"On both source preparations the reply takes 1.2 radians on 53’s clock. Observer 249 answers immediately.",
      turnaround:"Observer 53 records 1.4 radians. Observer 249 records 0.2 radians between receiving the mark and answering.",
      flight:"Observer 53 records 1.4 radians. Observer 249 answers immediately, so the extra time is spent in transit."
    }[choice];
  }
  function drawPairs(index) {
    const b = words[choice], a = words.a, matches = b.filter((sign,i)=>sign===a[i]).length;
    const names = signs => signs.map(sign=>sign==="+"?"plus":"minus").join(" ");
    figure.querySelector(".gp-notebooks").setAttribute("aria-label","A: "+names(a)+". B: "+names(b)+". "+matches+" matching signs out of eight.");
    for (const [key,signs] of [["a",a],["b",b]]) {
      const chips = figure.querySelectorAll('[data-word="'+key+'"] .gp-chip');
      chips.forEach((chip,i)=>{
        chip.textContent = signs[i]==="+"?"+":"−";
        chip.dataset.sign = signs[i];
        chip.classList.toggle("is-current",i===index);
      });
    }
    figure.querySelector("[data-matches]").textContent = matches+" of 8";
    message.textContent = index>=0 ?
      "Pair "+(index+1)+" of 8: the two signs "+(a[index]===b[index]?"match.":"differ.") :
      (matches===4?"Four pairs match. Knowing A’s sign leaves the odds for B at one half.":"Six pairs match. Each observer still records four plus signs and four minus signs.");
  }
  const draw = isEcho ? drawEcho : drawPairs;
  const length = () => isEcho ? echo[choice].events.length : words.a.length;
  function stop() {
    window.clearInterval(timer);
    timer=undefined;
    replay.textContent = "Replay";
  }
  function advance() {
    position = (position+1)%length();
    draw(position);
  }
  for (const button of choices) button.addEventListener("click",()=>{
    stop();
    choice = button.dataset.choice;
    choices.forEach(item=>item.setAttribute("aria-pressed",String(button===item)));
    position = -1;
    draw(position);
  });
  replay.addEventListener("click",()=>{
    if (timer!==undefined) {stop();return;}
    if (motion.matches) {
      position=length()-1;
      draw(position);
      return;
    }
    position=-1;
    advance();
    replay.textContent="Pause";
    timer=window.setInterval(()=>{
      advance();
      if (position===length()-1) stop();
    },800);
  });
  next.addEventListener("click",()=>{stop();advance();});
  motion.addEventListener("change",stop);
  document.addEventListener("visibilitychange",()=>{if (document.hidden) stop();});
  figure.querySelector(".gp-settings").hidden=false;
  figure.querySelector(".gp-controls").hidden=false;
  draw(-1);
})();

const waveComparison = document.querySelector('[data-wave-comparison]');
if (waveComparison) {
  const controls = waveComparison.querySelector('.gp-wave-tools');
  controls.hidden = false;
  controls.addEventListener('click', event => {
    const button = event.target.closest('[data-power]');
    if (!button) return;
    const power = Number(button.dataset.power);
    for (const choice of controls.querySelectorAll('button')) choice.setAttribute('aria-pressed', String(choice === button));
    for (const row of waveComparison.querySelectorAll('tbody tr')) {
      const values = row.dataset.input.split(',').map(n => Number(n) ** power);
      const mean = values.reduce((sum, n) => sum + n, 0) / values.length;
      [...values, mean].forEach((value, i) => { row.cells[i + 1].textContent = value; });
    }
    waveComparison.querySelector('.gp-wave-verdict').textContent = power === 1
      ? 'Both sources average 1 energy unit. Squaring each trial before averaging gives 1 for steady light and 4 for intermittent light.'
      : 'Mean squared energy is 1 for steady light and 4 for intermittent light, in squared energy units.';
  });
}

(() => {
  const panel = document.querySelector("[data-orbits]");
  if (!panel) return;
  const menu = panel.querySelector(".gp-wave-tools");
  const buttons = [...menu.querySelectorAll("button")];
  const messages = [
    "Use the visible inventory alone, treated as a point mass at each outer ring.",
    "Give every bit to the signs. All three predictions fall below the readings.",
    "Pay for the location of each sign as well. Fewer signs fit and the effect shrinks."
  ];
  buttons.forEach((button, i) => button.addEventListener("click", () => {
    buttons.forEach(b => b.setAttribute("aria-pressed", String(b === button)));
    panel.querySelectorAll("[data-speeds]").forEach(cell => {
      cell.textContent = cell.dataset.speeds.split(" ")[i];
    });
    panel.querySelector("[role=status]").textContent = messages[i];
  }));
  menu.hidden = false;
})();

(() => {
  const panel = document.querySelector("[data-record-cost]");
  if (!panel) return;
  const menu = panel.querySelector(".gp-wave-tools");
  const buttons = [...menu.querySelectorAll("button")];
  const messages = [
    "The full record gives 0.1500 dex rotation error. Both light signals come out low.",
    "Paired pulse rates give 0.1504 dex rotation error. Light bends more strongly than with the full record.",
    "The door alone without pressure gives 0.279 dex rotation error. The three rings all move too fast.",
    "Visible matter alone gives 0.693 dex rotation error. All five predictions are low."
  ];
  buttons.forEach((button, i) => button.addEventListener("click", () => {
    buttons.forEach(b => b.setAttribute("aria-pressed", String(b === button)));
    panel.querySelectorAll("[data-result]").forEach(cell => {
      cell.textContent = cell.dataset.result.split(" ")[i];
    });
    panel.querySelector("[role=status]").textContent = messages[i];
  }));
  menu.hidden = false;
})();
