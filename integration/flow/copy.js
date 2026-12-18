// Plan and commit use the same live rows. No target may be merged or overwritten.
function flowLocation(project,id,loc){
  const r=project.runs.find(x=>x.buildingId===id&&x.id===loc.rid);
  const bay=Number.isInteger(loc.bi)&&r?.bays[loc.bi];
  if(!bay||!Number.isInteger(loc.li)||loc.li<0||loc.li>=bay.ys.length)
    throw Error('Placeringen findes ikke længere. Vælg fag og niveau igen.');
  return {r,bay,rows:bay.parts?.[loc.li]?.added||[]};
}
function flowCopyConflict(a,bay){
  const item=catalogPart(a.catalogId);
  if(item?.discontinued||legacyName(a.name))return 'Udgået';
  if(!profile.anchors.includes(a.catalogId)&&/anker/i.test(a.name.replace(/\bplanker\b/gi,'')))return 'Vælg et røranker fra kataloget';
  if(a.catalogId!=null&&!item)return 'Ukendt katalog-ID';
  const mm=Math.round(bay.length*1000);
  // Preserve the historic length fallback, including nominal values. No installation approval.
  if(item?.deckLength&&mm!==item.deckLength)
    return 'Dækkets '+item.deckLength+' mm afviger fra fagets '+mm+' mm';
  if(item?.braceLengths.length&&(a.slot==='brace'||item.label.startsWith('Diagonaler'))&&!item.braceLengths.includes(mm))
    return 'Afviger fra firmaets angivne faglængde for afstivning';
  return '';
}
Object.assign(window.caseEngine,{
  flowCopy(source,indices,targets,confirmed=null){
    const id=flowDraft?.proposal?.id;
    const b=p.buildings.find(b=>b.id===id);
    if(!b||JSON.stringify(b)!==flowDraft.proposal.building)throw Error('Forslaget er ændret. Åbn kopieringen igen.');
    const {rows}=flowLocation(p,id,source);
    const chosen=[...new Set(indices)].map(i=>{
      if(!Number.isInteger(i)||!rows[i])throw Error('Kilden er ændret.');
      return rows[i];
    });
    const key=t=>JSON.stringify([t.rid,t.bi,t.li]);
    const seen=new Set([key(source)]),plan=[];
    for(const to of targets){
      if(seen.has(key(to)))continue;
      seen.add(key(to));
      const dest=flowLocation(p,id,to);
      const changes=chosen.map(part=>({part,skip:dest.rows.length?'Der er allerede dele på målet':flowCopyConflict(part,dest.bay)}));
      plan.push({to,side:dest.r.name,length:dest.bay.length,changes});
    }
    if(confirmed===null)return M.copy(plan);
    if(JSON.stringify(plan)!==JSON.stringify(confirmed))throw Error('Forhåndsvisningen er ændret. Vælg målene igen.');
    const next=M.copy(p),building=next.buildings.find(x=>x.id===id);
    let count=0;
    for(const {to,changes} of plan){
      const added=changes.filter(c=>!c.skip).map(c=>currentChoice(M.copy(c.part)));if(!added.length)continue;
      const {r}=flowLocation(p,id,to);
      const side=building.sides.find(s=>s.id===r.id);
      // Materialise a run once, even when several of its levels are selected.
      side.manual??=r.bays.map(f=>({length:f.length,brace:f.brace,parts:M.copy(f.parts||{})}));
      const edits=side.manual[to.bi].parts??={};
      edits[to.li]=flowManualRule(r,added);
      if(!ScaffoldParts.valid(edits))throw Error('Kopieringen har ugyldige dele.');
      count++;
    }
    if(!count)throw Error('Ingen dele kan kopieres til de valgte mål.');
    BuildingPlan.apply(next,next.buildings);
    return flowCommit(next,building);
  },
  flowRole(id,li,role){
    const next=M.copy(p),b=next.buildings.find(x=>x.id===id);
    if(!b||!Number.isInteger(li)||!next.runs.some(r=>r.buildingId===id&&r.bays.some(bay=>li>=0&&li<bay.ys.length))||!['work','assembly'].includes(role))throw Error('Vælg et niveau og en rolle.');
    if(b.bosta)b.bosta.layers[li].role=role;
    else (b.flowRoles??={})[li]=role;
    BuildingPlan.apply(next,next.buildings);
    return flowCommit(next,b);
  },
  // Follow the engine's single native transaction. Never rewind across unrelated edits.
  flowHistory(back,from,to){
    const src=back?undo:redo,id=from?.id||to?.id;
    const matches=(project,proposal)=>JSON.stringify(project.buildings?.find(b=>b.id===id))===proposal?.building;
    if(!src.length||!matches(p,from)||!matches(JSON.parse(src.at(-1)),to))
      throw Error('Fagplanen er ændret uden for dette trin. Ingen valg er overskrevet.');
    history(back);
  }
});
