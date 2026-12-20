// Plan and proposal use the same metre values. Positions on the paper are view state only.
const cm=n=>Math.round(n*100)/100;
const fieldsForPlan=()=>data.input.shape==='l'?['length','depth','notchWidth','notchDepth']:['length','depth'];
const present=v=>v!=null&&String(v).trim()!=='';
function wallPoints(d){
  const w=num(d.length),h=num(d.depth),a=num(d.notchWidth),b=num(d.notchDepth);
  return d.shape==='l'?[[0,0],[w,0],[w,h-b],[w-a,h-b],[w-a,h],[0,h]]:[[0,0],[w,0],[w,h],[0,h]];
}
function wallError(d){
  for(const key of fieldsForPlan()){
    if(!present(d[key]))continue;
    const n=num(d[key]);
    if(!Number.isFinite(n)||n<.2||n>160||Math.abs(n-cm(n))>1e-8)
      return 'Angiv murmål fra 0,20 til 160 m med højst to decimaler.';
  }
  if(d.shape==='l'&&(cm(num(d.length)-num(d.notchWidth))<.2||cm(num(d.depth)-num(d.notchDepth))<.2))
    return 'Indhakket skal efterlade mindst 0,20 m mur på begge sider.';
  return '';
}
function sideLength(i){
  const pts=wallPoints(data.input),[x,y]=pts[i],[X,Y]=pts[(i+1)%pts.length];
  return cm(Math.hypot(X-x,Y-y));
}
function groundAt(i){
  const d=data.input;
  return num(present(d.sides[i].ground)?d.sides[i].ground:d.settings.base);
}
function roofSides(){
  const d=data.input,base=num(d.settings.base);
  const height=(i,end=false)=>{
    const s=d.sides[i],value=end&&present(s.endEave)?num(s.endEave):nside(i,'eave');
    if(d.measurementMode==='terrain-underside')return value+groundAt(i);
    return d.measurementMode==='common-datum'?value+base:value;
  };
  return d.sides.map((s,i)=>{
    const gable=d.shape==='rect'&&d.job==='roof'&&i%2;
    return {h0:height(gable?(i===1?0:2):i),h1:height(gable?(i===1?2:0):i,d.shape==='l'),
      ridge:nside(i,'ridge')+(d.measurementMode==='common-datum'?base:0),overhang:nside(i,'overhang')};
  });
}
function isGable(i){
  const d=data.input;
  return d.job==='roof'&&(d.shape==='rect'?i%2===1:d.sides[i].kind==='gable');
}
function ridgeRun(i){
  const d=data.input;
  if(d.shape==='l')return num(d.sides[i].peakAt);
  const width=num(d.depth),run=d.centered?width/2:num(d.ridgePosition);
  return i===3?width-run:run;
}
function invalidGeometry(){
  const d=data.input;
  if(wallError(d))return wallError(d);
  const invalid=(v,min,max)=>present(v)&&(!Number.isFinite(num(v))||num(v)<min||num(v)>max);
  if(invalid(d.settings.base,-100,100))return 'Kontrollér terrænnullet.';
  if(invalid(d.eave,.1,40)||invalid(d.overhang,0,4)||d.job==='roof'&&invalid(d.ridge,.1,48))return 'Kontrollér højde og udhæng.';
  for(const [i,s] of roofSides().entries()){
    const raw=d.sides[i];
    if(invalid(raw.overhang,0,4)||invalid(raw.eave,.1,40)||d.shape==='l'&&invalid(raw.endEave,.1,40))
      return 'Kontrollér målene på side '+letter(i)+'.';
    if(!isGable(i))continue;
    const run=ridgeRun(i),length=sideLength(i);
    if(present(d.shape==='l'?raw.peakAt:d.centered?'':d.ridgePosition)&&
       (!Number.isFinite(run)||run<length*.01||run>length*.99))return 'Kipplaceringen skal ligge mellem 1 % og 99 % af gavlens bredde.';
    if(invalid(raw.ridge,.1,48)||s.ridge<Math.max(s.h0,s.h1))return 'Kontrollér kiphøjden på side '+letter(i)+'. Kippen skal ligge mindst i tagfodshøjde.';
  }
  return '';
}
function errors(){
  const d=data.input,issue=invalidGeometry(),err=issue?[issue]:[];
  for(const [k,label] of [['length','murlængde'],['depth','murbredde'],['notchWidth','indhakkets bredde'],['notchDepth','indhakkets dybde']])
    if(fieldsForPlan().includes(k)&&!present(d[k]))err.push('Angiv '+label+'.');
  if(!present(d.eave))err.push('Angiv tagfodshøjde.');
  if(!present(d.overhang))err.push('Angiv udhæng eller 0 m.');
  if(!present(d.settings.base))err.push('Angiv terrænnul.');
  if(d.job==='roof'&&d.shape==='l'&&d.sides.some(s=>!s.kind))err.push('Angiv sidetype for '+d.sides.map((s,i)=>s.kind?'':letter(i)).filter(Boolean).join(', ')+'.');
  for(const [i,s] of roofSides().entries()){
    if([s.h0,s.h1].some(v=>Number.isFinite(v)&&(v<.1||v>40)))err.push('Kontrollér tagfodskote på side '+letter(i)+'.');
    if(!isGable(i))continue;
    if(!Number.isFinite(s.ridge))err.push('Angiv kiphøjde.');
    else if(s.ridge>48)err.push('Kipkoten må højst være 48 m.');
    if(d.shape==='l'&&!present(d.sides[i].peakAt))err.push('Angiv kipplacering på side '+letter(i)+'.');
    if(d.shape==='rect'&&!d.centered&&!present(d.ridgePosition))err.push('Vælg centreret kip eller angiv afstanden fra mur A til kip.');
  }
  return [...new Set(err)];
}
function slopes(){
  const d=data.input;
  if(d.job!=='roof')return '';
  const issues=errors();
  if(issues.length)return 'Taghældning afventer mål. '+esc(issues[0]);
  const sides=roofSides(),lines=[];
  for(const [i,s] of sides.entries()){
    if(!isGable(i))continue;
    let left=ridgeRun(i),right=sideLength(i)-left;
    if(d.shape==='rect'){
      const a=sides[i===1?0:2].overhang,b=sides[i===1?2:0].overhang;
      if((a||b)&&!['wall','edge'].includes(d.runReference))return 'Vælg om det vandrette løb er målt fra muren eller udhængets kant.';
      if(d.runReference==='edge'){left+=a;right+=b;}
    }else if(s.overhang&&!['wall'].includes(d.runReference)){
      return 'Bekræft løb fra mur på L-hus. Udhængets bredde langs gavlen fastlægger ikke de to vandrette løb.';
    }
    const rise=[s.ridge-s.h0,s.ridge-s.h1];
    const angles=[left,right].map((run,k)=>Math.atan2(rise[k],run)*180/Math.PI);
    const angle=n=>n.toLocaleString('da-DK',{maximumFractionDigits:3})+'°';
    lines.push(`<div data-gable="${i}"><strong>Gavl ${letter(i)} · ${angles.map(angle).join(' / ')}</strong><small>Stigning ${rise.map(fmt).join(' / ')} m · løb ${fmt(left)} / ${fmt(right)} m</small></div>`);
  }
  return lines.join('')||'Ingen gavl valgt.';
}

