// One read-only projection of registered rows. It never writes a packing quantity.

const packPendingTitle='Til afklaring · ikke med i totalen';
const packClean=s=>String(s??'').replace(/[\r\n\t]+/g,' ').trim();
let packScope='all',packText='';

function packingPart(a){
  const item=catalogPart(a.catalogId);
  // Older free entries have no catalogue ID. Keep the full variant and its use separate.
  const key=a.catalogId||'custom:'+JSON.stringify([a.name,a.spec,a.slot,a.consoleMm]);
  const spec=a.catalogId==null&&a.spec&&a.spec!=='Manuelt valgt'?' · '+packClean(a.spec):'';
  const name=packClean(partName(a))+spec;
  const source=item?.sourcePage?profile.source.filename+' · side '+item.sourcePage:
    item?profile.measurementSources[item.dimensions.physical.length.sourceId]?.title:'Manuelt registreret';
  const status=catalogIssue(a)?catalogIssue(a)+' · til afklaring':item?.dimensions.physical.length.valueMm!=null&&item?.dimensions.physical.width.valueMm!=null
    ?'Firmaoplyste mål':'Mål ikke verificeret';
  return {key,name,status,source,issue:catalogIssue(a),detail:item?.verification};
}
function packGroup(key,label){return {key,label,total:0,parts:new Map()};}
function addPlacement(group,a,where){
  const part=packingPart(a);
  if(!group.parts.has(part.key))group.parts.set(part.key,{...part,qty:0,locations:[]});
  const row=group.parts.get(part.key);
  row.qty+=a.qty;group.total+=a.qty;
  row.locations.push(where+' · '+a.qty+' stk.'+(a.consoleMm?' · konsol '+a.consoleMm+' mm':''));
}
function packingProjects(){
  const active=engine().active(),saved=engine().snapshot();
  // Substitute the live plan in place. Its saved snapshot is not a second plan.
  const projects=saved?.projects.map(p=>p.id===active.id?active:p)||[];
  if(!projects.some(p=>p.id===active.id))projects.push(active);
  return {active,projects};
}
function packingReport({active,projects}){
  const all=packGroup('all','Hele sagen'),free=packGroup('free','Uden facadetilknytning');
  const groups=[all],pending=[],legacy=[];
  const title=packClean(!proposal()&&!data.input.length&&projects.some(p=>p.runs.length)?projects[0].title:data.input.name)||'Unavngivet sag';
  const many=projects.reduce((n,p)=>n+(p.buildings?.length||0),0)>1;
  for(const [pi,project] of projects.entries()){
    const prefix=projects.length>1?'Plan '+(pi+1)+' · '+packClean(project.title)+' · ':'';
    const buildings=new Map((project.buildings||[]).map(b=>[b.id,b]));
    const context=b=>{
      if(!many||!b)return prefix;
      const name=packClean(b.name);
      const same=project.buildings.filter(other=>packClean(other.name)===name);
      return prefix+name+(same.length>1?' ('+(same.indexOf(b)+1)+')':'')+' · ';
    };
    for(const b of buildings.values()){
      for(const x of b.flowReview||[]){
        const f=x.from;
        pending.push({part:packingPart(x.part),qty:x.part.qty,reason:packClean(x.reason),
          where:context(b)+[packClean(f.side),'fag '+f.bay+' ('+fmt(f.length)+' m)','niveau '+f.level,'kote '+fmt(f.elevation)+' m'].join(' · '),
          editable:project.id===active.id&&b.id===proposal()?.id});
      }
    }
    // Historical packing-only extras have no bay. Do not mix them with placed choices.
    for(const e of project.extras||[])legacy.push(prefix+e.qty+' × '+packingPart(e).name);
    for(const r of project.runs){
      const b=buildings.get(r.buildingId);
      const label=context(b)+packClean(r.name);
      const group=b?packGroup(JSON.stringify([project.id,r.id]),label):free;
      if(b)groups.push(group);
      r.bays.forEach((bay,bi)=>{
        const levels=bay.ys?.length??r.stack?.ys?.length??r.levels;
        for(const [li,rule] of Object.entries(bay.parts||{})){
          const where=(b?'':'Uden facade · ')+label+' · fag '+(bi+1)+' · niveau '+(+li+1);
          for(const a of rule.added||[]){
            if(+li>=levels){
              pending.push({part:packingPart(a),qty:a.qty,where,reason:'Niveauet findes ikke længere i den gamle fagplan.'});
              continue;
            }
            addPlacement(group,a,where);addPlacement(all,a,where);
          }
        }
      });
    }
  }
  if(free.total)groups.push(free);
  const scope=groups.find(g=>g.key===packScope)||all;
  const issues=[...all.parts.values()].filter(row=>row.issue);
  return {title,groups,scope,pending,legacy,issues};
}
function packingText({title,scope,pending,legacy,issues}){
  const lines=['Pakkeliste · '+title,scope.label];
  if(scope.total){
    lines.push('I alt '+scope.total+' stk.','');
    for(const row of scope.parts.values())lines.push(row.qty+' × '+row.name+' · '+row.status);
  }else lines.push('Ingen dele valgt');
  if(pending.length){
    lines.push('',packPendingTitle,'Gælder hele sagen · '+pending.length+' valg');
    for(const x of pending)lines.push(x.qty+' × '+x.part.name+' · tidligere '+x.where);
  }
  if(issues.length)lines.push('',catalogWarning,...issues.map(x=>x.name+' · '+x.qty+' stk.'));
  if(legacy.length)lines.push('','Ældre tillæg uden placering · hele sagen · ikke med i totalen',...legacy);
  return lines.join('\n');
}
const catalogWarning='Til afklaring · hele sagen har ukendte eller udgåede dele. Placerede antal er medregnet. Listen er ikke komplet.';
function packingReview(pending){
  if(!pending.length)return '';
  return `<section class="notice" id="assemblyReview"><h2>${packPendingTitle}</h2>
    <p role="status"><strong>Hele sagen · ${pending.length} uafklarede valg</strong><br>Disse valg er ikke medregnet i Pakning.</p>
    ${pending.some(x=>x.editable)?'<button data-step="1" data-pack-review>Afklar i Stillads →</button>':''}
    <details><summary>Vis tidligere placeringer (${pending.length})</summary><ul>${pending.map(x=>`<li><strong>${x.qty} × ${esc(x.part.name)}</strong><br>${esc(x.where)}<small>${esc(x.reason)}</small></li>`).join('')}</ul></details></section>`;
}
function manualPacking(plans=packingProjects()){
  const report=packingReport(plans),{title,scope,groups,pending,legacy}=report;
  packText=packingText(report);
  const rows=[...scope.parts.values()].map(row=>`<tr data-part-id="${esc(row.key)}"><td>
    <strong class="pack-name">${esc(row.name)}</strong><small>${esc(row.status)}</small>
    <details><summary>Vis placeringer (${row.locations.length})</summary>
      <ul>${row.locations.map(s=>`<li>${esc(s)}</li>`).join('')}</ul>
      <small>${esc(row.source)}${row.detail?'<br>'+esc(row.detail):''}</small>
    </details></td><td class="part-total">${row.qty}</td></tr>`).join('');
  return `<section id="packOverview" class="card">
    <div class="kicker">3 / Pakning</div><h1>${esc(title)}</h1>
    <div id="packScopes" role="group" aria-label="Vis hele sagen eller en facade">${groups.map(g=>`<button data-pack-scope="${esc(g.key)}" aria-pressed="${scope===g}"><span>${esc(g.label)}</span><b>${g.total}</b></button>`).join('')}</div>
    ${report.issues.length?`<p class="notice" role="status">${catalogWarning}</p>`:''}
    ${packingReview(pending)}
    <div id="manualPacking"><h2>${esc(scope.label)}</h2>
      ${scope.total?`<p><strong id="packTotal">${scope.total} stk.</strong> · ${scope.parts.size} ${scope.parts.size===1?'variant':'varianter'}</p>`:'<p>Ingen dele valgt</p>'}
      <button class="primary" data-pack-copy>Kopiér pakkeliste</button>
      <div id="packFeedback" role="status"></div>
      ${rows?`<table><thead><tr><th>Delvariant</th><th>Antal</th></tr></thead><tbody>${rows}</tbody></table>`:''}
    </div>
    ${legacy.length?`<details id="packingLegacy"><summary>Ældre tillæg uden placering · hele sagen · ikke med i totalen</summary><ul>${legacy.map(line=>`<li>${esc(line)}</li>`).join('')}</ul></details>`:''}
    <small>Kun registrerede dele på fag og niveauer. Pakkeoverblikket er ikke en godkendt montageplan.</small>
  </section>`;
}
function packing(){
  packText='';
  const plans=packingProjects(),proposalData=proposal();
  const blocked=proposalData&&(proposalData.signature!==signature()||
    !plans.projects.some(p=>p.buildings?.some(b=>b.id===proposalData.id&&JSON.stringify(b)===proposalData.building)));
  return `${blocked?'<h1>Pakning</h1>'+results(true)+'<button data-step="1">Til Stillads →</button>':manualPacking(plans)}
    ${!blocked&&!stale()?`<details class="card" id="packGeometry"><summary>Fag, dæklag og faglige forbehold · ${esc(data.input.name)}</summary>${results(true)}</details>`:''}
    <button data-action="export">Hent hele sagen · redigérbar HTML</button>`;
}
async function copyPacking(){
  const feedback=$('packFeedback'),text=packText;
  if(!feedback||!text)return;
  try{
    await navigator.clipboard.writeText(text);
    feedback.textContent='Pakkelisten er kopieret.';
  }catch{
    if(!feedback.isConnected)return;
    feedback.innerHTML='<label>Kopiér selv den markerede tekst<textarea id="packFallback" rows="8" readonly></textarea></label>';
    const field=$('packFallback');field.value=text;field.focus();field.select();
  }
}
