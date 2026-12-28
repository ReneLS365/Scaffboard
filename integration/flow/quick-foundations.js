// Nominal dimensions in mm. Keep 6A's order and its two historical storage keys.
const quickStartFrames=[];
for(const nominalMm of [660,800,1000,1500,2000]){
  for(const insertMm of [150,250,0]){
    const height=nominalMm/10,insert=insertMm/10;
    const key=height===66&&insert===25?'66':height===80&&!insert?'80':height+'-'+insert;
    const label=height+' cm '+(insert?'med '+insert+' cm indstik':'uden indstik');
    quickStartFrames.push({key,label,nominalMm,insertMm,buildMm:nominalMm+insertMm});
  }
}

const quickSpindles=[
  {type:'normal',min:100,max:500},
  {type:'long',min:400,max:1000}
];

function compareStartFit(a,b){
  return Math.abs(a.deltaMm)-Math.abs(b.deltaMm)||a.longFeet-b.longFeet;
}

// The same frame and deck elevation serve both feet. Project the requested
// elevation onto each intersection; either endpoint is attainable.
function quickFootPairFit(innerBase,outerBase,inner,outer,deckMm){
  const low=Math.max(innerBase+inner.min,outerBase+outer.min);
  const high=Math.min(innerBase+inner.max,outerBase+outer.max);
  if(!Number.isSafeInteger(low)||!Number.isSafeInteger(high))throw RangeError('deckMm');
  if(low>high)return null;
  const elevation=Math.max(low,Math.min(deckMm,high));
  const deltaMm=elevation-deckMm;
  if(!Number.isSafeInteger(deltaMm))throw RangeError('deltaMm');
  return {status:deltaMm===0?'exact':'deviation',deckMm:elevation,deltaMm,
    longFeet:Number(inner.type==='long')+Number(outer.type==='long'),
    inner:{type:inner.type,heightMm:elevation-innerBase},
    outer:{type:outer.type,heightMm:elevation-outerBase}};
}

function quickFrameFit(frame,row,deckMm,padMm){
  const innerBase=row.innerGroundMm+padMm+frame.buildMm;
  const outerBase=row.outerGroundMm+padMm+frame.buildMm;
  let best=null;
  for(const inner of quickSpindles){
    for(const outer of quickSpindles){
      const fit=quickFootPairFit(innerBase,outerBase,inner,outer,deckMm);
      // Equal foot combinations retain the normal-before-long order above.
      if(fit&&(!best||compareStartFit(fit,best)<0))best=fit;
    }
  }
  return {variantKey:frame.key,nominalMm:frame.nominalMm,...(best||{status:'no-common-height'})};
}

// Read-only proposal API: shared issues belong to the side; local issues to
// the identified row. Candidates remain in variant order even when a different
// height wins the side-wide tie break. No case or material state is consulted.
function quickStartSuggestions({deckMm,padMm,allowedKeys,rows}){
  const issues=[];
  function measure(list,field,value,min=-Infinity){
    if(value==null)list.push({field,reason:'missing'});
    else if(!Number.isSafeInteger(value)||value<min)list.push({field,reason:'invalid'});
  }
  measure(issues,'deckMm',deckMm);
  measure(issues,'padMm',padMm,0);
  const keys=new Set(Array.isArray(allowedKeys)?allowedKeys:[]);
  const frames=quickStartFrames.filter(f=>keys.has(f.key));
  if(!frames.length||frames.length!==keys.size){
    issues.push({field:'allowedKeys',reason:allowedKeys==null?'missing':'invalid'});
  }
  if(!Array.isArray(rows)){
    issues.push({field:'rows',reason:rows==null?'missing':'invalid'});
    return {issues,rows:[]};
  }
  const ids=new Set(),duplicates=new Set();
  for(const row of rows){
    if(ids.has(row?.id))duplicates.add(row?.id);
    ids.add(row?.id);
  }
  const coverage=new Map();
  const results=rows.map(row=>{
    const local=[],id=row?.id;
    if(typeof id!=='string'||!id.trim()||duplicates.has(id))local.push({field:'id',reason:id==null?'missing':'invalid'});
    measure(local,'innerGroundMm',row?.innerGroundMm);
    measure(local,'outerGroundMm',row?.outerGroundMm);
    const result={id,issues:local,status:'input-error',candidates:[],recommended:null};
    if(issues.length||local.length)return result;
    try{
      result.candidates=frames.map(f=>quickFrameFit(f,row,deckMm,padMm));
    }catch(error){
      if(!(error instanceof RangeError))throw error;
      local.push({field:error.message,reason:'out-of-range'});
      return result;
    }
    const feasible=result.candidates.filter(c=>c.status!=='no-common-height');
    if(!feasible.length){
      result.status='no-common-height';
      return result;
    }
    const best=feasible.reduce((a,b)=>compareStartFit(a,b)<=0?a:b);
    result.status=best.status;
    result.recommended=best;
    if(best.status==='exact'){
      const heights=new Set(feasible.filter(c=>compareStartFit(c,best)===0).map(c=>c.nominalMm));
      for(const height of heights)coverage.set(height,(coverage.get(height)||0)+1);
    }
    return result;
  });
  for(const row of results){
    if(row.status!=='exact')continue;
    for(const candidate of row.candidates){
      if(candidate.status!=='exact'||candidate.longFeet!==row.recommended.longFeet)continue;
      if(coverage.get(candidate.nominalMm)>coverage.get(row.recommended.nominalMm))row.recommended=candidate;
    }
  }
  return {issues,rows:results};
}
