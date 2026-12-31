// Keep the single-side format until a second side is actually saved.
const quickLimit=10;
const quickLimitText='Sagen har 10 sider. Slet en side, før du tilføjer eller kopierer.';
const quickName=side=>side.name||'Side 1';
// Like move history, undo belongs to this open case, never to the saved document.
const quickDeleted=[];
let quickLastEdit=null;

function readQuickSides(){
  const saved=engine().quickRead();
  return saved?.version===2?saved.sides:saved?[saved]:[];
}
function saveQuickSides(sides){
  if(sides.length>quickLimit)throw Error(quickLimitText);
  return window.flowHost.saveQuick(sides.length>1?{version:2,sides}:sides[0]??null);
}
function availableQuickName(sides,source){
  const names=new Set(sides.map(quickName));
  const prefix=source?quickName(source).slice(0,48)+' · kopi':'Side';
  let i=1;
  while(names.has(prefix+' '+i))i++;
  return prefix+' '+i;
}
function copyQuickSide(source,name){
  const copy=structuredClone(source),bays=new Map(),levelIds=new Map(),accessIds=new Map();
  copy.id=quickId();
  copy.name=name;
  for(const b of copy.bays){
    const id=quickId();
    bays.set(b.id,id);
    b.id=id;
  }
  for(const row of copy.frames||[])row.id=quickId();
  function remapPart(part){
    part.id=quickId();
    part.bay=bays.get(part.bay);
  }
  for(const l of copy.levels){
    const id=quickId();
    levelIds.set(l.id,id);
    l.id=id;
    if(l.omitted)l.omitted=l.omitted.map(id=>bays.get(id));
    if(l.anchors)l.anchors.id=quickId();
    for(const p of l.parts){
      remapPart(p);
      if(p.removedConsole)remapPart(p.removedConsole);
      if(p.accessId){
        if(!accessIds.has(p.accessId))accessIds.set(p.accessId,quickId());
        p.accessId=accessIds.get(p.accessId);
      }
    }
  }
  for(const gate of copy.gates||[]){
    gate.id=quickId();
    gate.level=levelIds.get(gate.level);
    if(gate.above)gate.above=levelIds.get(gate.above);
    gate.bays=gate.bays.map(id=>bays.get(id));
    for(const part of gate.removedParts||[]){
      remapPart(part);
      if(part.level)part.level=levelIds.get(part.level);
    }
  }
  return copy;
}

function quickSideMeasure(side){
  const delta=quickTotal(side)-side.target;
  if(!delta&&!side.margin)return '';
  return `<small>Ønsket ${quickMetres(side.target)} · ${quickDeviation(delta)}</small>
    ${side.margin?`<small>${quickMarginText(side.margin)}</small>`:''}`;
}

function quickSideMenu(dialog,form){
  const menu=$('qSides');
  function render(){
    const sides=readQuickSides(),last=quickDeleted.at(-1);
    const undo=quickLastEdit&&sides.find(s=>s.id===quickLastEdit.id);
    const dedicated=window.flowHost.screen==='quick';
    form.hidden=dedicated||!!sides.length;
    if(dedicated)$('quickTitle').textContent='Sider';
    $('quickCancel').textContent=dedicated?'‹ Sager':sides.length?'Luk':'Annullér';
    menu.innerHTML=`
      ${last?`<div class="q-deleted">Slettet · ${esc(quickName(last.side))}
        <button id="qRestore">Fortryd sletning</button></div>`:''}
      ${undo?`<div class="q-deleted">Senest ændret · ${esc(quickName(undo))}
        <button id="qRevert">Fortryd ændring</button></div>`:''}
      ${form.hidden?`
        ${dedicated?'<details class="q-help-menu"><summary>Mere</summary>'+quickHelpMenu(true)+'</details>':''}
        <div class="q-side-actions">
          ${sides.length?`<button id="qMaterials" class="primary">Materialeliste</button>`:''}
          <button id="qAdd" class="${sides.length?'':'primary'}">Tilføj side</button>
          ${sides.length?'':`<button disabled aria-describedby="qEmptyHint">Materialeliste</button>
            <small id="qEmptyHint">Gem første side for at åbne materialelisten.</small>`}
        </div>
        ${sides.length?`<div class="q-bar q-sides-heading">
          <strong>${sides.length} af ${quickLimit} sider</strong>
          <button id="qAllSides">Se alle sider</button>
        </div>`:''}
        ${sides.length===quickLimit?`<small>${quickLimitText}</small>`:''}
        ${sides.map((s,i)=>`<section class="q-side" data-id="${esc(s.id)}">
          <button data-side-action="edit" ${i===0?'id="quickResume"':''}>
            <strong>${i+1} · ${esc(quickName(s))}</strong>
            <small>${quickMetres(quickTotal(s))} · ${s.bays.length} fag · ${s.levels.length} etager</small>
            ${quickSideMeasure(s)}
            <span>Redigér →</span>
          </button>
          <div class="q-bar"><button data-side-action="copy">Kopiér side</button>
            <button data-side-action="delete">Slet side</button></div>
        </section>`).join('')}`:''}
      <p class="error" id="qSideError" role="alert"></p>`;
  }
  menu.onclick=async event=>{
    event.stopPropagation();
    const button=event.target.closest('button');
    if(!button||dialog.inert)return;
    const sides=readQuickSides();
    const id=button.closest('[data-id]')?.dataset.id;
    const index=sides.findIndex(s=>s.id===id),side=sides[index];
    const action=button.dataset.sideAction;
    if(button.id==='qAllSides')return quickOverview(menu,sides,true);
    if(button.id==='qMaterials')return showQuickMaterials(dialog,sides);
    if(action==='edit'){
      if(!side)return render();
      return editQuick(dialog,side,index);
    }
    if(button.id==='qAdd'&&sides.length<quickLimit){
      menu.hidden=true;
      $('quickTitle').textContent='Tilføj side';
      dialog.scrollTop=0;
      form.hidden=false;
      $('quickCancel').textContent='Annullér';
      $('quickTitle').focus();
      return;
    }
    dialog.inert=true;
    try{
      if(button.id==='qRevert'){
        const i=sides.findIndex(s=>s.id===quickLastEdit.id);
        if(i<0)return;
        sides[i]=quickLastEdit;
        await saveQuickSides(sides);
        quickLastEdit=null;
        render();
        return;
      }
      if(action==='delete'){
        sides.splice(index,1);
        await saveQuickSides(sides);
        quickDeleted.push({side,index});
        if(quickDeleted.length>quickLimit)quickDeleted.shift();
        render();
        dialog.scrollTop=0;
        return;
      }
      if(sides.length>=quickLimit)throw Error(quickLimitText);
      if(button.id==='qRestore'){
        const removed=quickDeleted.at(-1);
        sides.splice(removed.index,0,removed.side);
        await saveQuickSides(sides);
        quickDeleted.pop();
        render();
      }else if(action==='copy'){
        const copy=copyQuickSide(side,availableQuickName(sides,side));
        await saveQuickSides([...sides,copy]);
        dialog.inert=false;
        editQuick(dialog,copy,sides.length,{copied:true});
      }
    }catch(error){
      const location=button.closest('.q-side')||button.parentElement;
      location.after($('qSideError'));
      $('qSideError').textContent=error.message;
      $('qSideError').scrollIntoView({block:'nearest'});
    }finally{dialog.inert=false;}
  };
  render();
}
