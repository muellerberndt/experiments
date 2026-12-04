// Every plotted point is a count of first reports in the selected receiver's journal.
async function openJournals() {
  const section = document.getElementById("journal-viewer");
  const data = await fetch("data/universe-history/arrivals.json");
  if (!data.ok) throw new Error("Journal counts unavailable");
  const { release, runs } = await data.json();
  if (release !== "20261203-electric-seams-v1") throw new Error("Journal release mismatch");
  const run = document.getElementById("journal-run");
  const number = document.getElementById("journal-version");
  const slider = document.getElementById("journal-range");
  const canvas = document.getElementById("journal-plot");
  const link = document.getElementById("journal-readings");
  const format = new Intl.NumberFormat("en");
  const plot = canvas.getContext("2d");
  let arrivals, cumulative, peak, final, selected;

  function draw() {
    const width = canvas.clientWidth;
    const height = canvas.clientHeight;
    if (!width || !height) return;
    const scale = window.devicePixelRatio || 1;
    canvas.width = Math.round(width * scale);
    canvas.height = Math.round(height * scale);
    plot.setTransform(scale, 0, 0, scale, 0, 0);
    const left = 52, top = 18, right = width - 14, bottom = height - 31;
    const x = version => left + version / final * (right - left);
    const y = value => bottom - value / peak * (bottom - top);
    plot.font = "12px system-ui, sans-serif";
    plot.textAlign = "right";
    for (const fraction of [0, 0.5, 1]) {
      const count = Math.round(peak * fraction);
      plot.fillStyle = "#a8c6cd";
      plot.fillText(format.format(count), left - 7, y(count) + 4);
      plot.strokeStyle = "#29424a";
      plot.beginPath();
      plot.moveTo(left, y(count));
      plot.lineTo(right, y(count));
      plot.stroke();
    }
    plot.strokeStyle = "#4af1f2";
    plot.lineWidth = 1.5;
    plot.beginPath();
    for (let k = 0; k <= final; k++) {
      if (k === 0) plot.moveTo(x(k), y(arrivals[k]));
      else plot.lineTo(x(k), y(arrivals[k]));
    }
    plot.stroke();
    plot.fillStyle = "#a8c6cd";
    plot.textAlign = "left";
    plot.fillText("0", left, bottom + 20);
    plot.textAlign = "center";
    plot.fillText("Journal version", (left + right) / 2, bottom + 20);
    plot.textAlign = "right";
    plot.fillText(format.format(final), right, bottom + 20);
    plot.strokeStyle = "#ffba6b";
    plot.setLineDash([3, 4]);
    plot.beginPath();
    plot.moveTo(x(selected), top);
    plot.lineTo(x(selected), bottom);
    plot.stroke();
    plot.setLineDash([]);
    plot.fillStyle = "#ffba6b";
    plot.beginPath();
    plot.arc(x(selected), y(arrivals[selected]), 4, 0, 2 * Math.PI);
    plot.fill();
  }

  function selectVersion(value) {
    selected = Math.min(Math.max(0, Math.trunc(value)), final);
    number.value = slider.value = selected;
    document.getElementById("arrivals-value").textContent = format.format(arrivals[selected]);
    document.getElementById("total-value").textContent = format.format(cumulative[selected]);
    const small = /^level[1-4]$/.test(run.value);
    const owner = small ? "/observers/0" : "";
    link.href = "https://ka7e2gruk9.execute-api.us-east-1.amazonaws.com/v3/" +
      run.value + owner + "/journal/" + selected + "?limit=3";
    draw();
  }

  function selectRun() {
    const closed = !run.value.includes("-");
    arrivals = closed ? [...runs[run.value], 0] : runs[run.value];
    final = arrivals.length - 1;
    cumulative = [];
    peak = 0;
    let total = 0;
    for (const count of arrivals) {
      total += count;
      cumulative.push(total);
      peak = Math.max(peak, count);
    }
    document.getElementById("journal-end").textContent = closed
      ? "The empty comparison at version " + format.format(final) + " seals this receiver’s journal."
      : "Version " + format.format(final + 1) + " can reach the buffer. The certified prefix ends one version earlier.";
    number.max = slider.max = final;
    selectVersion(final);
  }
  section.hidden = false;
  selectRun();
  run.addEventListener("change", selectRun);
  slider.addEventListener("input", () => selectVersion(slider.valueAsNumber));
  number.addEventListener("change", () => selectVersion(Number.isFinite(number.valueAsNumber) ? number.valueAsNumber : selected));
  new ResizeObserver(draw).observe(canvas);
}

const journal = document.getElementById("observer-history");
journal.addEventListener("toggle", function loadJournal() {
  if (!journal.open) return;
  journal.removeEventListener("toggle", loadJournal);
  openJournals().catch(() => {
    document.getElementById("journal-viewer").hidden = true;
    document.getElementById("journal-error").hidden = false;
  });
});

function revealLinkedDetails() {
  const target = document.getElementById(location.hash.slice(1));
  const disclosure = target?.closest("details");
  if (!disclosure || disclosure.open) return;
  disclosure.open = true;
  requestAnimationFrame(() => target.scrollIntoView());
}

window.addEventListener("hashchange", revealLinkedDetails);
document.querySelector(".study-nav").addEventListener("click", event => {
  const link = event.target.closest("a");
  if (link && link.hash === location.hash) revealLinkedDetails();
});
revealLinkedDetails();
