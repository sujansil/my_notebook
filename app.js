import {prepareDigit,infer,validateModel,stamp,drawSegment} from './model.js';

const main=document.querySelector('main');
const announcement=document.querySelector('#announcement');
let content,currentPath='',modelPromise,disposePage=()=>{},firstRender=true;
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const slug=s=>s.toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'');
const external=(url,label,cls='text-link')=>`<a class="${cls}" href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(label)}</a>`;
const projectLink=p=>`#/work/${encodeURIComponent(p.id)}`;
const noteLink=n=>`#/notebook/${encodeURIComponent(n.id)}`;
const showProjects=()=>content.projects.filter(p=>p.visible);
const title=t=>{document.title=t?`${t} — Sujan Kumar Sil`:'Sujan Kumar Sil — a working notebook'};

function illustration(type){
  const start='<svg viewBox="0 0 560 160" role="img"',end='</svg>';
  if(type==='network'){
    const input=[[241,30],[241,80],[241,130]],hidden=[[335,17],[335,59],[335,101],[335,143]],output=[[435,45],[435,115]];
    let lines='';for(const a of input)for(const b of hidden)lines+=`<path d="M${a[0]},${a[1]} L${b[0]},${b[1]}"/>`;for(const a of hidden)for(const b of output)lines+=`<path d="M${a[0]},${a[1]} L${b[0]},${b[1]}"/>`;
    return start+' aria-label="A handwritten seven, a sketch of network layers, and ten outputs"><g fill="none" stroke="currentColor" stroke-width="1.2"><path d="M12 15 139 13 141 139 11 141Z"/><path d="M43 45 111 39 67 116" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/><path d="M165 78 203 78"/>'+lines+input.concat(hidden,output).map(([x,y])=>`<circle cx="${x}" cy="${y}" r="9" fill="var(--paper)"/>`).join('')+'<path d="M464 78 495 78"/></g><text x="514" y="70" class="svg-red">0–9</text><text x="510" y="97" class="svg-meta">output</text><text x="265" y="156" class="svg-meta">784 · 32 · 10</text>'+end;
  }
  if(type==='deltax')return start+' aria-label="Three parts of a mathematics game: reveal, play, publish"><g fill="none" stroke="currentColor" stroke-width="1.2"><path d="M22 31 142 27 145 123 24 127Z"/><path d="M210 30 336 32 333 125 209 122Z"/><path d="M407 29 536 31 534 125 407 123Z"/><path d="M155 76C172 65 185 65 199 76M345 77C365 89 378 89 396 77" stroke="var(--red)"/><path d="M43 51 117 51M43 69 109 69M43 87 92 87"/><circle cx="246" cy="64" r="12"/><circle cx="294" cy="64" r="12"/><path d="M235 100 304 100M435 95V82H454V95M463 95V59H481V95M490 95V45H509V95"/></g><text x="38" y="153">reveal</text><text x="244" y="153">play</text><text x="436" y="153">publish</text>'+end;
  return '';
}

function row(p,index){
  return `<article class="project-row"><span class="entry-number" aria-hidden="true">${String(index+1).padStart(2,'0')}</span><div class="project-content"><div class="project-title-line"><h2><a href="${projectLink(p)}">${esc(p.title)}</a></h2><span class="project-category">${esc(p.category)}</span></div><p class="project-summary">${esc(p.summary)}</p><div class="project-visual">${illustration(p.illustration)}<p class="project-margin">${esc(p.margin)}</p></div><div class="project-bottom"><a class="text-link" href="${projectLink(p)}">Open project</a><span class="project-tech">${p.tags.map(esc).join(' / ')}</span></div></div></article>`;
}

function noteIndex(notes,full=false){
  return notes.map(n=>`<a class="note-index-item" href="${noteLink(n)}"><div><${full?'h2':'h3'}>${esc(n.title)}</${full?'h2':'h3'}><p>${esc(n.summary)}</p></div><span class="note-kind">${esc(n.category)}</span></a>`).join('');
}

