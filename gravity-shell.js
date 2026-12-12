/* Constant positive sectional curvature, in units of the reference radius.
   The imposed deficit is an illustration of a saturated ceiling, never an
   estimate from a source. The plot integrates dV = A dr. */
(() => {
  const box = document.querySelector("[data-shell-survey]");
  if (!box) return;
  const find = selector => box.querySelector(selector);
  const choices = [...box.querySelectorAll("button[data-fixed]")];
  const slider = find("input");
  const percent = x => (100 * x).toFixed(2) + "%";
  const area = (k, r) => k ? (Math.sin(k*r)/k)**2 : r*r;
  const volume = (k, r) => k
    ? 3 * (2*k*r - Math.sin(2*k*r)) / (4*k**3)
    : r**3;

  function bisect(lo, hi, below) {
    for (let i = 0; i < 45; ++i) {
      const mid = (lo+hi)/2;
      if (below(mid)) lo = mid;
      else hi = mid;
    }
    return (lo+hi)/2;
  }

  const matched = k => k ? bisect(1, 1.25, r => volume(k,r) < 1) : 1;
  const X = r => 24 + r*342;
  const Y = a => 221 - 178*a;
  function curve(k, start, stop) {
    return Array.from({length: 81}, (_,i) => {
      const r = start+(stop-start)*i/80;
      return X(r).toFixed(3) + " " + Y(area(k,r)).toFixed(3);
    }).join(" L");
  }

  function show() {
    const deficit = Number(slider.value)/100;
    const fixed = choices.find(b => b.getAttribute("aria-pressed") === "true").dataset.fixed;
    const k = deficit ? bisect(0, 1.12, v => area(v,matched(v)) > 1-deficit) : 0;
    const end = fixed === "radius" ? 1 : matched(k);
    const V = volume(k,end), A = area(k,end);
    const short = 1-volume(k,1);
    find("[data-loss]").textContent = slider.value+"%";
    find("[data-area]").textContent = percent(A);
    find("[data-volume]").textContent = percent(V);
    find("[data-radius]").textContent = percent(end);
    find("[data-skin]").setAttribute("d", "M"+curve(k,0,end));
    find("[data-flat]").setAttribute("d", "M"+curve(0,0,1));
    find("[data-gap]").setAttribute("d", "M"+curve(0,0,1)+" L"+curve(k,1,0)+" Z");
    find("[data-tail]").setAttribute("d", "M366 221 L"+curve(k,1,end)+" L"+X(end)+" 221 Z");
    find("[data-edge]").setAttribute("d", "M"+X(end)+" "+Y(A)+" V221");
    const point = find("[data-point]");
    point.setAttribute("cx", X(end));
    point.setAttribute("cy", Y(A));
    const words = !deficit ? "Both surveys agree. No extra information is assigned to the interior."
      : fixed === "radius"
        ? "Stop at the old radius. The gold gap is the missing "+percent(short)+" of the original volume."
        : "Go "+percent(end-1)+" farther. The extra shell in green restores the missing volume. Its outer boundary has "+percent(1-A)+" less area.";
    find("[data-result]").textContent = words;
    find("svg desc").textContent = words;
  }
  slider.addEventListener("input", show);
  for (const button of choices) button.addEventListener("click", () => {
    choices.forEach(b => b.setAttribute("aria-pressed",String(b === button)));
    show();
  });
  box.hidden = false;
  show();
})();
