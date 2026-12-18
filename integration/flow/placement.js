// The grid is a view of native bays. Only transient selections live here.
let copying=null,assemblyNotice='';
const locationKey=(rid,bi,li)=>JSON.stringify([rid,bi,li]);
const roleTitle=role=>role==='assembly'?'Montageniveau':role==='work'?'Arbejdsniveau':'Uden rolle';
function roleAt(r,li,b){
  return r.controlLevels?.[li]?.role??b.flowRoles?.[li];
}
function gridSketch(r,b,copy=false){
  const bi=copy?copying.first:assemblyBay,li=copy?copying.level:assemblyLevel;
  const first=Math.floor(bi/4)*4,bays=r.bays.slice(first,first+4);
  const height=Math.max(...bays.map(f=>f.ys.length)),bottom=Math.floor(Math.min(li,height-1)/4)*4;
  const page=(name,at,delta,max,dir)=>`<button data-assembly="${copy?'copyPage':'page'}" data-axis="${name}" data-at="${at+delta}" ${at+delta<0||at+delta>=max?'disabled':''} aria-label="${delta<0?'Forrige':'Næste'} ${name}">${dir}</button>`;
  const pager=(name,at,max)=>max>4?`<div class="grid-pager">${page(name,at,-4,max,'‹')}<span>${name} ${at+1}–${Math.min(at+4,max)} af ${max}</span>${page(name,at,4,max,'›')}</div>`:'';
  let cells='';
  for(let l=Math.min(bottom+4,height)-1;l>=bottom;l--){
    const role=roleAt(r,l,b);
    cells+=`<span class="level-tag ${role==='assembly'?'montage':''}">N${l+1}<small>${role==='assembly'?'Mont.':role==='work'?'Arb.':'—'}</small></span>`;
    bays.forEach((f,i)=>{
      const n=first+i;if(l>=f.ys.length){cells+='<span></span>';return;}
      const qty=(f.parts?.[l]?.added||[]).reduce((sum,a)=>sum+a.qty,0);
      const key=locationKey(r.id,n,l),source=!missingTarget&&assemblyRun===r.id&&assemblyBay===n&&assemblyLevel===l;
      const active=copy?copying.targets.has(key):source;
      const label=`${r.name}, fag ${n+1}, niveau ${l+1}, ${roleTitle(role)}, ${qty} dele`;
      cells+=`<button data-assembly="${copy?'target':'cell'}" data-bay="${n}" data-level="${l}" aria-label="${esc(label)}" aria-pressed="${active}" ${copy&&source?'disabled':''}>${copy&&source?'Kilde':(active?'✓ ':'')+(qty||'·')}</button>`;
    });
  }
  return `<div class="bay-sketch"><div class="sketch-title">${esc(r.name)} · ${copy?'Markér mål':'Tryk på et felt'}</div>
    ${pager('Fag',first,r.bays.length)}${pager('Niveau',bottom,height)}
    <div class="bay-grid" style="--cols:${bays.length}">${cells}<span>Fag</span>${bays.map((f,i)=>`<span>${first+i+1}<small>${fmt(f.length)} m</small></span>`).join('')}</div>
    <small>Tal i felterne viser antal dele. Prik betyder tomt.</small></div>`;
}
function positionText(r,bi,li){return `${r.name} · fag ${bi+1} · niveau ${li+1}`;}
function copyPanel(r,rows,b){
  const c=copying,rr=runs().filter(x=>x.bays.length),dest=rr.find(x=>x.id===c.rid);
  const plan=engine().flowCopy(c.source,[...c.indices],[...c.targets.values()]);
  c.preview=plan;
  let count=0;
  const changes=plan.map(({to,side,length,changes})=>`<li><strong>${esc(positionText({name:side},to.bi,to.li))} · ${fmt(length)} m</strong>${changes.map(({part,skip})=>{
    if(!skip)count+=part.qty;
    return `<div class="${skip?'copy-skip':''}">${skip?'Springes over':'Tilføj'} · ${part.qty} × ${esc(partName(part))}${skip?' · '+esc(skip):''}</div>`;
  }).join('')}</li>`).join('');
  return `<section class="card" id="assemblyPanel"><h2>Kopiér delevalg</h2>
    <div class="assembly-context"><strong>Kilde · ${esc(positionText(r,assemblyBay,assemblyLevel))}</strong><span>${c.targets.size} mål · ${count} dele til kopiering</span></div>
    <button data-assembly="closeCopy">Annullér</button><h3 class="spaced">1. Markér dele</h3>
    ${rows.map((a,i)=>{
      const retired=legacyAnchor(a)||catalogPart(a.catalogId)?.discontinued;
      return `<label class="copy-part"><input type="checkbox" data-copy-index="${i}" ${retired?'disabled':''} ${c.indices.has(i)?'checked':''}><span>${a.qty} × ${esc(partName(a))}${a.consoleMm?' · '+a.consoleMm+' mm':''}${retired?' · kan ikke kopieres':''}</span></label>`;
    }).join('')}
    <h3 class="spaced">2. Vælg fag og niveauer</h3>
    <label>Målfacade<select id="copyRun">${rr.map(x=>`<option value="${esc(x.id)}" ${x.id===c.rid?'selected':''}>${esc(x.name)}</option>`).join('')}</select></label>
    ${gridSketch(dest,b,true)}
    <div id="copyPreview" aria-live="polite"><h3>3. Gennemgå ændringer</h3>
    ${!c.indices.size?'Markér delene ved kilden.':!plan.length?'Vælg mindst ét mål.':`<ul>${changes}</ul>`}
    <p>Kompatibilitet er uafklaret. Kontrollér selv mål og anvendelse. Kopieringen ændrer ingen niveauroller.</p></div>
    <div class="row"><button class="primary" data-assembly="confirmCopy" ${count?'':'disabled'}>Bekræft · ${count} dele</button><button data-assembly="closeCopy">Annullér</button></div></section>`;
}
function changePlacement(action,btn,t,rows){
  const {r}=t;
  if(action==='role'){
    const role=btn.dataset.role;
    const result=engine().flowRole(proposal().id,assemblyLevel,role);
    snapshot();
    if(result.building.bosta)data.input.bosta.layers[assemblyLevel].role=role;
    refreshAssembly(result);return;
  }
  if(action==='copy'){
    copying={source:{rid:r.id,bi:assemblyBay,li:assemblyLevel},indices:new Set(),targets:new Map(),rid:r.id,first:assemblyBay,level:assemblyLevel};
    assemblyEdit=-1;render();$('assemblyPanel').scrollIntoView();return;
  }
  if(action==='confirmCopy'){
    const c=copying;
    const result=engine().flowCopy(c.source,[...c.indices],[...c.targets.values()],c.preview);
    assemblyNotice='Dele kopieret til '+c.preview.filter(t=>t.changes.some(x=>!x.skip)).length+' placeringer.';
    copying=null;snapshot();refreshAssembly(result);$('assemblyPanel').scrollIntoView();return;
  }
  if(action==='closeCopy'){copying=null;render();$('assemblyPanel').scrollIntoView();return;}
  if(action==='page'||action==='copyPage'){
    const x=+btn.dataset.at,bays=btn.dataset.axis==='Fag';
    if(copying)copying[bays?'first':'level']=x;
    else if(bays)assemblyBay=x;
    else {
      assemblyLevel=x;
      const first=Math.floor(assemblyBay/4)*4;
      if(r.bays[assemblyBay].ys.length<=x)assemblyBay=r.bays.findIndex((f,i)=>i>=first&&i<first+4&&f.ys.length>x);
    }
  }else{
    const bi=+btn.dataset.bay,li=+btn.dataset.level;
    if(action==='cell'){explicitTarget=true;missingTarget=false;assemblyBay=bi;assemblyLevel=li;}
    if(action==='target'){
      const c=copying,key=locationKey(c.rid,bi,li);
      if(!c.targets.delete(key))c.targets.set(key,{rid:c.rid,bi,li});
    }
  }
  assemblyEdit=-1;redrawAssembly();
}
function redrawAssembly(){
  const scroll=root.scrollTop;render();root.scrollTop=scroll;
}
root.addEventListener('change',e=>{
  if(!copying)return;
  if(e.target.id==='copyRun'){copying.rid=e.target.value;copying.first=copying.level=0;}
  else if(e.target.dataset.copyIndex!==undefined){
    const i=+e.target.dataset.copyIndex;
    if(e.target.checked)copying.indices.add(i);else copying.indices.delete(i);
  }else return;
  redrawAssembly();
});
