// Choices live on native bays and levels. The catalogue only supplies labels.
let assemblyRun='',assemblyBay=0,assemblyLevel=0,assemblyEdit=-1,assemblyQuery='';
let assemblyForm={id:profile.initial,name:'',qty:'1',slot:'auto',consoleMm:''};
function partName(a){
  const name=a.name||catalogPart(a.catalogId)?.label||a.catalogId;
  if(legacyAnchor(a))return profile.legacyName+' (udgået)';
  const issue=catalogIssue(a);
  return issue?name+' ('+issue.toLowerCase()+' · til afklaring)':name;
}
// Native runs have side IDs. A bay and a level are addressed by their
// indices within that run. Never clamp a missing selection onto a neighbour.
let missingTarget=false,explicitTarget=false;
function assemblyTarget(){
  const rr=runs().filter(r=>r.bays.length);
  if(!assemblyRun&&rr.length)assemblyRun=rr[0].id;
  const r=rr.find(r=>r.id===assemblyRun),bay=r?.bays[assemblyBay];
  if(missingTarget||!Number.isFinite(bay?.ys[assemblyLevel]))return null;
  return {r,bay};
}
// A regenerated run can reuse an index even though the old bay is gone.
// Match the same footprint and elevation, as in flowReconcile.
function trackTarget(before,after){
  if(missingTarget)return;
  // Until a user picks a location or registers parts, the first cell is
  // only the initial cursor. It must not block a new building proposal.
  if(!explicitTarget){assemblyRun='';assemblyBay=assemblyLevel=0;return;}
  if(!before)return;
  const r=after.find(x=>x.id===before.r.id);
  const mm=n=>Math.round(n*1000);
  const start=before.r.bays.slice(0,assemblyBay).reduce((sum,f)=>sum+mm(f.length),0);
  const elevation=mm(before.bay.ys[assemblyLevel]);
  let pos=0;
  const bi=r?.bays.findIndex(f=>{
    const same=pos===start&&mm(f.length)===mm(before.bay.length);
    pos+=mm(f.length);return same;
  });
  const li=r?.bays[bi]?.ys.findIndex(y=>mm(y)===elevation);
  if(!(li>=0)){
    missingTarget=true;assemblyBay=assemblyLevel=0;
  }else{
    assemblyBay=bi;assemblyLevel=li;
  }
}
function chooseRun(id){
  assemblyRun=id;assemblyBay=0;missingTarget=false;explicitTarget=true;
  if(!Number.isFinite(runs().find(r=>r.id===id)?.bays[0]?.ys?.[assemblyLevel]))assemblyLevel=0;
  assemblyEdit=-1;copying=null;assemblyNotice='';
}
function missingPanel(){
  const rr=runs().filter(r=>r.bays.length);
  const r=rr.find(r=>r.id===assemblyRun);
  return `<section class="card" id="assemblyPanel"><p class="notice" role="status">Det valgte fag eller niveau findes ikke længere. Vælg et nyt felt.</p>
    <label>Facade<select id="assemblyRun"><option value="" disabled ${r?'':'selected'}>Vælg facade</option>${rr.map(x=>`<option value="${esc(x.id)}" ${r===x?'selected':''}>${esc(x.name)}</option>`).join('')}</select></label>
    ${r?gridSketch(r,JSON.parse(proposal().building)):''}</section>`;
}
function partOptions(){
  const query=assemblyQuery.trim().toLocaleLowerCase('da-DK');
  if(query.trim()==='anker'){
    return profile.items.filter(i=>!i.discontinued&&profile.anchors.includes(i.id))
      .map(i=>`<option value="${i.id}" ${i.id===assemblyForm.id?'selected':''}>${esc(i.displayName)}</option>`).join('');
  }
  const selected=assemblyEdit>=0&&assemblyForm.id!=='custom'&&catalogIssue({catalogId:assemblyForm.id})
    ? `<option value="${esc(assemblyForm.id)}" disabled selected>${esc(assemblyForm.name)} · til afklaring</option>`:'';
  return selected+profile.items.filter(i=>!i.discontinued&&([i.label,i.displayName,...i.aliases].join(' ').toLocaleLowerCase('da-DK').includes(query))).map(i=>`<option value="${esc(i.id)}" ${i.id===assemblyForm.id?'selected':''}>${esc(i.displayName)}</option>`).join('')+`<option value="custom" ${assemblyForm.id==='custom'?'selected':''}>Egen del / variant</option>`;
}
function assemblyReview(pack=false){
  const pending=engine().active().buildings.find(b=>b.id===proposal()?.id)?.flowReview||[];if(!pending.length)return '';
  return `<section id="assemblyReview" class="notice"><h2>${pending.length} delevalg kræver stillingtagen</h2><p>Valgene er gemt her og er <strong>ikke medregnet i Pakning</strong>. Flyt hvert valg til et valgt fag/niveau eller fjern det udtrykkeligt. Ingen del er erstattet.</p>${pack?'<button data-step="1">Gå til Stillads og afklar valgene</button>':''}<ul>${pending.map(x=>`<li><strong>${x.part.qty} × ${esc(partName(x.part))}</strong><br>${esc(x.from.side)} · fag ${x.from.bay} (${fmt(x.from.length)} m) · niveau ${x.from.level}, kote ${fmt(x.from.elevation)} m.<br>${esc(x.reason)}${pack?'':`<div class="row"><button data-assembly="place" data-review="${esc(x.id)}">Placér på valgt fag / niveau…</button><button data-assembly="discard" data-review="${esc(x.id)}">Fjern dette valg…</button></div>`}</li>`).join('')}</ul></section>`;
}
function assemblyPanel(){
  if(!proposal()||stale())return '';
  const t=assemblyTarget();
  if(!t&&runs().some(r=>r.bays.length))return missingPanel();
  if(!t)return '<p>Ingen aktive fag. Vælg sider og lav et forslag for at placere eventuelle gemte delevalg.</p>';
  const {r,bay}=t,rows=bay.parts?.[assemblyLevel]?.added||[];
  const building=JSON.parse(proposal().building),role=roleAt(r,assemblyLevel,building);
  if(copying)return copyPanel(r,rows,building);
  return `<section class="card" id="assemblyPanel"><h2>Sammensæt fag</h2><div class="assembly-context" role="status"><button data-assembly="jump">Dele ↕</button><strong>${esc(r.name)} · fag ${assemblyBay+1} · ${fmt(bay.length)} m</strong><span>Niveau ${assemblyLevel+1} · kote ${fmt(bay.ys[assemblyLevel])} m · ${roleTitle(role)}</span></div>
  ${assemblyNotice?`<p class="notice good" role="status">${esc(assemblyNotice)}</p>`:''}
  <div class="pickers"><label>Facade<select id="assemblyRun">${runs().filter(r=>r.bays.length).map(r=>`<option value="${esc(r.id)}" ${r.id===assemblyRun?'selected':''}>${esc(r.name)}</option>`).join('')}</select></label><label>Fag<select id="assemblyBay">${r.bays.map((b,i)=>`<option value="${i}" ${i===assemblyBay?'selected':''}>${i+1} · ${fmt(b.length)} m</option>`).join('')}</select></label><label>Niveau<select id="assemblyLevel">${bay.ys.map((y,i)=>`<option value="${i}" ${i===assemblyLevel?'selected':''}>${i+1} · ${fmt(y)} m</option>`).join('')}</select></label></div>
  ${gridSketch(r,building)}
  ${gablePanel(r)}
  <div class="role-pair">${['work','assembly'].map(k=>`<button data-assembly="role" data-role="${k}" aria-pressed="${role===k}">${roleTitle(k)}</button>`).join('')}</div>
  <small>Rollen gælder niveau ${assemblyLevel+1} på alle facader. Den ændrer ingen dele.</small>
  <div class="row spaced"><button data-assembly="copy" ${rows.length?'':'disabled'}>Kopiér delevalg</button><button data-view="front" data-run="${esc(r.id)}">Opstalt</button><button data-view="side">Fra siden</button></div>
  <div class="row spaced"><button data-action="undo" ${undo.length?'':'disabled'}>Fortryd</button><button data-action="redo" ${redo.length?'':'disabled'}>Gendan</button></div>
  <details><summary>Ret faglængde eller fjern faget</summary><label>Ny faglængde<select id="assemblyLength">${JSON.parse(proposal().building).catalog.map(n=>`<option value="${n}" ${n===bay.length?'selected':''}>${fmt(n)} m</option>`).join('')}</select></label><div class="row spaced"><button data-assembly="resize">Ret faglængde</button><button data-assembly="deleteBay">Fjern dette fag…</button></div><small>Uberørte fag beholder deres dele. Berørte valg gemmes til din stillingtagen.</small></details>
  <h3 id="assemblyList">Valgt på dette niveau · ${rows.reduce((n,a)=>n+a.qty,0)} dele</h3><small>${esc(positionText(r,assemblyBay,assemblyLevel))} · ${roleTitle(role)}</small><ul class="assembly-rows">${rows.map((a,i)=>`<li><span><strong>${a.qty} × ${esc(partName(a))}</strong><small>${a.slot==='brace'?'Afstivning':a.slot==='deck'?'Dæk':''}${sideSummary(a)}</small></span><div class="row"><button data-assembly="edit" data-index="${i}" aria-label="Ret ${esc(partName(a))}">Ret</button><button data-assembly="remove" data-index="${i}" aria-label="Fjern ${esc(partName(a))}">Fjern</button></div></li>`).join('')||'<li>Ingen konkrete dele valgt endnu.</li>'}</ul>
  <h3 id="assemblyComposer">${assemblyEdit>=0?'Ret valgt del':'Tilføj del'}</h3><label>Find del<input id="assemblySearch" type="search" value="${esc(assemblyQuery)}" placeholder="Fx anker, halvdæk eller 190"></label>
  <label>${profile.synthetic?'Syntetisk testdel':'Del fra firmaets katalog'}<select id="assemblyPart">${partOptions()}</select></label><label id="assemblyNameRow" ${assemblyForm.id==='custom'?'':'hidden'}>Delens navn og variant<input id="assemblyName" maxlength="70" value="${esc(assemblyForm.name)}"></label>
  <label class="spaced">Antal<input id="assemblyQty" type="number" min="1" max="1000" inputmode="numeric" value="${esc(assemblyForm.qty)}"></label><details id="partOptions"><summary>Anvendelse og mål fra siden</summary><div class="grid"><label>Brug som<select id="assemblySlot">${[['auto','Efter deltype'],['brace','Afstivning / diagonal'],['guard','Rækværk'],['deck','Dæk'],['toe','Fodspark'],['screen','Kanthæk'],['endguard','Enderækværk'],['endtoe','Endefodspark'],['extra','Øvrig del']].map(([v,n])=>`<option value="${v}" ${v===assemblyForm.slot?'selected':''}>${n}</option>`).join('')}</select></label><label>Konsoldybde (mm)<input id="assemblyConsole" inputmode="numeric" value="${esc(assemblyForm.consoleMm)}"></label></div>
    ${sideFields(assemblyForm,bay.parts?.[assemblyLevel])}</details>
  <div class="row"><button data-assembly="add" class="primary spaced">${assemblyEdit>=0?'Gem rettelse':'Tilføj del'}</button>${assemblyEdit>=0?'<button data-assembly="cancel">Annullér rettelse</button>':''}</div>
  ${profile.braceHelp?`<button data-assembly="brace" class="spaced">Indsæt firmaets afstivning</button><small>${esc(profile.braceHelp)}</small>`:''}
  <p class="muted">Rammer, dæk, rækværk, konsoller og ankere vælges særskilt. Modellens standardsymboler er ikke en komplet komponentliste. ${esc(profile.anchorHelp||'')}</p></section>`;
}
function refreshAssembly(result){
  assemblyEdit=-1;copying=null;
  if(result){data.proposal.building=JSON.stringify(result.building);data.proposal.signature=signature();}
  else data.proposal.building=JSON.stringify(engine().active().buildings.find(b=>b.id===proposal().id));
  store();const scroll=root.scrollTop;render();root.scrollTop=scroll;
}
function saveAssembly(rows,edited){const t=assemblyTarget();engine().flowSetAssembly(t.r.id,assemblyBay,assemblyLevel,rows,edited,$('wallShift').value);snapshot();assemblyEdit=-1;if(assemblyForm.id!=='custom'&&catalogIssue({catalogId:assemblyForm.id}))assemblyForm.id=profile.anchors[0]||profile.initial;refreshAssembly();}
function rememberAssembly(){for(const [id,key] of [['assemblyPart','id'],['assemblyName','name'],['assemblyQty','qty'],['assemblySlot','slot'],['assemblyConsole','consoleMm'],['consoleDirection','consoleDirection'],['deckSeat','deckSeat'],['deckInset','deckInsetMm'],['deckWidth','deckWidthMm']])if($(id))assemblyForm[key]=$(id).value;}
root.addEventListener('input',e=>{
  if(e.target.id==='assemblySearch'){assemblyQuery=e.target.value;
    const select=$('assemblyPart');select.innerHTML=partOptions();
    if(assemblyQuery.trim()&&select.value!==assemblyForm.id)select.selectedIndex=-1;
    $('assemblyNameRow').hidden=select.value!=='custom';return;}
  if(['assemblyName','assemblyQty','assemblyConsole','deckInset','deckWidth'].includes(e.target.id))rememberAssembly();
});
root.addEventListener('change',e=>{
  if(['assemblyPart','assemblySlot','consoleDirection','deckSeat'].includes(e.target.id)){
    if(e.target.id==='assemblyPart'&&assemblyForm.id!==e.target.value){
      $('assemblySlot').value='auto';$('assemblyConsole').value='';
      for(const field of ['deckSeat','deckInset','deckWidth','consoleDirection'])$(field).value='';
    }
    rememberAssembly();updateSideFields();$('assemblyNameRow').hidden=assemblyForm.id!=='custom';}
  if(['assemblyRun','assemblyBay','assemblyLevel'].includes(e.target.id)){
    explicitTarget=true;assemblyNotice='';rememberAssembly();assemblyEdit=-1;if(assemblyForm.id!=='custom'&&catalogIssue({catalogId:assemblyForm.id}))assemblyForm.id=profile.anchors[0]||profile.initial;
    if(e.target.id==='assemblyRun')chooseRun(e.target.value);
    if(e.target.id==='assemblyBay')assemblyBay=+e.target.value;
    if(e.target.id==='assemblyLevel')assemblyLevel=+e.target.value;
    const scroll=root.scrollTop;render();root.scrollTop=scroll;
  }
});
root.addEventListener('click',e=>{
  const btn=e.target.closest('[data-assembly]');if(!btn)return;message='';assemblyNotice='';
  try{
    const t=assemblyTarget(),action=btn.dataset.assembly;
    if(action==='jump'){
      const list=$('assemblyList');
      (list.getBoundingClientRect().top>200?list:$('assemblyPanel')).scrollIntoView();return;
    }
    if(['place','discard'].includes(action)){
      const item=JSON.parse(proposal().building).flowReview.find(x=>x.id===btn.dataset.review);
      if(action==='place'&&!t)throw Error('Opret eller vælg et fag først.');
      if(action==='place')explicitTarget=true;
      const destination=action==='place'?`${t.r.name}, fag ${assemblyBay+1}, niveau ${assemblyLevel+1}`:'fjernes fra sagen';
      if(!confirm(`${item.part.qty} × ${partName(item.part)}: ${action==='place'?'placér på '+destination:destination}?`))return;
      const result=engine().flowResolve(item.id,proposal().id,action==='place'?{rid:t.r.id,bi:assemblyBay,li:assemblyLevel}:null);snapshot();refreshAssembly(result);return;
    }
    if(!t&&['cell','page'].includes(action)){
      const r=runs().find(x=>x.id===assemblyRun);
      if(r)changePlacement(action,btn,{r},[]);
      return;
    }
    if(!t)throw Error('Vælg et fag først.');
    explicitTarget=true;
    const rows=clone(t.bay.parts?.[assemblyLevel]?.added||[]);
    if(['role','page','cell','copy','target','copyPage','closeCopy','confirmCopy'].includes(action)){
      changePlacement(action,btn,t,rows);return;
    }
    if(['resize','deleteBay'].includes(action)){
      if(action==='deleteBay'&&!confirm(`Fjern ${t.r.name}, fag ${assemblyBay+1}? Dets dele gemmes til din stillingtagen.`))return;
      const result=engine().flowEditBay(t.r.id,assemblyBay,action==='deleteBay'?null:Number($('assemblyLength').value));
      if(action==='deleteBay'){missingTarget=true;assemblyBay=assemblyLevel=0;}
      snapshot();result.building.sides.forEach((s,i)=>{if(s.manual)data.input.sides[i].manual=s.manual.map(b=>String(b.length).replace('.',',')).join(';');data.input.selected[i]=s.on;});
      assemblyEdit=-1;refreshAssembly(result);$('assemblyReview')?.scrollIntoView({block:'start'});return;
    }
    if(action==='edit'){assemblyEdit=+btn.dataset.index;const a=rows[assemblyEdit];assemblyQuery='';assemblyForm={id:a.catalogId||'custom',name:a.name,qty:String(a.qty),slot:a.slot,consoleMm:String(a.consoleMm||''),consoleDirection:a.consoleDirection==='unknown'?'':a.consoleDirection||(a.consoleMm?'in':''),deckSeat:a.deckSeat||'',deckInsetMm:a.deckInsetMm??'',deckWidthMm:a.deckWidthMm??''};render();$('assemblyComposer').scrollIntoView({block:'center'});return;}
    if(action==='cancel'){assemblyEdit=-1;if(assemblyForm.id!=='custom'&&catalogIssue({catalogId:assemblyForm.id}))assemblyForm.id=profile.anchors[0]||profile.initial;render();return;}
    if(action==='remove')rows.splice(+btn.dataset.index,1);
    if(action==='add'){
      if(!$('assemblyPart').value)throw Error('Vælg en del før du gemmer.');
      rememberAssembly();const f=assemblyForm,a={catalogId:f.id==='custom'?null:f.id,name:f.id==='custom'?f.name.trim():null,qty:Number(f.qty),slot:f.slot,consoleMm:f.consoleMm.trim()?Number(f.consoleMm):null};
      if(f.consoleDirection)a.consoleDirection=f.consoleDirection;
      else if(a.consoleMm&&!isDeckForm(f))a.consoleDirection='unknown';
      if(f.deckSeat)a.deckSeat=f.deckSeat;
      for(const k of ['deckInsetMm','deckWidthMm'])if(String(f[k]??'').trim())a[k]=Number(f[k]);
      if(assemblyEdit>=0)rows[assemblyEdit]=a;else rows.push(a);
    }
    if(action==='brace'){
      const labels=profile.bracing[String(Math.round(t.bay.length*1000))];if(!labels)throw Error('Vælg afstivning manuelt til denne faglængde.');
      for(const label of labels){const part=profile.items.find(i=>i.label===label),slot=label===profile.braceAccessory?'extra':'brace';if(!rows.some(a=>a.catalogId===part.id&&a.slot===slot))rows.push({catalogId:part.id,qty:1,slot});}
    }
    saveAssembly(rows,action==='add'?assemblyEdit:-1);
  }catch(err){message=err.message;const scroll=root.scrollTop;render();root.scrollTop=scroll;$('flowError').scrollIntoView({block:'nearest'});}
});
