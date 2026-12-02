(() => {
  'use strict';
  const reader = document.getElementById('history-reader');
  const level = document.getElementById('history-level');
  const slider = document.getElementById('history-window');
  const plot = document.getElementById('arrivals-chart');
  const number = new Intl.NumberFormat('en');
  let archive;

  function reading() {
    return archive[level.value];
  }

  function draw() {
    const series = reading().plot_bins;
    const selected = Number(slider.value);
    const current = series[selected];
    const [lo, hi, vacant, single, double] = current;
    const count = vacant + single + double;
    const interval = lo === hi ? `Version ${number.format(lo)}` : `Versions ${number.format(lo)}–${number.format(hi)}`;
    document.getElementById('window-reading').textContent = `${interval} · ${number.format(count)} origin reports · ${number.format(vacant)} vacant, ${number.format(single)} single, ${number.format(double)} double.`;
    slider.setAttribute('aria-valuetext', interval);
    const width = plot.clientWidth;
    const height = plot.clientHeight;
    const scale = window.devicePixelRatio || 1;
    plot.width = Math.round(width * scale);
    plot.height = Math.round(height * scale);
    const ctx = plot.getContext('2d');
    ctx.scale(scale, scale);
    const left = 50, right = width - 14, top = 28, bottom = height - 32;
    const last = reading().last_productive_version;
    const rates = series.map(([a,b,n0,n1,n2]) => (n0+n1+n2)/(b-a+1));
    const step = Math.pow(10, Math.floor(Math.log10(Math.max(...rates))));
    const ymax = Math.ceil(Math.max(...rates)/step)*step;
    const x = v => left + v/last*(right-left);
    const y = v => bottom - v/ymax*(bottom-top);
    ctx.font = '12px system-ui';
    ctx.fillStyle = '#b7d4d7';
    ctx.fillText('New origin reports per version (window mean)', 0, 14);
    ctx.textAlign = 'right';
    for (const tick of [0,ymax/2,ymax]) {
      ctx.strokeStyle = '#29414a';
      ctx.beginPath(); ctx.moveTo(left,y(tick)); ctx.lineTo(right,y(tick)); ctx.stroke();
      ctx.fillText(number.format(tick),left-5,y(tick)+4);
    }
    ctx.textAlign = 'center';
    ctx.fillText('0',left,bottom+16);
    ctx.fillText('Journal version',(left+right)/2,bottom+20);
    ctx.textAlign = 'right';ctx.fillText(number.format(last),right,bottom+16);
    ctx.beginPath();
    series.forEach(([a,b],i) => {
      const px=x((a+b)/2), py=y(rates[i]);
      if (i===0) ctx.moveTo(px,py); else ctx.lineTo(px,py);
    });
    ctx.strokeStyle='#4af1f2';ctx.lineWidth=2.5;ctx.stroke();
    const px=x((lo+hi)/2), py=y(rates[selected]);
    ctx.strokeStyle='#e8ab6a';ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(px,top);ctx.lineTo(px,bottom);ctx.stroke();
    ctx.beginPath();ctx.arc(px,py,4,0,2*Math.PI);ctx.fillStyle='#ffbc76';ctx.fill();
    plot.setAttribute('aria-label',`Level ${level.value}. ${interval}: ${number.format(count)} reports. Use the slider to read each window.`);
  }

  function selectHistory() {
    const rec=reading();
    slider.max=String(rec.plot_bins.length-1);
    slider.value=slider.max;
    document.getElementById('journal-link').href=rec.journal_url;
    const ending=rec.seal_version == null ? `Safe through version ${number.format(rec.last_productive_version)}.` : `Sealed at version ${number.format(rec.seal_version)}.`;
    document.getElementById('reader-summary').textContent=`${number.format(rec.origin_count_including_home)} distinct origins including home. ${ending} Peak intake was ${number.format(rec.peak_arrivals_per_version)} reports at version ${number.format(rec.first_peak_version)}.`;
    const milestones=rec.versions_reaching_25_50_75_percent_of_this_archive.map(v => number.format(v));
    document.getElementById('history-milestones').textContent=`25%, 50% and 75% of this archive had arrived by versions ${milestones.join(', ')}.`;
    const list=document.getElementById('own-contacts');
    list.replaceChildren();
    const material=rec.own_material;
    const names=['vacant','single','double'];
    document.getElementById('own-load-summary').textContent=material && Array.isArray(material.accepted_contacts)
      ? `This observer began ${names[material.initial_load]} and finished its material contacts ${names[material.terminal_load]}.`
      : 'The current summary contains the journal for this observer. Its material contacts have not been decoded here.';
    for (const event of material?.accepted_contacts || []) {
      const item=document.createElement('li');
      item.textContent=`At rank ${event.dependency_rank}, this observer read ${names[event.own_load]} and partner ${event.peer_offset} read ${names[event.peer_load]}. ${event.strict ? 'Both repaired to single.' : 'Both readings retained.'}`;
      list.append(item);
    }
    draw();
  }

  fetch('data/reciprocal-seam-v3-history-measurements.json').then(async response => {
    if (!response.ok) return;
    const data=await response.json();
    if (!Array.from(level.options).every(o => data.histories[o.value]?.plot_bins.length)) return;
    archive=data.histories;
    if (!plot.getContext('2d')) return;
    reader.hidden=false;
    selectHistory();
    document.getElementById('arrivals-fallback').hidden=true;
    level.addEventListener('change',selectHistory);
    slider.addEventListener('input',draw);
    new ResizeObserver(draw).observe(reader);
  }).catch(() => {reader.hidden=true;document.getElementById('arrivals-fallback').hidden=false;});
})();
