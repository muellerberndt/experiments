(() => {
  const el = id => document.getElementById(id);
  const params = new URLSearchParams(location.search);
  const v4 = params.get('law') === 'v4';
  el('data-v4').hidden = !v4;
  el('data-v3').hidden = v4;
  if (!v4) return;
  el('show-v3').removeAttribute('aria-current');
  el('show-v4').setAttribute('aria-current','page');
  document.title = 'Reciprocal Seam v4 · Observer histories and simulation data';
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
    el('bins').replaceChildren();el('totals').textContent='';el('limit').textContent='';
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
      el('limit').textContent='Last certified tick · '+format(r.arrivals.length);
      show(tick);
    } catch {
      if(receiver.value===id) el('history-label').textContent='Could not verify this display. Use the journal and tick downloads below.';
    }
  }
  receiver.onchange=select;
  select();
  load('release').then(r=>{series=r;release(step);}).catch(()=>{el('release-label').textContent='Could not load release predictions. Use the release download below.';});
})();
