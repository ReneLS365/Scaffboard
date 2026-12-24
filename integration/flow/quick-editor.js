const quickId=()=>Array.from(crypto.getRandomValues(new Uint32Array(4)),x=>x.toString(16).padStart(8,'0')).join('');
const quickTotal=side=>side.bays.reduce((sum,b)=>sum+b.length,0);
const quickConsoles=profile.items.filter(item=>!item.discontinued&&/^Konsol\s/.test(item.label));
const quickConsoleLabel=item=>item.label+' cm';
const quickRole=(job,i,n)=>job==='roof'&&i<n-1?'assembly':'work';
function newQuickSide(order,levels,target,margin){
  const job=data.input.job==='roof'?'roof':'facade';
  return {version:1,id:quickId(),job,target,door:null,
    ...(margin?{margin}:{}),
    bays:order.map(length=>({id:quickId(),length})),
    levels:levels.map((height,i)=>({id:quickId(),height,role:quickRole(job,i,levels.length),parts:[]}))};
}

// The opening is measured from the left end, independently of the bay order.
function quickDoor(side,bays){
  if(side.door==null)return null;
  let left=0;
  for(const [i,b] of bays.entries()){
    if(side.door<left+b.length||i===bays.length-1){
      const conflict=side.levels[0].parts.some(p=>p.kind==='ladder'&&p.bay===b.id);
      return {i,offset:100*(side.door-left)/b.length,conflict};
    }
    left+=b.length;
  }
}
function quickWarning(door){
  return door?.conflict?`<div class="q-warning" role="alert">Konflikt i fag ${door.i+1} · stigeopgang ved fast dør i nederste etage.</div>`:'';
}
const quickPaths={swap:'M3 4v14h16V4M7 4v10h8V4',brace:'M3 19L19 3',ladder:'M6 2v18M16 2v18M6 5h10M6 10h10M6 15h10',console:'M2 4H20L2 18Z'};
function quickIcon(kind){
  return `<svg aria-hidden="true" class="q-icon ${kind}" viewBox="0 0 22 22"><path d="${quickPaths[kind]}" stroke="currentColor" fill="none" stroke-width="2.5"/></svg>`;
}
const quickPartName=p=>p.kind==='swap'?'Dørudskiftning':p.kind==='brace'?'Diagonal':p.kind==='ladder'?'Stigeopgang':quickConsoleLabel(catalogPart(p.catalogId));
const quickRoleName=l=>l.role==='work'?'Arbejdsetage':'Montagelag';