let measureDrag=null,planCamera=null,planSnap=0;
window.flowMeasureBusy=()=>!!measureDrag;
function cameraFor(d){
  const pad=Math.max(0,...roofSides().map(s=>Number.isFinite(s.overhang)?s.overhang:0));
  const w=num(d.length),h=num(d.depth),scale=Math.min(272/(w+2*pad),170/(h+2*pad));
  return {x:180-w*scale/2,y:125-h*scale/2,scale};
}
function regionPoints(pts,sides){
  // Offset each horizontal or vertical wall separately, including the re-entrant corner.
  const normals=pts.map(([x,y],i)=>{
    const [X,Y]=pts[(i+1)%pts.length],o=sides[i].overhang;
    return [Math.sign(Y-y)*o,Math.sign(x-X)*o];
  });
  return pts.map(([x,y],i)=>[x+normals[i][0]+normals.at(i-1)[0],y+normals[i][1]+normals.at(i-1)[1]]);
}
function planSvg(){
  const d=data.input,ok=!wallError(d)&&fieldsForPlan().every(k=>present(d[k]));
  const cam=measureDrag?.camera||planCamera||(ok?cameraFor(d):{x:0,y:0,scale:18});
  const {x,y,scale}=cam,{denom}=window.flowHost.paper();
  const minor=scale*denom/1000;
  let grid=minor;
  while(grid<2)grid*=5;
  const lines=[grid,grid*5].map((step,i)=>`<pattern id="grid${i}" x="${x}" y="${y}" width="${step}" height="${step}" patternUnits="userSpaceOnUse"><path d="M${step} 0H0V${step}" stroke="${i?'#aec9c0':'#d7e6df'}" stroke-width="${i?1.1:.7}" fill="none"/></pattern><rect width="360" height="250" fill="url(#grid${i})"/>`).join('');
  const head=`<svg id="measurePlan" viewBox="0 0 360 250" data-scale="${scale}" data-origin="${x},${y}" role="img" aria-label="Grundplan på millimeterpapir">${lines}`;
  if(!ok)return head+'<text x="180" y="130" text-anchor="middle">Angiv gyldige murmål</text></svg>';
  const pts=wallPoints(d),sides=roofSides(),toView=([u,v])=>[x+u*scale,y+v*scale];
  const screen=pts.map(toView);
  const outline=sides.every(s=>Number.isFinite(s.overhang)&&s.overhang>=0)&&sides.some(s=>s.overhang>0)
    ?`<polygon id="roofOutline" points="${regionPoints(pts,sides).map(toView).join(' ')}" fill="none" stroke="#ad6428" stroke-dasharray="5 3" stroke-width="2"/>`:'';
  const labels=screen.map(([a,b],i)=>{
    const [c,e]=screen[(i+1)%pts.length],vertical=a===c;
    const offset=d.shape==='l'&&(i===2||i===3)?-17:17;
    const px=(a+c)/2+Math.sign(e-b)*offset,py=(b+e)/2-Math.sign(c-a)*offset;
    return `<g data-side="${i}" class="wall-target${i===side?' active':''}" transform="translate(${px} ${py}) rotate(${vertical?-90:0})">
      <rect x="-46" y="-35" width="92" height="70" fill="transparent"/>
      <text class="wall-label" text-anchor="middle" dominant-baseline="central">${letter(i)} ${fmt(sideLength(i))} m</text></g>`;
  }).join('');
  const dots=screen.map(([a,b],i)=>`<g transform="translate(${a} ${b})"><circle r="8" fill="#184e41" stroke="white" stroke-width="2"/><rect data-corner="${i}" x="-34" y="-34" width="68" height="68" rx="10" fill="transparent"/></g>`).join('');
  return head+outline+`<polygon id="wallOutline" points="${screen.join(' ')}" fill="#8bbba943" stroke="#214e42" stroke-width="2"/>${labels}${dots}</svg>`;
}
function preview(){
  const {denom}=window.flowHost.paper();
  return `<div id="planPaper">${planSvg()}</div><div class="plan-controls"><button data-plan="out" aria-label="Zoom ud">−</button><button data-plan="fit">Tilpas</button><button data-plan="in" aria-label="Zoom ind">+</button><select id="planSnap" aria-label="Snap på plan">${[[0,'Snap fra'],[.05,'5 cm'],[.1,'10 cm'],[.25,'25 cm'],[.5,'50 cm']].map(([n,label])=>`<option value="${n}" ${planSnap===n?'selected':''}>${label}</option>`).join('')}</select></div>
  <small>Papir 1:${denom} · Mur i grønt · Udhæng stiplet</small><small>Træk i hjørnerne for at rette murmål.</small>
  <div id="planError" role="alert" class="error">${invalidGeometry()?'Ikke gemt. '+esc(invalidGeometry()):''}</div>`;
}
function paintMeasure(){
  const existing=$('measurePlan');
  if(measureDrag&&existing){
    const t=document.createElement('template');t.innerHTML=planSvg();
    const next=t.content.firstElementChild;
    existing.innerHTML=next.innerHTML;
    existing.dataset.origin=next.dataset.origin;existing.dataset.scale=next.dataset.scale;
  }else $('planPaper').innerHTML=planSvg();
  for(const key of fieldsForPlan())root.querySelector(`[data-field="${key}"]`).value=data.input[key];
  $('flowMissing').innerHTML=missing();$('flowSlopes').innerHTML=slopes();
}
function readCamera(svg){
  const [x,y]=svg.dataset.origin.split(',').map(Number);
  return {x,y,scale:Number(svg.dataset.scale)};
}
function zoomPlan(factor){
  const c=readCamera($('measurePlan'));
  if(c.scale*factor<.5||c.scale*factor>2500)return;
  planCamera={x:180+(c.x-180)*factor,y:125+(c.y-125)*factor,scale:c.scale*factor};
  paintMeasure();
}
root.addEventListener('change',e=>{if(e.target.id==='planSnap')planSnap=Number(e.target.value);});
root.addEventListener('wheel',e=>{
  if(!e.target.closest('#measurePlan')||measureDrag)return;
  e.preventDefault();zoomPlan(e.deltaY<0?1.2:1/1.2);
},{passive:false});
root.addEventListener('pointerdown',e=>{
  const svg=e.target.closest('#measurePlan');if(!svg||e.button!==0||measureDrag||!$('wallOutline')||e.target.closest('[data-side]'))return;
  // Small returns on an L can put several hit circles under the finger.
  const point=new DOMPoint(e.clientX,e.clientY).matrixTransform(svg.getScreenCTM().inverse());
  const distance=c=>Math.hypot(point.x-c.parentNode.transform.baseVal[0].matrix.e,point.y-c.parentNode.transform.baseVal[0].matrix.f);
  const c=e.target.closest('[data-corner]') && [...svg.querySelectorAll('[data-corner]')].sort((a,b)=>distance(a)-distance(b))[0];
  const camera=readCamera(svg);
  measureDrag={id:e.pointerId,x:e.clientX,y:e.clientY,ratio:svg.getScreenCTM().a,camera,original:{...camera},corner:c?+c.dataset.corner:null,before:clone(data),moved:false};
  root.setPointerCapture(e.pointerId);
  $('planError').textContent='';
});
root.addEventListener('pointermove',e=>{
  const g=measureDrag;if(!g||g.id!==e.pointerId)return;
  const dx=(e.clientX-g.x)/g.ratio,dy=(e.clientY-g.y)/g.ratio;
  const {x,y,scale}=g.original;
  if(g.corner===null){g.camera={x:x+dx,y:y+dy,scale};paintMeasure();return;}
  const old=g.before.input,L=num(old.length),D=num(old.depth),isL=old.shape==='l';
  const xs=[0,L-num(old.notchWidth),L],ys=[0,D-num(old.notchDepth),D];
  const [i,j]=(isL?[[0,0],[2,0],[2,1],[1,1],[1,2],[0,2]]:[[0,0],[2,0],[2,2],[0,2]])[g.corner];
  if(!g.moved&&!g.error&&Math.hypot(e.clientX-g.x,e.clientY-g.y)<3)return;
  const snap=n=>cm(planSnap?Math.round(n/planSnap)*planSnap:n);
  xs[i]=snap(xs[i]+dx/scale);ys[j]=snap(ys[j]+dy/scale);
  const d=data.input;
  d.length=String(cm(xs[2]-xs[0]));d.depth=String(cm(ys[2]-ys[0]));
  if(isL){d.notchWidth=String(cm(xs[2]-xs[1]));d.notchDepth=String(cm(ys[2]-ys[1]));}
  g.error=invalidGeometry();
  if(g.error){data=clone(g.before);g.camera={...g.original};}
  else {g.camera={x:x+xs[0]*scale,y:y+ys[0]*scale,scale};g.moved=true;}
  paintMeasure();$('planError').textContent=g.error?'Ikke gemt. '+g.error:'';
});
function endMeasure(e,cancel=false){
  const g=measureDrag;if(!g||e.pointerId!==g.id)return;measureDrag=null;
  if(cancel||g.error)data=g.before;
  else if(g.corner===null)planCamera=g.camera;
  else if(g.moved){
    if(planCamera)planCamera=g.camera;
    undo.push(g.before);redo=[];store();
  }
  paintMeasure();
  root.querySelector('[data-action=undo]').disabled=!undo.length;
  root.querySelector('[data-action=redo]').disabled=!redo.length;
}
root.addEventListener('pointerup',e=>endMeasure(e));
root.addEventListener('pointercancel',e=>endMeasure(e,true));
root.addEventListener('lostpointercapture',e=>endMeasure(e,true));
function showOverrides(){
  const d=data.input;
  root.querySelectorAll('.side-tabs button').forEach((b,i)=>{
    const keys=['overhang',...(isGable(i)?['ridge']:[]),...(!isGable(i)||d.shape==='l'?['eave']:[]),...(d.shape==='l'?['endEave']:[])];
    b.querySelector('.own-value').textContent=keys.some(k=>present(d.sides[i][k]))?' •':'';
  });
  if(side<0)return;
  for(const key of ['overhang','eave','endEave','ridge']){
    const input=root.querySelector(`[data-field="sides.${side}.${key}"]`);
    if(!input)continue;
    const value=key==='endEave'?nside(side,'eave'):num(d[key]);
    input.placeholder=Number.isFinite(value)?fmt(value)+' m':'Mangler mål';
  }
}
function building(){
  const d=data.input,l=d.shape==='l',roof=d.job==='roof',common=d.measurementMode==='common-datum';
  return `${quickLengths.length?'<button id="openQuickSketch"><strong>Hurtig skitse</strong><span>Én lige side</span><b aria-hidden="true">→</b></button>':''}
  <h1>${proposal()?'Bygningens mål':'Tilføj bygning'}</h1>
  <div class="card building-grid"><div class="wall-fields">
    <div class="grid building-kind">${select('shape','Grundform',[['rect','Rektangel'],['l','L-hus']],d.shape)}
    ${select('job','Opgavetype',[['roof','Tagudskiftning'],['facade','Facaderenovering'],['other','Specialstillads']],d.job)}</div>
    <h3 class="spaced">Fælles mål</h3><div class="grid spaced">
    ${field('length',l?'Ydre længde (m)':'Murlængde A / C (m)',d.length)}
    ${field('depth',l?'Ydre bredde (m)':'Murbredde B / D (m)',d.depth)}
    ${l?field('notchWidth','Indhak bredde (m)',d.notchWidth)+field('notchDepth','Indhak dybde (m)',d.notchDepth):''}
    ${field('overhang','Udhæng (m)',d.overhang)}
    ${field('eave',common?'Tagfod (m)':d.measurementMode==='terrain-underside'?'Tagfod fra terræn (m)':'Tagfodskote (m)',d.eave)}
    </div>
    <small class="spaced">Murmål uden udhæng. ${common?'Tagfod måles fra terrænnul til undersiden af udhænget.'+(roof?' Brug samme nulpunkt til kip.':''):'Ældre sag. De oprindelige højder og koter er bevaret.'}</small>
    </div>
    <div class="roof-fields">${roof?`<div class="grid">${field('ridge',common?'Kiphøjde (m)':'Kipkote (m)',d.ridge)}
    ${l?'':`<div id="ridgePosition" ${d.centered?'hidden':''}>${field('ridgePosition','Mur A til kip (m)',d.ridgePosition)}</div>`}</div>
    ${l?'<small>Vælg sidetyper og placér kippen på hver gavl under planen.</small>':`<div class="row"><label><input data-field="centered" type="checkbox" ${d.centered?'checked':''}>Centreret kip</label></div>`}
    <div id="runChoice" ${roofSides().some(s=>s.overhang>0)?'':'hidden'}>${select('runReference','Vandret løb til kip',[['','Vælg målepunkt'],['wall','Fra mur'],...(l?[]:[['edge','Fra udhængets kant']])],d.runReference||'')}</div>`:''}
    <div id="flowSlopes">${slopes()}</div></div>
    <div class="preview" id="flowPreview">${preview()}</div></div>
    <h3>Afvigelser pr. side</h3><small>Vælg en side på planen eller herunder. • viser egne mål.</small>
    <div class="row side-tabs${l&&roof?' with-types':''}" aria-label="Vælg side">${d.sides.map((s,i)=>`<button data-side="${i}" aria-pressed="${side===i}">${letter(i)}<span class="own-value"></span>${l&&roof?' · '+({eave:'langside',gable:'gavl',wall:'mur'}[s.kind]||'vælg type'):''}</button>`).join('')}</div>
    ${sidebar()}<div id="flowMissing" aria-live="polite">${missing()}</div>
    <button class="primary" data-step="1">Videre til stillads →</button>
    <div class="spaced">${field('name','Bygningens navn',d.name,'search')}</div>
    <details id="buildingOptions"><summary>Terrænnul og fælles mål</summary>
    ${field('settings.base',common?'Terrænnul · kote (m)':'Terrænkote (m)',d.settings.base)}
    <button data-action="allSides" class="spaced">Samme på alle sider · anvend</button></details>`;
}
