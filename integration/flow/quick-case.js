// Optional case attachment, independent of the building workflow and its undo stack.
let quickSide=null;
function checkedQuick(side){
  if(side==null)return null;
  const ids=new Set();
  function unique(id){
    if(typeof id!=='string'||!/^[a-zA-Z0-9_-]{1,64}$/.test(id)||ids.has(id))return false;
    ids.add(id);
    return true;
  }
  const mm=(n,max)=>Number.isInteger(n)&&n>0&&n<=max;
  if(side.version!==1||!unique(side.id)||!['roof','facade'].includes(side.job)||
     !mm(side.target,160000)||!Array.isArray(side.bays)||!side.bays.length||side.bays.length>250||
     !Array.isArray(side.levels)||!side.levels.length||side.levels.length>20||
     side.bays.some(b=>!unique(b?.id)||!profile.companyBayLengthsMm?.includes(b.length)))
    throw Error('Ugyldig skitseside.');
  const total=side.bays.reduce((sum,b)=>sum+b.length,0);
  if(total>160000+Math.min(...profile.companyBayLengthsMm)||
     (side.door!=null&&(!Number.isInteger(side.door)||side.door<0||side.door>total)))
    throw Error('Ugyldig længde eller dørposition.');
  const bays=new Set(side.bays.map(b=>b.id));
  for(const [i,l] of side.levels.entries()){
    if(!unique(l?.id)||!mm(l.height,100000)||l.height!==side.levels[0].height+i*2000||
       !['work','assembly'].includes(l.role)||!Array.isArray(l.parts)||l.parts.length>3*bays.size)
      throw Error('Ugyldig etage.');
    const slots=new Set();
    for(const part of l.parts){
      if(!unique(part?.id)||!bays.has(part.bay)||!['brace','ladder','console'].includes(part.kind))
        throw Error('Ugyldigt delvalg.');
      const slot=part.kind==='ladder'?'ladder':part.kind+':'+part.bay;
      if(slots.has(slot)||part.kind==='console'&&!/^Konsol\s/.test(catalogPart(part.catalogId)?.label))
        throw Error('Ugyldig kombination.');
      slots.add(slot);
    }
  }
  return structuredClone(side);
}
Object.assign(window.caseEngine,{
  quickRead:()=>structuredClone(quickSide),
  quickWrite(value){
    const checked=checkedQuick(value);
    window.caseEngine.create();
    quickSide=checked;
    changedCase();
  }
});
