(() => {
  const el = id => document.getElementById(id);
  const params = new URLSearchParams(location.search);
  // The reciprocal seam (v5) is the default. v3 and v4 are earlier laws.
  const laws = ['v5', 'v4', 'v3'];
  const target = () => el(location.hash.slice(1));
  // Published v3 query links name runs that only the v3 table holds.
  const v3Run = () => ['level13', 'level15-patch', 'level202-r2582', 'level202-r3000', 'level202-r7904'].includes(params.get('run')) ? 'v3' : '';
  const linked = () => target()?.closest('#data-v3, #data-v4, #data-v5')?.id.slice(5) || v3Run() || 'v5';
  const choice = params.get('law') || linked();
  const law = laws.includes(choice) ? choice : 'v5';
  if (!params.has('law')) {
    window.addEventListener('hashchange', () => {
      if (linked() !== law) location.reload();
    });
  }
  for (const version of laws) {
    el('data-' + version).hidden = version !== law;
    const tab = el('show-' + version);
    if (version === law) tab.setAttribute('aria-current', 'page');
    else tab.removeAttribute('aria-current');
  }
  el('large-rows').hidden = law === 'v5';
  if (law === 'v5') {
    document.title = 'Reciprocal seam · Simulation data · Observer Patch Holography experiments';
    function openRun() {
      const anchor = target();
      const row = anchor ? anchor.closest('#v5-files tbody') : el('v5-' + params.get('run'));
      if (!row?.matches('#v5-files tbody')) return;
      row.querySelector('details').open = true;
      if (!anchor) row.scrollIntoView();
    }
    openRun();
    window.addEventListener('hashchange', openRun);
  }
  if (law === 'v3') document.title = 'Reciprocal Seam v3 · earlier law · Simulation data';
  if (law !== 'v4') return;
  document.title = 'Reciprocal Seam v4 · earlier law · Simulation data';
  const format = n => n.toLocaleString('en-US');
  const receiver = el('receiver');
  if (Array.from(receiver.options).some(o=>o.value===params.get('receiver'))) receiver.value = params.get('receiver');
  const colors = ['#4af1f2','#b9a0fd','#ffb547'];
  const cdn = 'https://dovybzrnzxfo1.cloudfront.net/local-replays/joined-law/20261213-v4-r13952-01/observations/journals/';
  const files = 'data/v4-13952/';
  const clamp = (n,h) => Math.max(0,Math.min(h,Math.round(Number(n)||0)));
  const sum = xs => xs.reduce((n,x)=>n+x,0);
  const cell = (row,tag,value) => {
    const c=document.createElement(tag);
    c.textContent=value;
    if(tag==='th') c.scope='row';
    row.append(c);
    return c;
  };
  const plot=el('history-plot');
  let hist, series, tick=Number(params.get('tick')??7905), step=Number(params.get('step')??3);
  function draw() {
    if(!hist) return;
    const width=Math.max(1,plot.clientWidth), h=160, ratio=devicePixelRatio||1;
    plot.width=width*ratio;plot.height=h*ratio;
    const ctx=plot.getContext('2d');
    ctx.scale(ratio,ratio);
    const span=hist.arrivals.length, factor=width/span;
    const height=(h-6)/hist.max;
    // Draw a mean per horizontal pixel. Numeric readings retain exact single ticks.
    for(let i=0;i<width;i++) {
      const a=Math.floor(i*span/width), b=Math.max(a+1,Math.floor((i+1)*span/width));
      let y=h;
      for(let j=0;j<3;j++) {
        let n=0;
        for(let k=a;k<b;k++) n+=hist.ports[k][j];
        const d=height*n/(b-a);
        y-=d;ctx.fillStyle=colors[j];ctx.fillRect(i,y,1,d);
      }
    }
    ctx.fillStyle='#fff';ctx.fillRect(Math.min(width-2,tick*factor),0,2,h);
  }
  function setControl(key, value, max) {
    for(const id of [key,key+'-slider']) {el(id).max=max;el(id).value=value;}
    el(key+'-back').disabled=value===0; el(key+'-next').disabled=value===max;
  }
  function show(n) {
    if(!hist) return;
    const end=hist.arrivals.length;
    tick=clamp(n,end);
    setControl('tick',tick,end);
    for(const b of document.querySelectorAll('[data-tick]')) b.setAttribute('aria-pressed',String(tick===(b.dataset.tick==='end'?end:Number(b.dataset.tick))));
    const values=tick?hist.arrivals[tick-1]:Array(9).fill(0);
    const total=[0,0,0];
    el('bins').replaceChildren();
    for(let j=0;j<5;j++) {
      const row=el('bins').insertRow();
      const name=cell(row,'th',j===4?'New':j===3?'Home':'Port '+j);
      if(j<3) name.style.color=colors[j];
      const counts=j===4?total:j===3?[0,1,2].map(x=>Number(!tick&&hist.home===x)):values.slice(3*j,3*j+3);
      counts.forEach((v,k)=>{if(j<4) total[k]+=v; cell(row,'td',format(v));});
      cell(row,'td',format(sum(counts)));
    }
    el('totals').textContent='Tick '+format(tick)+' · '+format(sum(total))+' new · '+format(hist.running[tick])+' homes heard so far';
    draw();
  }
  function release(n) {
    if(!series) return;
    step=clamp(n,series.length-1);
    setControl('step',step,series.length-1);
    const data=series[step];
    el('share-release').href='?law=v4&home='+triple.value+'&field='+field.value+'&step='+step+'#exchange';
    el('release-label').textContent='Comparison '+format(step)+' · probabilities on separate copies';
    el('contrast').replaceChildren();
    ['Negative at B','Odd sign on A–B'].forEach((name,i)=>{
      const row=el('contrast').insertRow();
      cell(row,'th',name);
      for(const k of [i,i+2]) cell(row,'td',(data[k]/1e6).toFixed(6));
    });
  }
  function controls(name, update) {
    const num=el(name);
    num.addEventListener('change',()=>update(num.value));
    num.addEventListener('keydown',e=>{if(e.key==='Enter') update(num.value);});
    el(name+'-slider').addEventListener('input',e=>update(e.target.value));
    el(name+'-back').onclick=()=>update(Number(num.value)-1);
    el(name+'-next').onclick=()=>update(Number(num.value)+1);
  }
  controls('tick',show);controls('step',release);
  el('step-start').onclick=()=>release(0);
  el('step-end').onclick=()=>release(series?.length-1);
  plot.onclick=e=>{if(hist) show(hist.arrivals.length*e.offsetX/plot.clientWidth);};
  for(const b of document.querySelectorAll('[data-tick]')) b.onclick=()=>show(b.dataset.tick==='end'?hist?.arrivals.length:b.dataset.tick);
  window.addEventListener('resize',draw);
  async function load(name) {
    const response=await fetch(files+name+'.json');
    if(!response.ok) throw Error(response.status);
    return response.json();
  }
  async function select() {
    const id=receiver.value;
    hist=null;
    el('history-label').textContent='Loading receiver '+id+'…';
    el('bins').replaceChildren();el('totals').textContent='';el('v4-limit').textContent='';
    plot.width=1;
    el('counts-file').href=cdn+id+'.tsv.gz'; el('journal-file').href=cdn+id+'.npz';
    try {
      const r=await load(id);
      if(receiver.value!==id) return;
      if(String(r.receiver)!==id||r.journal!==receiver.selectedOptions[0].dataset.sha) throw Error();
      r.ports=r.arrivals.map(a=>[0,3,6].map(j=>a[j]+a[j+1]+a[j+2]));
      r.running=[1]; r.max=0;
      for(const p of r.ports) { const n=sum(p); r.max=Math.max(n,r.max);r.running.push(r.running.at(-1)+n); }
      hist=r;
      el('history-label').textContent='Offset '+id+' · '+format(r.running.at(-1))+' homes. Mean new reports per pixel by port. Peak tick count '+format(r.max)+'.';
      el('v4-limit').textContent='Last certified tick · '+format(r.arrivals.length);
      show(tick);
    } catch {
      if(receiver.value===id) el('history-label').textContent='Could not verify this display. Use the journal and tick downloads below.';
    }
  }
  receiver.onchange=select;
  select();
  const triple=el('triple'), field=el('field');
  let request=0;
  function fail() {
    el('release-label').textContent='Could not load release predictions. Use the release download below.';
  }
  load('triples').then(examples=>{
    for(const ex of examples) triple.add(new Option(String(ex.owners[0]),String(ex.owners[0])));
    const requested=Number(params.get('home'));
    triple.value=String(examples.some(x=>x.owners[0]===requested)?requested:1358981654);
    field.value=params.get('field')==='-1'?'-1':'0';
    triple.disabled=field.disabled=false;
    async function choose() {
      const ticket=++request;
      series=null;
      el('contrast').replaceChildren();
      el('share-release').removeAttribute('href');
      el('release-label').textContent='Loading this group…';
      const ex=examples[triple.selectedIndex];
      const [a,h,b]=ex.owners;
      const order=ex.priority[0]<ex.priority[1]?'A–H then A–B':'A–B then A–H';
      const panel=ex.panels[field.selectedIndex];
      el('triple-info').textContent='A '+a+', H '+h+', B '+b+'. Observer 0 received their reports at ticks '+ex.arrival.map(x=>format(x[0])).join(' / ')+', respectively. Release order · '+order+'.';
      try {
        const r=await load(panel==='panel_00'?'release':panel);
        if(ticket!==request) return;
        if(r.length!==13953 || r[0].length!==4) throw Error();
        series=r;
        release(step);
      } catch {
        if(ticket===request) fail();
      }
    }
    triple.onchange=field.onchange=choose;
    return choose();
  }).catch(fail);
})();