function renderHome(){
  title();
  const selected=showProjects().filter(p=>p.featured);
  return `<h1 class="sr-only">Sujan Kumar Sil — work and notebook</h1><div class="spread"><aside class="margin-column"><div class="margin-inner"><p class="margin-tagline">${content.profile.tagline.map(t=>`<span>${esc(t)}</span>`).join('')}</p><p class="margin-intro">${esc(content.profile.intro)}</p><div class="category-list" aria-label="Browse projects"><a href="#/work?category=Learning">Learning</a><a href="#/work?category=Systems">Systems</a><a href="#/work?category=Web">Web projects</a><a href="#/work?category=Tools">Small tools</a></div><p class="margin-jot">Still figuring<br>things out.</p></div></aside><section class="collection" aria-label="Selected work"><div class="collection-top"><span>Selected work</span><a class="text-link" href="#/work">The full index</a></div>${selected.map(row).join('')}<div class="collection-end"><a class="text-link" href="#/work">View all work</a></div></section></div><section class="loose-pages" aria-labelledby="notebook-title"><div class="section-margin"><h2 id="notebook-title">From the notebook</h2><p>Things I learnt along<br>the way</p></div><div class="note-index">${noteIndex(content.notes)}</div></section><div class="home-afterword"><p>A place for things I've made, ideas I've tested, and questions worth coming back to.</p><a class="text-link" href="#/about">A little about me</a></div>`;
}

function renderWork(params){
  title('Work');
  const categories=['All','Learning','Systems','Web','Tools'];
  const wanted=params.get('category')||'All',selected=categories.includes(wanted)?wanted:'All';
  const projects=showProjects().filter(p=>selected==='All'||p.category===selected);
  return `<section class="page-intro"><p class="eyebrow">The work index</p><h1>Things made, large and small.</h1><p>A few bigger projects and a few learning experiments of mine. Each has a different question behind it.</p></section><div class="filter-bar" role="group" aria-label="Filter projects">${categories.map(c=>`<button data-filter="${c}" aria-pressed="${c===selected}">${c}</button>`).join('')}<span class="filter-count" aria-live="polite">${projects.length} ${projects.length===1?'entry':'entries'}</span></div><section aria-label="Projects">${projects.map(p=>{const i=showProjects().indexOf(p);return `<article class="archive-row"><span class="entry-number" aria-hidden="true">${String(i+1).padStart(2,'0')}</span><div><h2><a href="${projectLink(p)}">${esc(p.title)}</a></h2><p>${esc(p.summary)}</p><p class="project-tech">${p.tags.map(esc).join(' / ')}</p></div><div class="archive-meta">${esc(p.category)}<br><a class="text-link" href="${projectLink(p)}">Open notes</a></div></article>`}).join('')||'<p class="empty-state">Nothing on this page yet. Try another part of the index.</p>'}</section>`;
}

function sectionMarkup(sections,path){
  return sections.map((s,i)=>`<section class="article-section" id="section-${i}" aria-labelledby="section-heading-${i}"><h2 id="section-heading-${i}">${esc(s.title)}</h2>${(s.paragraphs||[]).map(p=>`<p>${esc(p)}</p>`).join('')}${s.facts?`<dl class="facts">${s.facts.map(([label,value])=>`<div class="fact"><dt>${esc(label)}</dt><dd>${esc(value)}</dd></div>`).join('')}</dl>`:''}</section>`).join('');
}

function toc(sections,path){return `<nav class="toc" aria-label="On this page">${sections.map((s,i)=>`<a href="#${path}?section=${i}">${esc(s.title)}</a>`).join('')}</nav>`}
function readingControl(){return '<button class="readability-toggle" id="reading-toggle" aria-pressed="false">Use a reading font for paragraphs</button>'}

function digitMarkup(){
  return `<section class="demo" aria-labelledby="demo-title"><h2 id="demo-title">Give it your handwriting.</h2><p class="demo-lead">Draw one digit, then ask the model what it sees.</p><div class="digit-layout"><div class="drawing-area"><canvas id="digit-canvas" width="336" height="336" tabindex="0" role="img" aria-label="Digit drawing canvas. Draw using a mouse, pen, or touch. You can also choose a sample below." aria-describedby="drawing-instructions"></canvas><div class="canvas-hint" id="canvas-hint" aria-hidden="true">a digit goes here</div><div class="draw-controls"><button id="clear-digit" type="button">Clear</button><button id="predict-digit" class="primary-control" type="button">Recognize</button></div><p class="small muted" id="drawing-instructions" style="margin-top:15px">Or try a sample: <button class="text-link" data-sample="3" aria-label="Draw sample digit three">3</button> / <button class="text-link" data-sample="7" aria-label="Draw sample digit seven">7</button></p></div><div><p class="prediction-heading">The model thinks it is…</p><p class="prediction-digit" id="prediction-digit" aria-hidden="true">—</p><p class="prediction-status" id="prediction-status" role="status" aria-live="polite">Waiting for your first pencil mark.</p><div id="probabilities" class="probabilities" aria-label="Model output probabilities"></div></div></div><p class="model-footnote">The actual trained checkpoint, running locally in your browser. Your drawing stays here. A model can be confidently wrong, too.</p></section>`;
}

