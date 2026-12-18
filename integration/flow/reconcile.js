// Reconcile explicit user choices only. This never selects installation components.
function flowResult(next,b){return {id:b.id,runs:M.copy(next.runs.filter(r=>r.buildingId===b.id)),building:M.copy(b)};}
function flowCommit(next,b){
  if(!M.validProject(next))throw Error('Ændringen kunne ikke valideres. Dine valg er ikke ændret.');
  const draft=structuredClone(flowDraft);
  if(draft?.proposal?.id===b.id)draft.proposal.building=JSON.stringify(b);
  const checked=validFlow(draft);
  if(commit(()=>{p=next;flowDraft=checked;},{fit:true})===false)throw Error('Ændringen kunne ikke gemmes.');
  return flowResult(next,b);
}
// Role labels describe the level and never affect placement or component quantities.
function layerKey(l){return l?JSON.stringify({...l,role:null}):'';}
function flowReconcile(next,old,b,explicit=null){
  const before=p.runs.filter(r=>r.buildingId===b.id),after=next.runs.filter(r=>r.buildingId===b.id);
  b.flowReview=M.copy(old?.flowReview||[]);
  const eq=(x,y)=>Math.abs(x-y)<.00001;
  for(const r of before){
    const nr=after.find(x=>x.id===r.id),side=b.sides.find(s=>s.id===r.id);
    let offset=0;
    r.bays.forEach((bay,bi)=>{
      const start=offset;offset+=bay.length;
      let ni=-1;
      if(nr){
        if(explicit?.rid===r.id)ni=explicit.oldIndices.indexOf(bi);
        else {let at=0;ni=nr.bays.findIndex(nb=>{const hit=eq(at,start)&&eq(nb.length,bay.length);at+=nb.length;return hit;});}
      }
      const nb=nr?.bays[ni];
      const geometry=nb&&eq(nb.length,bay.length)&&eq(r.width,nr.width)&&eq(r.plan.start,nr.plan.start)&&eq(old.gap,b.gap)&&old.align===b.align&&old.shape===b.shape;
      for(const [li,rule] of Object.entries(bay.parts||{})){
        const level=nb?.ys.findIndex(y=>eq(y,bay.ys[+li]))??-1;
        const sameLayer=layerKey(r.controlLevels?.[+li])===layerKey(nr?.controlLevels?.[level]);
        if(geometry&&level>=0&&sameLayer){
          if(!side.manual)side.manual=nr.bays.map(f=>({length:f.length,brace:f.brace,parts:{}}));
          side.manual[ni].parts||={};side.manual[ni].parts[level]=M.copy(rule);
        }else for(const part of rule.added||[]){
          b.flowReview.push({id:crypto.randomUUID(),part:M.copy(part),from:{side:r.name,bay:bi+1,length:bay.length,level:+li+1,elevation:bay.ys[+li]},reason:!nb?'Faget er fjernet eller kan ikke genfindes entydigt.':!eq(nb.length,bay.length)?'Faglængden er ændret.':level<0||!sameLayer?'Niveau eller lagindstillinger er ændret.':'Fagets geometri eller placering er ændret.'});
        }
      }
    });
  }
  BuildingPlan.apply(next,next.buildings);
}
function flowReviewValid(b){return b.flowReview===undefined||Array.isArray(b.flowReview)&&b.flowReview.length<=4000&&b.flowReview.every(x=>x&&typeof x.id==='string'&&x.id.length<100&&x.from&&typeof x.from.side==='string'&&x.from.side.length<100&&['bay','length','level','elevation'].every(k=>Number.isFinite(x.from[k]))&&typeof x.reason==='string'&&x.reason.length<300&&ScaffoldParts.valid({0:{removed:{},added:[x.part]}}))&&new Set(b.flowReview.map(x=>x.id)).size===b.flowReview.length;}
Object.assign(window.caseEngine,{
  flowEditBay(rid,bi,length){
    const r=p.runs.find(x=>x.id===rid),old=p.buildings.find(b=>b.id===r?.buildingId);
    if(!old||!r.bays[bi]||length!==null&&!old.catalog.includes(length))throw Error('Vælg en faglængde fra profilen.');
    const next=M.copy(p),b=next.buildings.find(b=>b.id===old.id),s=b.sides.find(s=>s.id===rid);
    // Regenerate from clean rows. Reconciliation transfers each old choice exactly once.
    b.sides.forEach(side=>{const rr=p.runs.find(x=>x.id===side.id);if(rr)side.manual=rr.bays.map(f=>({length:f.length,brace:f.brace}));});
    const oldIndices=r.bays.map((_,i)=>i);
    if(length===null){s.manual.splice(bi,1);oldIndices.splice(bi,1);if(!s.manual.length)s.on=false;}else s.manual[bi].length=length;
    BuildingPlan.apply(next,next.buildings);flowReconcile(next,old,b,{rid,oldIndices});
    return flowCommit(next,b);
  },
  flowResolve(id,buildingId,target){
    const next=M.copy(p),b=next.buildings.find(b=>b.id===buildingId),item=b?.flowReview?.find(x=>x.id===id);
    if(!item)throw Error('Valget er allerede behandlet.');
    if(target){const r=next.runs.find(r=>r.id===target.rid&&r.buildingId===buildingId),bay=r?.bays[target.bi];if(!bay||!Number.isInteger(target.li)||target.li<0||target.li>=bay.ys.length)throw Error('Vælg et eksisterende fag og niveau.');
      const edits=M.copy(bay.parts||{});const rule=edits[target.li]||{removed:{},added:[]};rule.added.push(currentChoice(M.copy(item.part)));edits[target.li]=rule;
      if(!ScaffoldParts.valid(edits))throw Error('Der er for mange dele på dette niveau.');ScaffoldParts.write(next,r,target.bi,edits);
    }
    b.flowReview=b.flowReview.filter(x=>x.id!==id);
    return flowCommit(next,b);
  }
});