function editQuick(dialog,side,index,copied=false){
  const {levels}=side,total=quickTotal(side),history=[];
  let bi=0,li=0,single=false,scope='bay',zoom=1,proposed=null;
  dialog.classList.add('q-edit');
  dialog.innerHTML=`
    <div class="q-bar"><button id="quickCancel">Annullér</button><strong id="quickTitle">${quickMetres(total)}</strong>
      <button id="qSave" class="primary">Gem</button></div>
    <label class="q-name">Side ${index+1} · Navn<input id="qName" maxlength="60" required value="${esc(quickName(side))}"></label>
    ${copied?'<small>Kopien er gemt. Annullér for at kassere efterfølgende ændringer.</small>':''}
    ${quickSideMeasure(side)}
    <div class="q-bar q-tools">
      <select id="qJob" aria-label="Opgave og etagetyper"><option value="roof">Tagudskiftning</option><option value="facade">Omfugning</option></select>
      <button id="qMinus" aria-label="Zoom ud">−</button><button id="qPlus" aria-label="Zoom ind">+</button>
    </div>
    <div id="qBoard"></div>
    <div id="qStatus" aria-live="polite"></div>
    <div id="qPanel"></div>
    <details id="qExtras"><summary>Materialevalg</summary>
      <div id="qManual"></div>
    </details>
    <details id="qPoint"><summary>Fast dørmarkering</summary>
      <form id="qDoorForm"><label>Meter fra venstre · tøm for at fjerne<input id="qDoor" inputmode="decimal"></label>
      <button>Opdatér markering</button></form>
    </details>
    <small>Hold på et fag og træk, eller vælg Flyt. Tryk på A eller M for at skifte etagetype. Fagbredder er tilpasset skærmen.</small>
    <div id="qError" class="error" role="alert"></div>`;
  const board=$('qBoard'),panel=$('qPanel');
  const current=()=>side.bays[bi];
  const doorText=()=>side.door==null?'':`Fast dør · ${quickMetres(side.door)} fra venstre`;
  $('qJob').value=side.job;
  $('qDoor').value=side.door==null?'':String(side.door/1000).replace('.',',');
  function draw(){
    const {bays}=side,door=quickDoor(side,bays);
    const widths=bays.map(b=>`minmax(${44*zoom}px,${b.length}fr)`).join(' ');
    const rows=levels.map((l,j)=>{
      const cells=bays.map((b,i)=>{
        const parts=l.parts.filter(p=>p.bay===b.id);
        const label=[`Fag ${i+1}, etage ${j+1}`,...parts.map(quickPartName)].join(', ');
        const mark=j===0&&door?.i===i;
        return `<button data-col="${i}" data-row="${j}" aria-label="${esc(label)}" aria-pressed="${bi===i&&li===j}">
          ${parts.map(p=>quickIcon(p.kind)).join('')}
          ${mark?`<i class="q-door" style="left:${door.offset}%"></i>`:''}
        </button>`;
      }).join('');
      return `<button data-role="${j}" aria-label="Etage ${j+1}, ${quickRoleName(l)}, skift type">${l.role==='work'?'A':'M'}<br>${String(l.height/1000).replace('.',',')}</button>${cells}`;
    });
    board.innerHTML=`<div class="q-grid" style="grid-template-columns:52px ${widths}">
      <span>m</span>${bays.map((b,i)=>`<button class="q-handle" data-col="${i}" aria-label="Fag ${i+1}, ${fmt(b.length/1000)} m" aria-pressed="${i===bi}">${fmt(b.length/1000)}</button>`).join('')}
      ${rows.reverse().join('')}</div>`;
    $('qStatus').innerHTML=quickWarning(door)+`<small>${doorText()}</small><small>A · Arbejdsetage &nbsp; M · Montagelag</small>`;
    for(const level of levels){
      const ladder=level.parts.find(p=>p.kind==='ladder');
      if(ladder&&level.parts.some(p=>p.kind==='swap'&&p.bay===ladder.bay)){
        const number=bays.findIndex(b=>b.id===ladder.bay)+1;
        $('qStatus').innerHTML+=`<div class="q-warning" role="alert">Dørvalg i konflikt med stigeopgang · fag ${number} · ${quickMetres(level.height)}. Kræver kontrol.</div>`;
      }
    }
    $('qMinus').disabled=zoom===1;
    $('qPlus').disabled=zoom===3;
    $('qSave').disabled=!!proposed;
    $('qJob').disabled=!!proposed;
    $('qPoint').hidden=$('qExtras').hidden=!!proposed;
    board.inert=!!proposed;
    if(proposed)return showOrder();
    const l=levels[li],parts=l.parts.filter(p=>p.bay===current().id);
    const consolePart=parts.find(p=>p.kind==='console');
    panel.innerHTML=`
      <div class="q-bar"><strong>Fag ${bi+1} · Etage ${li+1}</strong>
        <button id="qMove" ${bays.length===1?'disabled':''}>Flyt</button>
        <button id="qUndo" ${history.length?'':'disabled'}>Fortryd</button></div>
      <small>${quickRoleName(l)} · ${quickMetres(l.height)}${parts.length?' · '+esc(parts.map(quickPartName).join(', ')):''}</small>
      <div class="q-pair"><button id="qAll" aria-pressed="${!single}">Hele højden</button>
        <button id="qOne" aria-pressed="${single}">Kun etage ${li+1}</button></div>
      <div class="q-pair">${['brace','ladder'].map(k=>`<button data-part="${k}" aria-pressed="${affected().every(level=>level.parts.some(p=>p.bay===current().id&&p.kind===k))}">${quickIcon(k)}${quickPartName({kind:k})}</button>`).join('')}</div>
      <div class="q-pair"><label>Konsol<select id="qConsole"><option value="">Ingen</option>
        ${quickConsoles.map(c=>`<option value="${esc(c.id)}" ${c.id===consolePart?.catalogId?'selected':''}>${esc(quickConsoleLabel(c))}</option>`).join('')}</select></label>
        <label>Område<select id="qScope"><option value="bay">Valgt fag</option><option value="cell">Valgt felt</option><option value="level">Etage ${li+1}</option><option value="side">Hele siden</option></select></label></div>
      <button id="qApply">Anvend konsolvalg</button>
      ${doorChoice(l,parts)}`;
    $('qScope').value=scope;
    drawChoices(l);
  }
  function doorChoice(l,parts){
    const swap=parts.find(p=>p.kind==='swap');
    const blocked=parts.some(p=>p.kind==='ladder')?'Konflikt med stigeopgang. Afklar feltet før dørvalg.':
      l.role!=='work'?'Montagelag · hoveddækket er uafklaret.':'';
    const currentChoice=!swap?'':swap.replacement===undefined?'Tidligere dørvalg med to klo-dæk. Bevares, indtil du ændrer det.':
      swap.replacement==='claw'?'1 klo-dæk à '+fmt(current().length/1000)+' m i rammen.':'Ingen erstatning i rammen.';
    return `<div id="qDoorChoice">
      ${currentChoice?`<small>${currentChoice}</small>`:''}
      ${blocked?`<p class="q-warning">${blocked}</p>`:`
        <button id="qDoorStart">${quickIcon('swap')} ${swap?'Ret dørvalg':'Dør'}</button>`}
      ${swap?'<button id="qSwapRemove">Fjern dørvalg</button>':''}
    </div>`;
  }
  function chooseDoor(remove){
    const l=levels[li],bay=current().id;
    const old=l.parts.find(p=>p.bay===bay&&p.kind==='swap');
    const bracket=l.parts.find(p=>p.bay===bay&&p.kind==='console');
    const length=fmt(current().length/1000)+' m';
    const choice=document.createElement('dialog');
    choice.id='qDoorDialog';
    choice.setAttribute('aria-labelledby','qDoorTitle');
    dialog.append(choice);
    choice.onclose=()=>choice.remove();
    choice.onclick=e=>{
      e.stopPropagation();
      const id=e.target.closest('button')?.id;
      if(id==='qDoorCancel')choice.close();
      if(id==='qSwapEmpty')preview('none');
      if(id==='qSwap'){
        if(!bracket)return preview('claw');
        const name=catalogPart(bracket.catalogId).label;
        const decks=Object.entries(quickConsoleDecks[name]||{}).map(([type,n])=>n+' '+type+' à '+length);
        show('Behold konsoldækket?',`<p>${esc(name)} cm · ${decks.join(' + ')}</p>
          <div class="q-pair"><button id="qKeep">Ja, behold</button><button id="qDrop">Nej, fjern</button></div>`);
      }
      if(id==='qKeep'||id==='qDrop')preview('claw',id==='qDrop');
    };
    function show(title,body){
      choice.innerHTML=`<small>Fag ${bi+1} · Etage ${li+1} · ${quickMetres(l.height)}</small>
        <h3 id="qDoorTitle">${title}</h3>${body}
        <button id="qDoorCancel">Annullér</button><small>Kun dette felt. En fast dørmarkering ændrer ingen dele. Ingen montagegodkendelse.</small>`;
      choice.scrollTop=0;
    }
    function preview(replacement,drop=false){
      const parts=l.parts.slice();
      const pos=old?parts.indexOf(old):parts.length;
      if(replacement)parts.splice(pos,old?1:0,{id:old?.id||quickId(),kind:'swap',bay,replacement});
      else parts.splice(pos,1);
      if(drop)parts.splice(parts.indexOf(bracket),1);
      // Count this cell and its two supports with the same rules as the saved list.
      function count(items){
        const levels=side.levels.map(level=>level===l?{...l,parts:items}:level);
        const result=new Map();
        for(const {key,label,sources} of quickMaterials({...side,levels}).lines){
          for(const s of sources){
            if(s.level!==l.id)continue;
            const support=key.startsWith('console:')&&[bi+1,bi+2].includes(s.position);
            if(!support&&s.bay!==bay)continue;
            // The legacy pair includes the claw already in the frame.
            const place=support?' · række '+s.position:s.use&&!key.startsWith('claw:')?' · '+s.use:'';
            const name=label+place;
            result.set(name,(result.get(name)||0)+s.qty);
          }
        }
        return result;
      }
      const before=count(l.parts),after=count(parts);
      const removed=[],added=[],kept=[];
      for(const name of new Set([...before.keys(),...after.keys()])){
        const a=before.get(name)||0,b=after.get(name)||0;
        if(a>b)removed.push((a-b)+' × '+name);
        if(b>a)added.push((b-a)+' × '+name);
        if(a&&b)kept.push(Math.min(a,b)+' × '+name);
      }
      const list=items=>items.map(esc).join('<br>')||'Intet';
      show('Før og efter',`<p><b>Fjernes</b><br>${list(removed)}</p>
        <p><b>Tilføjes</b><br>${list(added)}</p>
        <p><b>Beholdes</b><br>${list(kept)}</p>
        <button class="primary" id="qDoorApply">Anvend ændring</button>`);
      choice.querySelector('#qDoorApply').onclick=()=>{
        if(JSON.stringify(parts)!==JSON.stringify(l.parts)){
          const bracketPos=l.parts.indexOf(bracket);
          history.push({bi,li,undoDoor(){
            const at=l.parts.findIndex(p=>p.bay===bay&&p.kind==='swap');
            if(at>=0)l.parts.splice(at,1);
            if(old)l.parts.splice(drop&&bracketPos<pos?pos-1:pos,0,old);
            if(drop&&!l.parts.some(p=>p.bay===bay&&p.kind==='console'))l.parts.splice(bracketPos,0,bracket);
          }});
          l.parts=parts;
        }
        choice.close();
        draw();
      };
    }
    if(remove)preview(null);
    else show('Erstat hoveddækket med et klo-dæk?',`<p>Faglængde ${length}</p>${bracket?'':'<p>Ingen konsol eller konsoldæk i feltet.</p>'}
      <div class="q-pair"><button id="qSwap">Ja, ét klo-dæk</button><button id="qSwapEmpty">Nej, ingen erstatning</button></div>`);
    choice.showModal();
  }
  function drawChoices(l){
    const rows=Array.from({length:side.bays.length+1},(_,i)=>i);
    $('qManual').innerHTML=`
      <strong>Fag ${bi+1} · Etage ${li+1} · ${quickMetres(l.height)}</strong>
      <label>Registrerede rørankre på etage ${li+1}
        <input id="qAnchors" type="number" inputmode="numeric" min="0" max="1000" value="${l.anchors?.qty||0}">
      </label>
      <label>Indre hejseramme · 2 m<select id="qHoist">
        <option value="">Ingen</option>
        ${rows.slice(1,-1).map(i=>`<option value="${i}" ${side.frames?.[i].hoist?'selected':''}>Række ${i+1}</option>`).join('')}
      </select></label>
      <h3>Startrammer fra venstre</h3>
      <small>Effektive montagemål · Kræver kontrol</small>
      ${rows.map(i=>`<label>Række ${i+1}<select data-start="${i}">
        <option value="">Ikke valgt</option>
        <option value="66" ${side.frames?.[i].start==='66'?'selected':''}>66 cm med 25 cm indstik</option>
        <option value="80" ${side.frames?.[i].start==='80'?'selected':''}>80 cm uden indstik</option>
      </select></label>`).join('')}`;
  }
  function frameRows(){
    return side.frames??=Array.from({length:side.bays.length+1},()=>({id:quickId(),start:'',hoist:false}));
  }
  function affected(){return single?[levels[li]]:levels;}
  function toggle(kind){
    const bay=current().id;
    const remove=affected().every(l=>l.parts.some(p=>p.kind===kind&&p.bay===bay));
    for(const l of affected()){
      const old=l.parts.find(p=>p.kind===kind&&(kind==='ladder'||p.bay===bay));
      if(remove)l.parts.splice(l.parts.indexOf(old),1);
      else if(old)old.bay=bay;
      else l.parts.push({id:quickId(),bay,kind});
    }
  }
  function applyConsole(){
    const catalogId=$('qConsole').value;
    const bays=['side','level'].includes(scope)?side.bays:[current()];
    for(const l of ['side','bay'].includes(scope)?levels:[levels[li]]){
      for(const {id:bay} of bays){
        const old=l.parts.find(p=>p.bay===bay&&p.kind==='console');
        if(old&&!catalogId)l.parts.splice(l.parts.indexOf(old),1);
        else if(old)old.catalogId=catalogId;
        else if(catalogId)l.parts.push({id:quickId(),kind:'console',bay,catalogId});
      }
    }
  }
  function moveTo(dest){
    proposed=side.bays.slice();
    proposed.splice(bi,1);
    proposed.splice(dest,0,current());
    draw();
    panel.scrollIntoView({block:'nearest'});
  }
  function showOrder(){
    const dest=proposed.indexOf(current());
    function order(bays){
      return bays.map(b=>b===current()?`<mark>${fmt(b.length/1000)}</mark>`:fmt(b.length/1000)).join(' + ')+' m';
    }
    panel.innerHTML=`<label>Flyt fag ${bi+1} til plads<select id="qDest">
      ${side.bays.map((b,i)=>`<option value="${i}" ${i===dest?'selected':''}>Plads ${i+1}</option>`).join('')}
      </select></label>
      <p>Før · ${order(side.bays)}<br>Efter · ${order(proposed)}</p>
      <strong>I alt ${quickMetres(total)}</strong><small>${doorText()}</small>
      ${quickWarning(quickDoor(side,proposed))}
      <div class="q-pair"><button id="qBack">Annullér flyt</button><button class="primary" id="qAccept" ${dest===bi?'disabled':''}>Acceptér</button></div>`;
  }
  dialog.onchange=e=>{
    const el=e.target,l=levels[li];
    if(el.dataset.start!=null)frameRows()[+el.dataset.start].start=el.value;
    if(el.id==='qHoist')frameRows().forEach((row,i)=>row.hoist=String(i)===el.value);
    if(el.id==='qAnchors'&&el.validity.valid){
      const qty=Number(el.value);
      if(qty)l.anchors={id:l.anchors?.id||quickId(),catalogId:l.anchors?.catalogId||null,qty};
      else delete l.anchors;
    }
    if(e.target.id==='qDest')moveTo(+e.target.value);
    if(e.target.id==='qScope')scope=e.target.value;
    if(e.target.id==='qJob'){
      side.job=e.target.value;
      levels.forEach((l,i)=>l.role=quickRole(side.job,i,levels.length));
      draw();
    }
  };
  $('qDoorForm').onsubmit=e=>{
    e.preventDefault();
    const input=$('qDoor'),s=input.value.trim(),mm=Math.round(num(s)*1000);
    if(s&&(!/^\d+(?:[,.]\d{1,3})?$/.test(s)||mm>total)){
      input.setCustomValidity('Angiv et mål på siden i meter.');
      input.reportValidity();
      return;
    }
    side.door=s?mm:null;
    $('qPoint').open=false;
    draw();
  };
  $('qDoor').oninput=e=>e.target.setCustomValidity('');
  dialog.onclick=async e=>{
    e.stopPropagation();
    const btn=e.target.closest('button');
    if(!btn||btn.type==='submit'&&btn.form)return;
    const {col,row,role,part}=btn.dataset;
    if(col!=null){
      if(ignoreClick&&e.detail)return;
      bi=+col;
      if(row!=null)li=+row;
    }else if(role!=null){
      const l=levels[+role];
      l.role=l.role==='work'?'assembly':'work';
      li=+role;
    }else if(part)toggle(part);
    else switch(btn.id){
      case 'quickCancel':dialog.close();return;
      case 'qDoorStart':chooseDoor(false);return;
      case 'qSwapRemove':chooseDoor(true);return;
      case 'qSave':
        if(!$('qAnchors').reportValidity())return;
        dialog.inert=true;
        try{
          const name=$('qName').value.trim();
          if(!name)throw Error('Angiv et navn på siden.');
          if(name!==quickName(side))side.name=name;
          const sides=readQuickSides();
          const existing=sides.findIndex(s=>s.id===side.id);
          const before=sides[existing];
          if(existing<0)sides.push(side);
          else sides[existing]=side;
          await saveQuickSides(sides);
          if(before&&JSON.stringify(before)!==JSON.stringify(side))quickLastEdit=before;
          dialog.close();
        }catch(error){
          $('qError').textContent=error.message;
          $('qError').scrollIntoView();
        }finally{dialog.inert=false;}
        return;
      case 'qOne':single=true;break;
      case 'qAll':single=false;break;
      case 'qApply':applyConsole();break;
      case 'qPlus':zoom++;break;
      case 'qMinus':zoom--;break;
      case 'qMove':moveTo(bi);return;
      case 'qBack':proposed=null;break;
      case 'qAccept':
        history.push({bays:side.bays,bi});
        bi=proposed.indexOf(current());
        side.bays=proposed;
        proposed=null;
        break;
      case 'qUndo':{
        const prev=history.pop();
        if(prev.bays)side.bays=prev.bays;
        else{
          prev.undoDoor();
          li=prev.li;
        }
        bi=prev.bi;
        break;
      }
      default:return;
    }
    draw();
  };
  // Only a stationary long press starts a reorder. Native pan and pinch stay available.
  let press=null,ignoreClick=false;
  function reset(){
    clearTimeout(press?.timer);
    press=null;
    board.querySelectorAll('.q-drag,.q-drop').forEach(b=>b.classList.remove('q-drag','q-drop'));
  }
  board.oncontextmenu=e=>e.preventDefault();
  board.onpointerdown=e=>{
    reset();
    ignoreClick=!e.isPrimary;
    const cell=e.target.closest('[data-col]');
    if(!cell||!e.isPrimary||e.button!==0||side.bays.length===1)return;
    const col=+cell.dataset.col;
    press={col,x:e.clientX,y:e.clientY,id:e.pointerId};
    press.timer=setTimeout(()=>{
      ignoreClick=true;
      press.drag=true;
      board.setPointerCapture(e.pointerId);
      board.querySelectorAll(`[data-col="${col}"]`).forEach(b=>b.classList.add('q-drag'));
    },420);
  };
  board.addEventListener('touchmove',e=>{
    if(press?.drag&&e.touches.length===1&&e.cancelable)e.preventDefault();
  },{passive:false});
  board.onpointermove=e=>{
    if(!press||e.pointerId!==press.id)return;
    if(!press.drag){
      if(Math.hypot(e.clientX-press.x,e.clientY-press.y)>8){ignoreClick=true;reset();}
      return;
    }
    const cell=document.elementFromPoint(e.clientX,e.clientY)?.closest('[data-col]');
    board.querySelectorAll('.q-drop').forEach(b=>b.classList.remove('q-drop'));
    press.dest=cell?+cell.dataset.col:null;
    if(cell)board.querySelectorAll(`[data-col="${press.dest}"]`).forEach(b=>b.classList.add('q-drop'));
  };
  board.onpointercancel=reset;
  board.onpointerup=e=>{
    if(!press||press.id!==e.pointerId)return;
    const {col,dest,drag}=press;
    reset();
    if(drag&&dest!=null&&dest!==col){bi=col;moveTo(dest);}
  };
  dialog.addEventListener('close',reset);
  draw();
  dialog.scrollTop=0;
}