function gradientMarkup(){
  return `<section class="gradient-demo" aria-label="Interactive gradient descent experiment"><svg id="gradient-chart" viewBox="0 0 760 340" role="img" aria-label="A quadratic loss with the steps taken by gradient descent"><defs><clipPath id="plot-clip"><rect x="50" y="15" width="680" height="275"/></clipPath></defs><g id="gradient-plot"></g></svg><div class="gradient-controls"><label for="step-size">Step size</label><input id="step-size" type="range" min="0.05" max="2.3" step="0.05" value="0.35" aria-describedby="gradient-description"><output id="step-value" for="step-size">0.35</output></div><p class="gradient-description" id="gradient-description" role="status" aria-live="polite"></p><p class="formula">L(x) = x² / 2 &nbsp;&nbsp; · &nbsp;&nbsp; x<sub>t+1</sub> = (1 − α)x<sub>t</sub></p></section>`;
}

function renderProject(id){
  const p=showProjects().find(p=>p.id===id);if(!p)return renderNotFound();
  title(p.title);const path=`/work/${p.id}`;
  const related=content.notes.filter(n=>n.related===p.id);
  return `<div class="inner-spread"><aside class="inner-margin"><div class="margin-inner"><a class="text-link red" href="#/work">Back to work</a>${toc(p.sections,path)}</div></aside><article class="article-wrap"><header class="article-header"><p class="eyebrow">${esc(p.category)} / Project notes</p><h1>${esc(p.title)}</h1><p class="article-deck">${esc(p.detailIntro)}</p><div class="article-links">${p.links.map(l=>external(l.url,l.label)).join('')}</div></header>${sectionMarkup(p.sections,path)}${p.demo==='recognizer'?digitMarkup():''}${related.length?`<div class="related-entry"><span>In the notebook</span><a class="text-link" href="${noteLink(related[0])}">${esc(related[0].title)}</a></div>`:''}<p class="source-footnote">Based on the project repositories. ${p.sources.map((url,i)=>external(url,p.sources.length>1?`Source ${i+1}`:'Read the project README')).join('')}</p>${readingControl()}</article></div>`;
}

function renderNotebook(){
  title('Notebook');
  return `<section class="page-intro"><p class="eyebrow">Loose pages</p><h1>Some questions need a page.</h1><p>Short explanations of ideas from my projects, where I follow a question a little further.</p></section><section class="notebook-index" aria-label="Notebook entries">${noteIndex(content.notes,true)}</section>`;
}

function renderNote(id){
  const n=content.notes.find(n=>n.id===id);if(!n)return renderNotFound();
  title(n.title);const path=`/notebook/${n.id}`,p=showProjects().find(p=>p.id===n.related);
  const sections=n.sections.map((s,i)=>sectionMarkup([s],path).replaceAll('section-0',`section-${i}`).replaceAll('section-heading-0',`section-heading-${i}`)+(n.kind==='gradient'&&i===1?gradientMarkup():''));
  return `<div class="inner-spread"><aside class="inner-margin"><div class="margin-inner"><a class="text-link red" href="#/notebook">Back to notebook</a>${toc(n.sections,path)}</div></aside><article class="article-wrap"><header class="article-header"><p class="eyebrow">${esc(n.category)} / A notebook page</p><h1>${esc(n.title)}</h1><p class="article-deck">${esc(n.summary)}</p></header>${sections.join('')}${p?`<div class="related-entry"><span>The related project</span><a class="text-link" href="${projectLink(p)}">${esc(p.title)}</a></div>`:''}<p class="source-footnote">My notes on this project, drafted with AI help. ${external(n.source,'Related source')}</p>${readingControl()}</article></div>`;
}

