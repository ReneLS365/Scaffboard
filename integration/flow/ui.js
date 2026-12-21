(()=>{'use strict';
const $=id=>document.getElementById(id), root=$('flowRoot');
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const num=v=>typeof v==='number'?v:typeof v==='string'&&v.trim()?Number(v.replace(',','.')):NaN;
const fmt=v=>Number.isFinite(v)?v.toLocaleString('da-DK',{maximumFractionDigits:2}):'—';
const letter=i=>String.fromCharCode(65+i), clone=v=>JSON.parse(JSON.stringify(v));
const defaults={system:'frame',width:'0,70',gap:'0,30',align:'wall',catalog:'3; 2,5; 2; 1,5; 1,25; 1; 0,7',base:'0',jmin:'',jmax:'',socket:'25',decks:'2'};
let data,step=0,side=-1,message='',undo=[],redo=[],historyInput=null;
const engine=()=>window.flowHost.engine();
const fresh=()=>({version:1,input:{measurementMode:'common-datum',runReference:'',name:'Ny bygning',shape:'rect',length:'',depth:'',notchWidth:'',notchDepth:'',eave:'',ridge:'',overhang:'',centered:false,ridgePosition:'',job:'roof',work:'',selected:[true,true,true,true],sides:[{},{},{},{}],settings:clone(defaults),profile:'Bosta 70 · variant afventer',bosta:{sections:'',foot:'',target:'',layers:[]}},proposal:null});
function profiles(){try{return JSON.parse(localStorage.getItem('skitsebraet.materialProfiles.v1')||'[]').filter(x=>x&&typeof x.name==='string'&&x.settings&&Object.keys(defaults).every(k=>typeof x.settings[k]==='string'));}catch{return [];}}
function store(){if(invalidGeometry()){updateStatus();return;}engine().flowWrite(data);}
function snapshot(){undo.push(clone(data));if(undo.length>40)undo.shift();redo=[];}
function travel(back){
  const src=back?undo:redo,dst=back?redo:undo;
  if(!src.length)return;
  const next=src.at(-1);
  if(data.proposal?.building!==next.proposal?.building)
    engine().flowHistory(back,data.proposal,next.proposal);
  dst.push(clone(data));data=src.pop();copying=null;assemblyEdit=-1;assemblyNotice='';store();
}
function signature(){return JSON.stringify(data.input);}
function proposal(){return data.proposal;}
function stale(){return !proposal()||proposal().signature!==signature()||JSON.stringify(engine().active().buildings?.find(b=>b.id===proposal().id))!==proposal().building;}
function field(key,label,value,type='text'){return `<label>${label}<input data-field="${key}" value="${esc(value)}" ${type==='text'?'inputmode="decimal"':`type="${type}"`} ${type==='text'?'':'maxlength="60"'}></label>`;}
function select(key,label,options,value){return `<label>${label}<select data-field="${key}">${options.map(([v,t])=>`<option value="${v}" ${v===value?'selected':''}>${t}</option>`).join('')}</select></label>`;}
function pathGet(key){return key.split('.').reduce((o,k)=>o?.[k],data.input);}
function pathSet(key,value){const keys=key.split('.'),last=keys.pop();let o=data.input;for(const k of keys)o=o[k];o[last]=value;}
function nside(i,key,shared){return num(present(data.input.sides[i][key])?data.input.sides[i][key]:data.input[shared??key]);}
function sideCount(){return data.input.shape==='l'?6:4;}
/* BUILDING */
/* GABLE */
function sidebar(){const d=data.input;if(side<0)return '';const isL=d.shape==='l',g=d.job!=='roof'?false:isL?d.sides[side].kind==='gable':side%2;return `<div class="card side-values"><h3>Side ${letter(side)} · ${g?'Gavl':'Langside'}</h3><p class="muted">Tomme sidefelter bruger de fælles mål. ${g&&!isL?'Tagfod ved enderne følger langsiderne A og C.':''}</p>${isL&&d.job==='roof'?select(`sides.${side}.kind`,'Sidetype',[['','Vælg sidetype'],['eave','Langside / tagfod'],['gable','Gavl'],['wall','Mur / fladt tag']],d.sides[side].kind||''):''}<div class="grid">${!g&&!isL?field(`sides.${side}.eave`,'Tagfod (m)',d.sides[side].eave??''):g?field(`sides.${side}.ridge`,'Kiphøjde (m)',d.sides[side].ridge??''):''}${isL?field(`sides.${side}.eave`,'Tagfod ved start (m)',d.sides[side].eave??'')+field(`sides.${side}.endEave`,'Tagfod ved slut (m)',d.sides[side].endEave??'')+(g?field(`sides.${side}.peakAt`,'Kip fra sidens start (m)',d.sides[side].peakAt??''):''):''}${field(`sides.${side}.overhang`,'Udhæng (m)',d.sides[side].overhang??'')}</div><button class="spaced" data-action="resetSide">Brug fælles mål på denne side</button></div>`;}
function missing(){const err=errors();return err.length?`<div class="notice"><strong>Mangler eller skal rettes</strong><ul>${err.map(e=>`<li>${esc(e)}</li>`).join('')}</ul></div>`:`<div class="notice good">Bygningsmålene er klar.</div>`;}
/* BOSTA_PANEL */
/* QUICK_SKETCH */
/* QUICK_SIDES */
/* QUICK_EDITOR */
/* QUICK_MATERIALS */
/* QUICK_PACKING */
function settings(){const s=data.input.settings;return `<details><summary>Flere indstillinger</summary><p>Mål og grænser skal passe til dit materiel. Tomme spindelgrænser bliver markeret til afklaring.</p><div class="grid">${select('settings.system','System',[['frame','Rammestillads'],['modular','Søjlestillads']],s.system)}${field('settings.width','Stilladsbredde (m)',s.width)}${field('settings.gap','Afstand (m)',s.gap)}${select('settings.align','Afstand målt fra',[['wall','Mur'],['overhang','Udhæng']],s.align)}${field('settings.catalog','Faglængder (m) · adskil med ;',s.catalog)}${field('settings.base','Terrænkote (m)',s.base)}${field('settings.jmin','Spindel min. (cm)',s.jmin)}${field('settings.jmax','Spindel maks. (cm)',s.jmax)}${select('settings.socket','Standardindstik (cm)',[['25','25'],['15','15']],s.socket)}${field('settings.decks','Dæk pr. fag / lag',s.decks)}</div><p class="muted">Alle højder bruger samme nulpunkt. Tomme sidefelter bruger fælles terrænkote.</p><div class="grid">${Array.from({length:sideCount()},(_,i)=>field(`sides.${i}.ground`,`Terrænkote side ${letter(i)} (m)`,data.input.sides[i].ground??'')).join('')}</div><label>Navn på materielprofil<input id="profileName" maxlength="60" value="${esc(data.input.profile)}"></label><button data-action="saveProfile" class="spaced">Gem materielprofil</button></details>`;}
function stillads(){const d=data.input;return `<div class="kicker">2 / Stillads</div><h1>Stilladsforslag</h1><p>${esc(d.name)} · ${fmt(num(d.length))} × ${fmt(num(d.depth))} m</p><div class="card"><p>Opgave: ${esc({roof:'Tagudskiftning',facade:'Facaderenovering',other:'Specialstillads'}[d.job])}</p><h3 class="spaced">Sider der skal dækkes</h3><button data-action="allAround">Hele vejen rundt</button><div class="row">${d.selected.map((on,i)=>`<label><input type="checkbox" data-field="selected.${i}" ${on?'checked':''}>${letter(i)}</label>`).join('')}</div>${d.job==='facade'?`<div class="grid spaced">${field('work','Ønsket øverste dækhøjde (m)',d.work)}</div><p class="muted">Angiv dækhøjden direkte. Personens rækkehøjde lægges ikke automatisk til.</p>`:''}${d.job==='other'?`<p>Specialstillads starter manuelt. Angiv faglængder og øverste dæk på hver valgt side.</p>${d.selected.map((on,i)=>on?`<h3>Side ${letter(i)}</h3><div class="grid">${field(`sides.${i}.manual`,'Fag (m) · adskil med ;',d.sides[i].manual??'')}${field(`sides.${i}.target`,'Øverste dæk (m)',d.sides[i].target??'')}</div>`:'').join('')}`:''}<label class="spaced">Gemt materielprofil<select id="profileSelect"><option value="">${esc(d.profile)} · aktuel</option>${profiles().map((p,i)=>`<option value="${i}">${esc(p.name)}</option>`).join('')}</select></label>${settings()}<details id="flowLevelSettings"><summary>Niveauer og firmaets katalog</summary>${bostaPanel()}</details><button class="primary" data-action="generate">Lav forslag</button></div><div id="flowResults">${results(false)}</div><button class="primary" data-step="2">Videre til pakning →</button>`;}
function runs(){const id=proposal()?.id;return engine().active().runs.filter(r=>r.buildingId===id);}
function roofDescription(r){const b=JSON.parse(proposal().building),s=b.sides.find(s=>s.id===r.id);return s?`Tagfod: ${fmt(s.h0)} / ${fmt(s.h1)} m${s.kind==='gable'?` · kip: ${fmt(s.ridge)} m`:''}`:'';}
function results(pack){if(!pack&&data.input.job==='roof'&&errors().length)return '<div class="notice">Mangler mål · Kan ikke kontrolleres – mangler oplysninger. '+esc(errors().join(' '))+'</div>';if(!proposal())return '<div class="notice">Tryk Lav forslag, når mål og sider er valgt.</div>';if(stale())return '<div class="notice" role="status"><strong>Mål eller forslag er ændret.</strong> Lav et nyt forslag i Stillads. Visninger og pakning afventer ny beregning.</div>';
const rr=runs(),validLayers=rr.every(r=>!r.stack?.error),counts={},levels={};for(const r of rr)for(const b of r.bays){counts[b.length]=(counts[b.length]||0)+1;for(const y of b.ys)levels[y]=(levels[y]||0)+1;}
const issues=[...new Set(['Hjørner og samlinger skal afklares.',...(engine().active().buildings.length>1?['Placering i forhold til sagens øvrige bygninger skal afklares.']:[]),'Adgang, opgang og eventuelle lemdæk skal afklares.','Terrænforskelle, underlag og bæreevne skal kontrolleres.','Forankring, afstivning og lastklasse skal fastlægges.',...(roofSides().some(s=>s.overhang>0)?['3D viser væg- og gavlprofiler; tagflader med udhæng er ikke modelleret.']:[]),...(data.input.shape==='rect'&&roofSides()[1].ridge!==roofSides()[3].ridge?['Gavlenes kiphøjder er forskellige. Den sammenhængende tagflade skal afklares.']:[]),...(data.input.shape==='l'?['L-husets tagfladers samlinger, skotrender og indvendige hjørne kræver særskilt afklaring. 3D viser de målte væg- og gavlprofiler.']:[]),...rr.flatMap(r=>r.plan.issues.map(x=>r.name+': '+x)),...(data.input.settings.system==='modular'?['Søjlestilladsets moduler og forbindelser kræver systemkontrol.']:[])])];
return (pack?'':assemblyReview()+assemblyPanel())+bostaSummary()+`<div class="card"><div class="row"><button data-view="plan">Plan</button><button data-view="front">Opstalt</button><button data-view="iso">3D</button></div><p class="muted">Plan, opstalt og fri 3D viser samme forslag. Højder er koter fra sagens nulpunkt.</p>${pack?`<h2>Fag pr. længde</h2><table><thead><tr><th>Længde</th><th>Antal fag</th></tr></thead><tbody>${Object.entries(counts).sort((a,b)=>+b[0]-+a[0]).map(([l,c])=>`<tr><td>${fmt(+l)} m</td><td>${c}</td></tr>`).join('')}</tbody></table><h3 class="spaced">Dæklag</h3>${validLayers?`<ul>${Object.entries(levels).sort((a,b)=>+a[0]-+b[0]).map(([h,n])=>`<li>Kote ${fmt(+h)} m · ${n} fag</li>`).join('')}</ul>`:'<p>Dæklag afventer en mulig kombination af rammer og spindler. Se uafklarede punkter.</p>'}`:rr.map(r=>`<article class="card"><h3>${esc(r.name)} · ${r.plan.kind==='gable'?'gavl / kip':'tagfod'}</h3><p>${roofDescription(r)}</p><p>${r.bays.map(b=>fmt(b.length)).join(' + ')} m<br>Restmål: <strong>${fmt(r.plan.rest)} m</strong><br>Øverste dæk: <strong>${fmt(r.plan.top)} m</strong>${r.stack?.error?' · foreløbig målkote':''}<br>Rækværk / skærmtop: Til faglig afklaring</p><small>${r.bays.length} fag · ${r.stack?.error?'dæklag afventer afklaring':r.levels+' dæklag'}</small><button class="spaced" data-view="front" data-run="${esc(r.id)}">Vis facade</button></article>`).join('')}</div>${pack?`<div class="card"><h2>Konkrete dele</h2><p>Profilen beskriver geometri og indstillinger. Producentens komponentkatalog er ikke tilknyttet, så varenummer- og komponentantal vises ikke som verificerede dele.</p></div>`:''}<div class="notice"><h3>Uafklarede punkter</h3><ul>${issues.map(x=>`<li>${esc(x)}</li>`).join('')}</ul></div><p class="muted">Pakkeoverblik – ikke en godkendt montageplan.</p>`;}
/* PACKING */
async function listCases(){
 const items=[];
 for(const entry of await indexedDB.databases()){
  const name=entry.name;if(!name?.startsWith('SkitseBraet-v4:'))continue;
  const suffix=name.slice('SkitseBraet-v4:'.length),id=suffix.startsWith('seed:')?suffix.slice(5):null;
  if(!id&&suffix!==location.pathname)continue;
  const db=await new Promise((ok,fail)=>{const r=indexedDB.open(name);r.onsuccess=()=>ok(r.result);r.onerror=()=>fail(r.error);});
  try{const saved=await new Promise((ok,fail)=>{const r=db.transaction('meta').objectStore('meta').get('scaffold');r.onsuccess=()=>ok(r.result);r.onerror=()=>fail(r.error);});items.push({id,title:saved?.workflow?.input?.name||saved?.projects?.find(p=>p.id===saved.active)?.title||'Lokal kladde'});}finally{db.close();}
 }
 root.innerHTML=`<div class="shell"><h1>Dine sager</h1><p>Sager gemt i denne browser på denne adresse.</p><div class="card">${items.map(c=>`<p><a href="${esc(location.pathname)}${c.id?'?skitse='+encodeURIComponent(c.id):''}">${esc(c.title)}</a></p>`).join('')||'<p>Ingen gemte sager endnu.</p>'}</div><div class="row"><button data-step="0">Tilbage til sagen</button><button data-action="new">Ny sag</button><button data-action="files">Importér / eksportér fil</button></div></div>`;
}
function render(){if(side>=sideCount())side=-1;root.innerHTML=`<div class="shell"><header><div><div class="brand">Scaffboard</div><small>Bygning → Stillads → Pakning</small></div><div class="row"><button data-action="new">Ny sag</button><button data-action="cases">Sager</button></div></header><small id="flowSave" role="status"></small><nav aria-label="Sagens trin">${['Bygning','Stillads','Pakning'].map((s,i)=>`<button data-step="${i}" aria-pressed="${step===i}">${i+1}. ${s}</button>`).join('')}</nav><p class="error" role="alert" id="flowError">${esc(message)}</p>${step===0?building():step===1?stillads():packing()}<footer class="card"><div class="row">${step===1&&!stale()&&assemblyTarget()?'':`<button data-action="undo" ${undo.length?'':'disabled'}>Fortryd</button><button data-action="redo" ${redo.length?'':'disabled'}>Gendan</button>`}<button data-action="sketch">Frihånd og noter</button><button data-action="export">Gem HTML-kopi</button></div><small class="spaced">Den oprindelige tegneeditor og gamle projekter er bevaret. Sagen gemmes automatisk på denne enhed.</small></footer></div>`;if(step===0)showOverrides();updateStatus();}
function updateStatus(){const e=$('flowSave');if(e)e.textContent=(data&&invalidGeometry()?'Ikke gemt · ret målene':window.scaffboard.status())+' · '+($('offlineState')?.textContent||'');}
function cfg(){const d=data.input,err=errors();if(err.length)throw Error(err.join(' '));if(!d.selected.some(Boolean))throw Error('Vælg mindst én side.');const s=d.settings,settings={width:num(s.width),gap:num(s.gap),align:s.align,catalog:s.catalog.split(';').map(num),base:num(s.base),jmin:s.jmin.trim()?num(s.jmin):null,jmax:s.jmax.trim()?num(s.jmax):null,socket:num(s.socket),decks:num(s.decks),exact:true};settings.bosta=bostaConfig();const r=roofSides();return {id:proposal()?.id,name:d.name||'Bygning',shape:d.shape,notchWidth:num(d.notchWidth),notchDepth:num(d.notchDepth),length:num(d.length),depth:num(d.depth),system:s.system,settings,job:d.job,sides:r.map((q,i)=>({...q,name:'Side '+letter(i),ridge:isGable(i)?q.ridge:null,kind:d.job!=='roof'?'wall':d.shape==='l'?d.sides[i].kind:i%2?'gable':'eave',ground:d.sides[i].ground?.trim()?num(d.sides[i].ground):settings.base,on:!!d.selected[i],peak:isGable(i)?ridgeRun(i)/sideLength(i)*100:50,work:d.job==='roof'||!d.selected[i]?3:d.job==='facade'?num(d.work):num(d.sides[i].target),target:d.job==='other'&&d.selected[i]?num(d.sides[i].target):null,manual:d.selected[i]&&(d.job==='other'||d.sides[i].manual?.trim())?(d.sides[i].manual||'').split(';').map(x=>({length:num(x),brace:false})):null}))};}
function hide(){root.hidden=true;$('flowReturn').hidden=false;document.body.classList.remove('flow-preview');$('backToDrawing').textContent='← Tegneark';window.flowHost.legacy();}
function show(){if(engine().busy()){message='Luk eller gem redigeringen før du vender tilbage.';return;}window.flowHost.drawing();root.hidden=false;$('flowReturn').hidden=true;render();}
function view(v,id){
  if(stale())throw Error('Lav et nyt forslag før visning.');
  if(id&&id!==assemblyRun){chooseRun(id);redrawAssembly();}
  const t=assemblyTarget(),rr=runs().filter(r=>r.bays.length);
  if(!t){$('assemblyPanel')?.scrollIntoView();throw Error('Vælg et eksisterende fag og niveau i Stillads.');}
  document.body.classList.add('flow-preview');
  $('backToDrawing').textContent='← Forslag';
  const overlays=rr.map(gableModel).filter(Boolean);
  id=t.r.id;
  const focus={gables:overlays,rid:id,bi:assemblyBay,li:assemblyLevel,label:positionText(t.r,assemblyBay,assemblyLevel)};
  $('flowViews').innerHTML=`<select id="flowFacade" aria-label="Facade">${rr.map(r=>`<option value="${esc(r.id)}" ${r.id===id?'selected':''}>${esc(r.name)}</option>`).join('')}</select>
    <strong id="viewLocation">${esc(focus.label)}</strong>
    <div class="view-tabs">${['plan','front','side','iso'].map((x,i)=>`<button data-flow-view="${x}" aria-pressed="${v===x}">${['Plan','Forfra','Fra siden','Fri 3D'][i]}</button>`).join('')}</div>
    <div class="part-legend" aria-label="Tegnforklaring">
      <span>${partIcon('diagonal')}Diagonal</span>
      <span>${partIcon('consoleIn')}${partIcon('consoleOut')}Konsol ind/ud</span>
      <span>${partIcon('anchor')}Røranker (antal)</span>
    </div>`;
  const sideView=v==='side';
  $('sideElevation').hidden=!sideView;
  $('scaffoldFrame').hidden=sideView;
  window.flowHost.view(sideView?'front':v,id,focus);
  if(sideView){
    $('sideElevation').innerHTML=sideElevation(t,assemblyLevel,JSON.parse(proposal().building));
    $('sideElevation').scrollTop=0;
    $('scaffoldMessage').textContent='';
    return;
  }
  const m=overlays.find(o=>o.id===id);
  $('scaffoldMessage').textContent=m&&v!=='plan'?(m.error||'Brun tagkant · blå overkant · stiplet mål +1 m · '+([...new Set(m.spans.filter(t=>t.status!=='ok').map(t=>({low:'Rød',gap:'Orange',missing:'Lilla'})[t.status]+' · '+gableLabels[t.status]))].join(' · ')||m.note||gableLabels.ok)):'Symboler viser registreringer. Prikkede skitsekontroller kræver afklaring.';}
// Touch navigation responds at release; ignore only that gesture's later compatibility click.
let flowNavPress=null,flowNavTouch=null;
root.addEventListener('pointerdown',e=>{const b=e.target.closest('button[data-step],button[data-action=undo],button[data-action=redo],button[data-plan]');flowNavPress=e.pointerType==='touch'&&b?{b,id:e.pointerId,x:e.clientX,y:e.clientY}:null;});
root.addEventListener('pointercancel',()=>{flowNavPress=null;});
root.addEventListener('pointerup',e=>{const tap=flowNavPress;flowNavPress=null;if(tap&&tap.id===e.pointerId&&Math.hypot(e.clientX-tap.x,e.clientY-tap.y)<12){flowNavTouch=e.pointerId;tap.b.click();}});
root.addEventListener('click',e=>{if(e.isTrusted&&e.pointerType==='touch'&&e.pointerId===flowNavTouch){flowNavTouch=null;e.preventDefault();e.stopImmediatePropagation();}},true);
root.addEventListener('focusin',e=>{if(e.target.dataset.field)historyInput=null;});
root.addEventListener('input',e=>{const key=e.target.dataset.field;if(!key)return;copying=null;assemblyEdit=-1;if(historyInput!==e.target){snapshot();historyInput=e.target;}if(key.startsWith('bosta.')&&!data.input.bosta)data.input.bosta={sections:'',foot:'',target:'',layers:[]};pathSet(key,e.target.type==='checkbox'?e.target.checked:e.target.value);if(key==='bosta.sections'){prepareBosta();$('bostaLayers').innerHTML=bostaLayers();}if(key.startsWith('bosta.layers.')&&e.target.type==='checkbox')$('bostaLayers').innerHTML=bostaLayers();if(key==='shape'){planCamera=null;while(data.input.sides.length<sideCount())data.input.sides.push({});while(data.input.selected.length<sideCount())data.input.selected.push(true);data.input.sides.length=sideCount();data.input.selected.length=sideCount();side=-1;store();render();return;}store();if(step===0){showOverrides();$('flowPreview').innerHTML=preview();$('flowSlopes').innerHTML=slopes();$('flowMissing').innerHTML=missing();if($('ridgePosition'))$('ridgePosition').hidden=data.input.centered;if($('runChoice'))$('runChoice').hidden=!roofSides().some(s=>s.overhang>0);updateStatus();}if($('flowResults'))$('flowResults').innerHTML=results(false);if(['job','settings.system'].includes(key)||key.endsWith('.kind')||key.startsWith('selected.'))render();});
root.addEventListener('change',e=>{if(e.target.id==='profileSelect'&&e.target.value!==''){snapshot();const p=profiles()[+e.target.value];data.input.settings=clone(p.settings);data.input.profile=p.name;store();render();}});
root.addEventListener('click',async e=>{const b=e.target.closest('button,[data-side]');if(!b||b.dataset.assembly)return;
if(b.id==='openQuickSketch'){openQuickSketch();return;}
if(b.hasAttribute('data-pack-copy')){await copyPacking();return;}
if(b.hasAttribute('data-pack-scope')){
  packScope=b.dataset.packScope;
  $('packOverview').outerHTML=manualPacking();return;
}
if(b.dataset.plan){if(b.dataset.plan==='fit'){planCamera=null;paintMeasure();}else zoomPlan(b.dataset.plan==='in'?1.25:.8);return;}
message='';try{if(b.dataset.scenario){copying=null;assemblyEdit=-1;snapshot();data.input.bosta={sections:'2;2',foot:'0',target:'4,00',layers:[]};prepareBosta();data.input.bosta.layers.forEach((l,i)=>{l.role=i===data.input.bosta.layers.length-1?'work':'assembly';l.console=b.dataset.scenario==='facade'||b.dataset.scenario==='roof'&&i===data.input.bosta.layers.length-1;l.edge=b.dataset.scenario==='roof'&&i===data.input.bosta.layers.length-1;});store();render();$('flowLevelSettings').open=true;return;}if(b.dataset.step!==undefined){if(step===0&&+b.dataset.step>0&&invalidGeometry()){$('flowMissing').scrollIntoView({block:'center'});return;}step=+b.dataset.step;if(step===2)packScope='all';copying=null;assemblyNotice='';render();root.scrollTop=0;if(step===1&&!stale())$(b.hasAttribute('data-pack-review')?'assemblyReview':'assemblyPanel')?.scrollIntoView();return;}if(b.dataset.side!==undefined){side=+b.dataset.side;render();root.querySelector('.side-values')?.scrollIntoView({block:'nearest'});return;}if(b.dataset.view){view(b.dataset.view,b.dataset.run);return;}switch(b.dataset.action){case 'allAround':snapshot();data.input.selected.fill(true);store();break;case 'generate':{const c=cfg(),before=proposal()?assemblyTarget():null;const result=engine().flowBuild(c);trackTarget(before,result.runs);snapshot();copying=null;assemblyEdit=-1;assemblyNotice='';data.proposal={id:result.id,signature:signature(),building:JSON.stringify(result.building)};store();break;}case 'allSides':snapshot();for(const s of data.input.sides){delete s.eave;delete s.ridge;delete s.overhang;delete s.endEave;}store();break;case 'resetSide':snapshot();for(const k of ['eave','ridge','overhang','endEave'])delete data.input.sides[side][k];store();break;case 'saveProfile':{const name=$('profileName').value.trim();if(!name)throw Error('Giv profilen et navn.');const pp=profiles().filter(p=>p.name!==name);pp.push({name,settings:clone(data.input.settings)});localStorage.setItem('skitsebraet.materialProfiles.v1',JSON.stringify(pp));data.input.profile=name;store();message='Materielprofilen er gemt på enheden.';break;}case 'new':await window.flowHost.newCase();return;case 'cases':await listCases();return;case 'files':hide();window.flowHost.files();return;case 'sketch':hide();return;case 'export':window.flowHost.export();return;case 'undo':travel(true);break;case 'redo':travel(false);break;}}catch(err){message=err.message;}render();if(b.dataset.action==='generate'&&!message)($('assemblyReview')||$('assemblyPanel'))?.scrollIntoView({block:'start'});});
window.addEventListener('scaffboard-ready',()=>{data=engine().flowRead()||fresh();if(!engine().flowRead()&&engine().active().buildings?.length){data.input.settings.system=engine().active().system;data.input.profile='Sagens system · mål skal kontrolleres';message='Denne sag har en eksisterende fagplan. Den er bevaret under Redigér skitse. Nye mål her tilføjer en bygning.';}render();});
$('flowReturn').onclick=show;
const endView=document.createElement('section');
endView.id='sideElevation';endView.hidden=true;$('scaffoldFrame').before(endView);
$('scaffoldDialog').addEventListener('close',()=>{
  if(!document.body.classList.contains('flow-preview'))return;
  engine().flowLegacy();endView.hidden=true;$('scaffoldFrame').hidden=false;
  document.body.classList.remove('flow-preview');
  $('backToDrawing').textContent='← Tegneark';
});
const views=$('flowViews')||document.createElement('span');views.id='flowViews';$('backToDrawing').before(views);views.addEventListener('click',e=>{if(e.target.dataset.flowView)view(e.target.dataset.flowView,$('flowFacade')?.value);});views.addEventListener('change',e=>{if(e.target.id==='flowFacade')view(views.querySelector('[aria-pressed=true]').dataset.flowView,e.target.value);});
new MutationObserver(updateStatus).observe($('draftMessage'),{childList:true,subtree:true,characterData:true});
if($('offlineState'))new MutationObserver(updateStatus).observe($('offlineState'),{childList:true,subtree:true,characterData:true});
})();
