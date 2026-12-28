// Optional case attachment, independent of the building workflow and its undo stack.
let quickSide=null,quickPacked=[];
// Packed stock belongs to the case, even if no saved side needs it any more.
function checkedPacked(rows){
  if(rows==null)return [];
  if(!Array.isArray(rows))throw Error('Ugyldig pakkeliste.');
  const keys=new Set();
  return rows.map(row=>{
    if(typeof row?.key!=='string'||!/^[a-zA-Z0-9:_-]{1,160}$/.test(row.key)||keys.has(row.key)||
       typeof row.label!=='string'||!row.label.trim()||row.label.length>200||
       !Number.isSafeInteger(row.qty)||row.qty<1)throw Error('Ugyldig pakket variant eller antal.');
    keys.add(row.key);
    return {key:row.key,label:row.label,qty:row.qty};
  });
}
function checkedQuick(value){
  if(value==null)return null;
  const ids=new Set();
  if(value.version===2){
    if(!Array.isArray(value.sides)||value.sides.length<2||value.sides.length>10)
      throw Error('Sagen kan højst have 10 skitsesider.');
    return {version:2,sides:value.sides.map(side=>checkedQuickSide(side,ids))};
  }
  return checkedQuickSide(value,ids);
}
const quickStarts=new Map(quickStartFrames.map(f=>[f.key,f.label]));
function validQuickFeet(feet){
  return Array.isArray(feet)&&feet.length===2&&[...feet].every(foot=>quickSpindles.some(f=>
    f.type===foot?.type&&Number.isSafeInteger(foot.heightMm)&&foot.heightMm>=f.min&&foot.heightMm<=f.max));
}
function checkedQuickSide(side,ids){
  function unique(id){
    if(typeof id!=='string'||!/^[a-zA-Z0-9_-]{1,64}$/.test(id)||ids.has(id))return false;
    ids.add(id);
    return true;
  }
  const consoleChoice=part=>part?.kind==='console'&&/^Konsol\s/.test(catalogPart(part.catalogId)?.label);
  const mm=(n,max)=>Number.isInteger(n)&&n>0&&n<=max;
  if(side?.version!==1||!unique(side.id)||
     (side.name!=null&&(typeof side.name!=='string'||!side.name.trim()||side.name.length>60))||
     !['roof','facade'].includes(side.job)||
     !mm(side.target,160000)||!Array.isArray(side.bays)||!side.bays.length||side.bays.length>250||
     !Array.isArray(side.levels)||!side.levels.length||side.levels.length>20||
     side.bays.some(b=>!unique(b?.id)||!profile.companyBayLengthsMm?.includes(b.length)))
    throw Error('Ugyldig skitseside.');
  const total=side.bays.reduce((sum,b)=>sum+b.length,0);
  // Older sides can have an accepted deviation without a recorded margin.
  if(side.margin!=null){
    const {mm,direction}=side.margin,delta=total-side.target;
    if(!Number.isSafeInteger(mm)||mm<=0||!['shorter','longer','both'].includes(direction)||
       Math.abs(delta)>mm||delta<0&&direction==='longer'||delta>0&&direction==='shorter')
      throw Error('Ugyldig margen for faglængden.');
  }
  if(total>160000+Math.min(...profile.companyBayLengthsMm)||
     (side.door!=null&&(!Number.isInteger(side.door)||side.door<0||side.door>total)))
    throw Error('Ugyldig længde eller dørposition.');
  if(side.frames!=null&&(!Array.isArray(side.frames)||side.frames.length!==side.bays.length+1||
     side.frames.some((row,i)=>!unique(row?.id)||(row.start!==''&&!quickStarts.has(row.start))||
       (Object.hasOwn(row,'feet')&&(!row.start||!validQuickFeet(row.feet)))||
       typeof row.hoist!=='boolean'||row.hoist&&(i===0||i===side.bays.length))))
    throw Error('Ugyldige rammerækker.');
  const bays=new Set(side.bays.map(b=>b.id)),accessIds=new Set();
  for(const [i,l] of side.levels.entries()){
    if(!unique(l?.id)||!mm(l.height,100000)||l.height!==side.levels[0].height+i*2000||
       !['work','assembly'].includes(l.role)||!Array.isArray(l.parts)||l.parts.length>4*bays.size)
      throw Error('Ugyldig etage.');
    const a=l.anchors;
    if(a!=null&&(!unique(a.id)||!Number.isSafeInteger(a.qty)||a.qty<1||a.qty>1000||
       a.catalogId!==null&&!profile.anchors.includes(a.catalogId)))
      throw Error('Ugyldige registrerede rørankre.');
    if(l.omitted!==undefined&&(!Array.isArray(l.omitted)||l.omitted.length>bays.size||
       l.omitted.some(id=>!bays.has(id))||new Set(l.omitted).size!==l.omitted.length))
      throw Error('Ugyldige fjernede felter.');
    const slots=new Set();
    for(const part of l.parts){
      if(!unique(part?.id)||!bays.has(part.bay)||l.omitted?.includes(part.bay)||!['brace','ladder','console','swap'].includes(part.kind))
        throw Error('Ugyldigt delvalg.');
      // A swap with no replacement field is a saved two-deck choice.
      if(part.kind==='swap'&&part.replacement!==undefined&&!['claw','none'].includes(part.replacement))
        throw Error('Ugyldigt dørvalg.');
      if(Object.hasOwn(part,'removedConsole')){
        const removed=part.removedConsole;
        if(part.kind!=='swap'||part.replacement===undefined||removed!==null&&
           (!consoleChoice(removed)||removed.bay!==part.bay||removed.accessId!==undefined||
            Object.hasOwn(removed,'removedConsole')||!unique(removed.id)))
          throw Error('Ugyldig konsol gemt ved dør.');
      }
      if(part.accessId!==undefined){
        if(part.kind!=='ladder'||!accessIds.has(part.accessId)&&!unique(part.accessId))
          throw Error('Ugyldig stigeopgang.');
        accessIds.add(part.accessId);
      }
      const slot=part.kind+':'+part.bay;
      if(slots.has(slot)||part.kind==='console'&&!consoleChoice(part))
        throw Error('Ugyldig kombination.');
      slots.add(slot);
    }
  }
  if(side.gates!==undefined){
    const base=side.levels[0],used=new Set();
    if(!Array.isArray(side.gates)||side.gates.length>bays.size)
      throw Error('Ugyldige portåbninger.');
    for(const gate of side.gates){
      const top=gate?.above===undefined?1:side.levels.findIndex(l=>l.id===gate.above);
      const above=side.levels[top],covered=side.levels.slice(0,top);
      if(!unique(gate?.id)||!above||top<1||gate.level!==base.id||
         top>1&&!Array.isArray(gate.removedParts)||
         ![6000,8000].includes(gate.length)||!Array.isArray(gate.bays)||
         !gate.bays.length||gate.bays.length>bays.size)
        throw Error('Ugyldig port, etage eller dragerlængde.');
      const positions=[];
      for(const id of gate.bays){
        if(covered.some(l=>!l.omitted?.includes(id))||above.omitted?.includes(id)||used.has(id))
          throw Error('Porten kræver egne fjernede bundfelter med en etage over.');
        used.add(id);
        positions.push(side.bays.findIndex(b=>b.id===id));
      }
      if(Object.hasOwn(gate,'removedParts')){
        const slots=new Set();
        if(!Array.isArray(gate.removedParts)||gate.removedParts.length>2*positions.length*covered.length)
          throw Error('Ugyldige delvalg gemt ved port.');
        for(const part of gate.removedParts){
          const level=part?.level===undefined?gate.level:part.level;
          const slot=level+':'+part?.kind+':'+part?.bay;
          if(!unique(part?.id)||!gate.bays.includes(part.bay)||slots.has(slot)||!covered.some(l=>l.id===level)||
             part.kind!=='brace'&&!consoleChoice(part)||part.accessId!==undefined||Object.hasOwn(part,'removedConsole'))
            throw Error('Ugyldige delvalg gemt ved port.');
          slots.add(slot);
        }
      }
      if(Math.max(...positions)-Math.min(...positions)+1!==positions.length)
        throw Error('Portens fag skal hænge sammen.');
    }
  }
  return structuredClone(side);
}
Object.assign(window.caseEngine,{
  quickStartVariants:()=>structuredClone(quickStartFrames),
  quickStartSuggestions,
  quickStartChoices:()=>new Map(quickStarts),
  quickRead:()=>structuredClone(quickSide),
  quickPackedRead:()=>structuredClone(quickPacked),
  quickWrite(value,packed=quickPacked){
    const checked=checkedQuick(value),counts=checkedPacked(packed);
    window.caseEngine.create();
    quickSide=checked;
    quickPacked=counts;
    changedCase();
  }
});