function renderAbout(){
  title('About');
  return `<div class="about-layout"><aside class="about-margin"><p>Understanding is<br>usually the point.</p></aside><article class="about-content"><p class="eyebrow">A little about me</p><h1>Hello. I'm Sujan.</h1>${content.profile.about.map(p=>`<p>${esc(p)}</p>`).join('')}<div class="article-links">${external(content.profile.github,'My GitHub')}<a class="text-link" href="#/work">Explore the work</a></div><section class="about-colophon" id="colophon"><h2>A note about this notebook</h2><p>${esc(content.profile.colophon)}</p><p>The paper, margins, and annotations carry through every page. Projects have room to grow; the notebook has room for things I'm still working out.</p></section>${readingControl()}</article></div>`;
}

function renderContact(){
  title('Contact');
  return `<section class="contact-page"><p class="eyebrow">Leave a page open.</p><h1>A question? An idea?<br>Something worth building?</h1><p>You can find my projects and follow what I'm working on through GitHub.</p>${external(content.profile.github,'Find me on GitHub')}<p class="contact-note">Interesting questions are always welcome.</p></section>`;
}

function renderNotFound(){title('Page not found');return '<section class="error-page"><p class="eyebrow">A loose page</p><h1>This page is missing.</h1><p>There is plenty more in the notebook.</p><a class="text-link" href="#/">Back to the index</a></section>'}

// Play the opening on a full homepage load, including refreshes.
function finishOpening() {
  document.documentElement.classList.remove('intro-pending', 'intro-opening');
}

function openNotebook(isHome) {
  const root = document.documentElement;
  const shouldAnimate = firstRender && isHome && root.classList.contains('intro-pending');
  finishOpening();
  if (shouldAnimate && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
    root.classList.add('intro-opening');
    setTimeout(finishOpening, 1250);
  }
}

function setupTheme() {
  const root = document.documentElement;
  const button = document.querySelector('#theme-toggle');
  const themeColour = document.querySelector('meta[name="theme-color"]');
  function updateButton() {
    const night = root.dataset.theme === 'night';
    button.setAttribute('aria-pressed', String(night));
    themeColour.content = night ? '#282923' : '#f7f0d9';
  }
  function applyTheme() {
    root.dataset.theme = root.dataset.theme === 'night' ? 'day' : 'night';
    try { localStorage.setItem('notebook-theme', root.dataset.theme); } catch {}
    updateButton();
    document.dispatchEvent(new Event('notebook-theme-change'));
  }

  button.addEventListener('click', () => {
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) {
      applyTheme();
      return;
    }
    // Crossfade the two paper palettes, including the grain and illustrations.
    if (typeof document.startViewTransition === 'function') {
      document.startViewTransition(applyTheme);
      return;
    }
    applyTheme();
    // A small fade provides a fallback in browsers without View Transitions.
    document.body.animate?.(
      [{opacity: 0.8}, {opacity: 1}],
      {duration: 350, easing: 'ease-out'}
    );
  });
  updateButton();
}

function route(){
  if(location.hash&&!location.hash.startsWith('#/'))return;
  const raw=location.hash.slice(1)||'/',[path,query='']=raw.split('?'),params=new URLSearchParams(query);
  if(path===currentPath&&params.has('section')){jumpToSection(params.get('section'));return}
  disposePage();disposePage=()=>{};currentPath=path;
  const parts=path.split('/').filter(Boolean);
  document.body.classList.toggle('is-inner',parts.length>0);
  document.querySelectorAll('[data-nav]').forEach(a=>{if(a.dataset.nav===parts[0])a.setAttribute('aria-current','page');else a.removeAttribute('aria-current')});
  if(!parts.length)main.innerHTML=renderHome();
  else if(parts[0]==='work'&&parts.length===1)main.innerHTML=renderWork(params);
  else if(parts[0]==='work'&&parts.length===2)main.innerHTML=renderProject(parts[1]);
  else if(parts[0]==='notebook'&&parts.length===1)main.innerHTML=renderNotebook();
  else if(parts[0]==='notebook'&&parts.length===2)main.innerHTML=renderNote(parts[1]);
  else if(parts[0]==='about'&&parts.length===1)main.innerHTML=renderAbout();
  else if(parts[0]==='contact'&&parts.length===1)main.innerHTML=renderContact();
  else main.innerHTML=renderNotFound();
  openNotebook(!parts.length);
  if(document.querySelector('#digit-canvas'))disposePage=setupDigitDemo();
  if(document.querySelector('#step-size'))setupGradient();
  const toggle=document.querySelector('#reading-toggle');
  if(toggle){updateReadingToggle(toggle);toggle.addEventListener('click',()=>{document.body.classList.toggle('reading-font');updateReadingToggle(toggle);try{localStorage.setItem('notebook-reading-font',document.body.classList.contains('reading-font')?'true':'false')}catch{}})}
  window.scrollTo({top:0,behavior:'instant'});
  if(params.has('section'))requestAnimationFrame(()=>jumpToSection(params.get('section')));
  if(!firstRender)main.focus({preventScroll:true});
  firstRender=false;announcement.textContent=document.title;
}

