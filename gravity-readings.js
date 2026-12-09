(() => {
  const root = document.querySelector(".reading-guide");
  if (!root) return;
  function openFieldNotes() {
    const anchor = document.getElementById(location.hash.slice(1));
    if (!anchor?.classList.contains("legacy-anchor")) return false;
    const notes = document.querySelector("[data-field-notes]").getAttribute("href");
    location.replace(notes + location.hash);
    return true;
  }
  if (openFieldNotes()) return;
  window.addEventListener("hashchange", openFieldNotes);

  const figure = root.querySelector(".lab");
  const choices = Array.from(figure.querySelectorAll("[data-choice]"));
  const replay = figure.querySelector("[data-replay]");
  const output = figure.querySelector("output");
  const dot = figure.querySelector("[data-moving]");
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  let selected = choices.find(button => button.getAttribute("aria-pressed") === "true").dataset.choice;
  let frame = 0;
  let startTime;
  const setPoint = (x,y) => { dot.setAttribute("cx",x); dot.setAttribute("cy",y); };

  function render(fraction) {
    if (figure.dataset.lab === "release") {
      const radius = Number(selected);
      const x = 66 + 112 * radius;
      const end = x - 64 / (radius * radius);
      figure.querySelector("[data-gain]").setAttribute("d", "M" + x + " 80H" + end);
      figure.querySelector("[data-tip]").setAttribute("points",
        [end - 2,80,end + 4,76,end + 4,84].join(" "));
      figure.querySelector("[data-start]").setAttribute("cx", x);
      setPoint(x - fraction * fraction * 40 / (radius * radius), 109);
      return;
    }
    const home = [62,58], far = [369,111], back = [62,164];
    const hasWait = selected !== "native";
    const elapsed = fraction * (hasWait ? 7 : 6);
    const first = Math.min(1, elapsed / 3);
    if (first < 1) {
      setPoint(home[0]+(far[0]-home[0])*first, home[1]+(far[1]-home[1])*first);
      return;
    }
    let returning;
    if (selected === "receiver") returning = Math.max(0, (elapsed-4)/3);
    else if (selected === "transit") {
      const t = elapsed-3;
      returning = t < 1.5 ? t/3 : t < 2.5 ? .5 : (t-1)/3;
    } else returning = (elapsed-3)/3;
    returning = Math.min(1, Math.max(0,returning));
    setPoint(far[0] + (back[0]-far[0])*returning, far[1] + (back[1]-far[1])*returning);
  }

  function select(value) {
    selected = value;
    cancelAnimationFrame(frame);
    choices.forEach(button => button.setAttribute("aria-pressed",String(button.dataset.choice === value)));
    if (figure.dataset.lab === "release") {
      const gains = {"1":"1", "2":"¼", "3":"⅑"};
      output.textContent = "At " + value + "r: " + gains[value] + " of the reference acceleration.";
    } else {
      const home = selected === "native" ? "1.2" : "1.4";
      const far = selected === "receiver" ? "0.2" : "0";
      output.textContent = "53 round trip: " + home + " rad · 249 turnaround: " + far + " rad";
      figure.querySelector("[data-delay]").textContent =
        {native:"Prompt reply",receiver:"Wait at 249",transit:"Hold on return"}[selected];
    }
    render(0);
  }

  function play() {
    cancelAnimationFrame(frame);
    startTime = undefined;
    if (reduceMotion.matches) { render(1); return; }
    function tick(now) {
      if (startTime === undefined) startTime = now;
      const fraction = Math.min(1, (now-startTime)/2100);
      render(fraction);
      if (fraction < 1) frame = requestAnimationFrame(tick);
    }
    frame = requestAnimationFrame(tick);
  }
  figure.querySelector(".controls").hidden = false;
  for (const button of choices) button.addEventListener("click",() => {select(button.dataset.choice);play();});
  replay.addEventListener("click",play);
  select(selected);
})();