function jumpToSection(section){const id=section==='colophon'?'colophon':`section-${section}`;document.getElementById(id)?.scrollIntoView({block:'start',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'})}
function updateReadingToggle(button){const enabled=document.body.classList.contains('reading-font');button.setAttribute('aria-pressed',String(enabled));button.textContent=enabled?'Use handwriting for paragraphs':'Use a reading font for paragraphs'}

function setupGradient(){
  const slider=document.querySelector('#step-size'),plot=document.querySelector('#gradient-plot');
  function update(){
    const alpha=Number(slider.value);document.querySelector('#step-value').textContent=alpha.toFixed(2);
    slider.setAttribute('aria-valuetext',`Learning rate ${alpha.toFixed(2)}`);
    const sx=x=>390+x*95,sy=y=>288-y*37;
    let curve='';for(let x=-3.5;x<=3.51;x+=.05)curve+=`${curve?'L':'M'}${sx(x).toFixed(1)},${sy(x*x/2).toFixed(1)} `;
    let x=2.5;const points=[];let leaves=false;
    for(let i=0;i<=10;i++){if(Math.abs(x)>3.6){leaves=true;break}points.push([sx(x),sy(x*x/2)]);x*=(1-alpha)}
    const line=points.map(p=>p.join(',')).join(' ');
    plot.innerHTML=`<path d="M50 288H730M390 15V294" stroke="var(--rule)" fill="none"/><g clip-path="url(#plot-clip)"><path d="${curve}" stroke="var(--ink)" stroke-width="1.6" fill="none"/><polyline points="${line}" fill="none" stroke="var(--red)" stroke-width="1.5"/>${points.map((p,i)=>`<circle cx="${p[0]}" cy="${p[1]}" r="${i===0?5:3.5}" fill="var(--red)"/>`).join('')}</g><text x="718" y="316">x</text><text x="404" y="29">L(x)</text><text x="399" y="313">0</text><text x="581" y="313">2</text><text x="190" y="313">−2</text><text x="${Math.min(680,points[0][0]+12)}" y="${points[0][1]+8}">start</text>`;
    let message=alpha<1?'Each step gets closer without crossing the minimum.':alpha===1?'For this exact quadratic, one step reaches the minimum.':alpha<2?'It crosses the minimum, but the jumps shrink.':alpha===2?'It keeps bouncing. The distance from the minimum stays the same.':'The jumps grow. This step size is too large for this loss.';
    if(leaves)message+=' The next steps leave this view.';
    document.querySelector('#gradient-description').textContent=message;
  }
  slider.addEventListener('input',update);update();
}

function loadModel(){
  if(!modelPromise)modelPromise=fetch('assets/digit-model.json').then(r=>{if(!r.ok)throw new Error('Model download failed');return r.json()}).then(validateModel).catch(e=>{modelPromise=undefined;throw e});
  return modelPromise;
}

function setupDigitDemo(){
  const canvas=document.querySelector('#digit-canvas'),ctx=canvas.getContext('2d'),hint=document.querySelector('#canvas-hint');
  const result=document.querySelector('#prediction-digit'),status=document.querySelector('#prediction-status'),prob=document.querySelector('#probabilities'),predictButton=document.querySelector('#predict-digit');
  const ink=new Uint8Array(112*112);let drawing=false,last=null,active=true,revision=0;
  function paint(){
    const colours = getComputedStyle(document.documentElement);
    ctx.fillStyle = colours.getPropertyValue('--paper-light').trim();
    ctx.fillRect(0,0,336,336);
    ctx.fillStyle = colours.getPropertyValue('--ink').trim();
    for(let i=0;i<ink.length;i++)if(ink[i])ctx.fillRect((i%112)*3,Math.floor(i/112)*3,3,3);
    hint.hidden=ink.some(v=>v>0)
  }
  document.addEventListener('notebook-theme-change', paint);
  function invalidate(){revision++;result.textContent='—';prob.innerHTML='';status.textContent='Ready when you are. Choose Recognize.'}
  function point(e){const rect=canvas.getBoundingClientRect();return [Math.max(0,Math.min(111,(e.clientX-rect.left)*112/rect.width)),Math.max(0,Math.min(111,(e.clientY-rect.top)*112/rect.height))]}
  function move(e){if(!drawing)return;e.preventDefault();const p=point(e);if(last)drawSegment(ink,last,p);else stamp(ink,...p);last=p;paint()}
  canvas.addEventListener('pointerdown',e=>{if(e.button!==0&&e.pointerType==='mouse')return;drawing=true;last=null;canvas.setPointerCapture(e.pointerId);invalidate();move(e)});
  canvas.addEventListener('pointermove',move);
  const end=()=>{drawing=false;last=null};canvas.addEventListener('pointerup',end);canvas.addEventListener('pointercancel',end);canvas.addEventListener('lostpointercapture',end);
  document.querySelector('#clear-digit').addEventListener('click',()=>{ink.fill(0);end();revision++;result.textContent='—';status.textContent='Waiting for your first pencil mark.';prob.innerHTML='';paint()});
  document.querySelectorAll('[data-sample]').forEach(button=>button.addEventListener('click',()=>{
    ink.fill(0);end();const digit=button.dataset.sample;
    const points=digit==='7'?[[27,25],[40,24],[58,24],[82,23],[72,39],[60,57],[50,75],[43,91]]:[[29,28],[43,22],[61,24],[77,32],[74,43],[59,53],[45,54],[62,54],[78,66],[77,80],[63,90],[46,90],[31,81]];
    stamp(ink,...points[0]);for(let i=1;i<points.length;i++)drawSegment(ink,points[i-1],points[i]);invalidate();paint();status.textContent=`Sample ${digit} is on the page. Choose Recognize.`;
  }));
  predictButton.addEventListener('click',async()=>{
    const x=prepareDigit(ink);if(!x){status.textContent='Draw a digit first, or choose a sample below the canvas.';return}
    const snapshot=revision;predictButton.disabled=true;predictButton.textContent='Reading…';status.textContent='Loading the trained model…';
    try{
      const model=await loadModel();if(!active||snapshot!==revision)return;
      const answer=infer(x,model);result.textContent=String(answer.prediction);
      status.textContent=`Prediction: ${answer.prediction}. Output probability: ${(answer.probabilities[answer.prediction]*100).toFixed(1)}%.`;
      prob.innerHTML=answer.probabilities.map((p,i)=>`<div class="prob-row" aria-label="Digit ${i}: ${(p*100).toFixed(1)} percent"><span>${i}</span><div class="prob-track" aria-hidden="true"><div class="prob-fill" style="width:${(p*100).toFixed(3)}%"></div></div><span class="prob-value">${(p*100).toFixed(1)}%</span></div>`).join('');
    }catch{if(active&&snapshot===revision)status.textContent='The model could not load. Choose Recognize to try again, or open the source code above.'}
    finally{if(active){predictButton.disabled=false;predictButton.textContent='Recognize'}}
  });
  paint();return()=>{active=false;document.removeEventListener('notebook-theme-change',paint)};
}

main.addEventListener('click',e=>{const button=e.target.closest('[data-filter]');if(button){const category=button.dataset.filter;location.hash=category==='All'?'/work':`/work?category=${encodeURIComponent(category)}`}});
document.querySelector('.skip-link').addEventListener('click',e=>{e.preventDefault();main.focus();main.scrollIntoView()});
try{if(localStorage.getItem('notebook-reading-font')==='true')document.body.classList.add('reading-font')}catch{}

setupTheme();
document.addEventListener('pointerdown', finishOpening, {passive:true});
document.addEventListener('keydown', finishOpening);

async function start(){
  try{
    const response=await fetch('content/portfolio.json');if(!response.ok)throw new Error('Content unavailable');
    content=await response.json();
    if(!content.profile||!Array.isArray(content.projects)||!Array.isArray(content.notes))throw new Error('Invalid notebook content');
    window.addEventListener('hashchange',route);route();
  }catch{
    finishOpening();
    main.innerHTML='<section class="error-page"><h1>The notebook could not open.</h1><p>Reload the page to try again. You can also find the projects directly on GitHub.</p><a class="text-link" href="https://github.com/sujansil">Open GitHub</a></section>';
  }
}
start();
