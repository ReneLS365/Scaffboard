const quickId=()=>Array.from(crypto.getRandomValues(new Uint32Array(4)),x=>x.toString(16).padStart(8,'0')).join('');
const quickTotal=side=>side.bays.reduce((sum,b)=>sum+b.length,0);
const quickConsoles=profile.items.filter(item=>!item.discontinued&&/^Konsol\s/.test(item.label));
const quickConsoleLabel=item=>item.label+' cm';
const quickRole=(job,i,n)=>job==='roof'&&i<n-1?'assembly':'work';
function newQuickSide(order,levels,target,margin,job){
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

const quickCm=mm=>fmt(mm/10)+' cm';
const quickFootLabel=foot=>(foot.type==='long'?'Lang':'Almindelig')+' · '+quickCm(foot.heightMm);

function quickStartFitLabel(result){
  if(result.status==='exact')return 'Præcist';
  if(result.status==='deviation'){
    const sign=result.deltaMm>0?'+':'−';
    return sign+quickCm(Math.abs(result.deltaMm))+' · kote '+quickCm(result.deckMm);
  }
  if(result.status==='no-common-height')return 'Ingen fælles kote';
  return 'Mangler mål';
}

function quickFoundationMm(value){
  if(!value?.trim())return null;
  return /^-?\d+(?:[,.]\d)?$/.test(value.trim())?Math.round(num(value)*10):NaN;
}

// Keep tentative roles outside the draft until the whole choice is accepted.
function quickLevelChoices(dialog,side,creating,apply){
  const prompt=document.createElement('dialog');
  prompt.id='qLevels';
  prompt.className='q-confirm';
  prompt.innerHTML=`
    <div class="q-help-line"><h3>${creating?'Etager · '+(side.job==='roof'?'Tagudskiftning':'Omfugning'):'Redigér etagetyper'}</h3>${quickHelpButton('levels')}</div>
    ${creating?'':'<label>Formål<select id="qJob"><option value="roof">Tagudskiftning</option><option value="facade">Omfugning</option></select></label>'}
    <p>Vælg typen ved hver dækhøjde. Du kan rette den under Mere.</p>
    ${side.levels.map((l,i)=>`<label class="q-level-choice">${i+1} · ${quickMetres(l.height)}
      <select data-level-id="${l.id}"><option value="work">Arbejdsetage</option><option value="assembly">Montagelag</option></select></label>`).join('')}
    <div class="q-level-footer">
      <small id="qRoleChanges" role="status"></small>
      <button class="primary" id="qLock">Lås etager og fortsæt</button>
      <button id="qCancelLevels">Annullér</button>
    </div>`;
  dialog.append(prompt);
  const fields=[...prompt.querySelectorAll('[data-level-id]')];
  const job=prompt.querySelector('#qJob');
  if(job)job.value=side.job;
  fields.forEach((f,i)=>f.value=side.levels[i].role);
  function review(){
    const affected=side.levels.filter((l,i)=>fields[i].value!==l.role);
    $('qRoleChanges').textContent=affected.length?'Ændres · '+affected.map(l=>quickMetres(l.height)).join(', '):'';
    $('qLock').disabled=!creating&&!affected.length&&job.value===side.job;
  }
  prompt.onchange=e=>{
    if(e.target===job)fields.forEach((f,i)=>f.value=quickRole(job.value,i,fields.length));
    review();
  };
  prompt.onclick=e=>{
    e.stopPropagation();
    if(e.target.id==='qCancelLevels')prompt.close();
    if(e.target.id==='qLock'){
      const previous=side.job,roles=side.levels.map(l=>l.role);
      side.job=job?.value??side.job;
      fields.forEach((f,i)=>side.levels[i].role=f.value);
      prompt.close();
      prompt.remove();
      apply(()=>{
        side.job=previous;
        side.levels.forEach((l,i)=>l.role=roles[i]);
      });
    }
  };
  prompt.onclose=()=>prompt.remove();
  review();
  prompt.showModal();
}

function editQuick(dialog,side,index,{copied=false,creating=false}={}){
  const {levels}=side,total=quickTotal(side),history=[];
  const variants=engine().quickStartVariants();
  const starts=new Map(variants.map(variant=>[variant.key,variant]));
  const heights=[...new Set(variants.map(variant=>variant.nominalMm))];
  // Only the open, newly created draft has defaults and automatic rows.
  // Stored feet are concrete choices, never evidence of earlier measurements.
  let ground=new Map(),flatOverrides=new Map();
  let pad=creating?'4':'',lockedVariant='',flat=creating,flatGround=creating?'0':'';
  const manualRows=new Set();
  // Keep the draft IDs stable without adding rows to a legacy side on open.
  const frames=side.frames??Array.from({length:side.bays.length+1},()=>({id:quickId(),start:'',hoist:false}));
  let fits=creating?measureStarts():null;
  if(creating){
    for(const [i,result] of fits.rows.entries()){
      if(result.status==='exact')assignStart(frames[i],exactStart(result.recommended));
    }
    side.frames=frames;
  }
  let bi=0,li=0,scope='bay',zoom=1,proposed=null;
  let pickingStep=false,frame=null,levelFocus=false;
  let multi=false,selected=new Map();
  dialog.classList.add('q-edit');
  dialog.innerHTML=`
    <div class="q-work">
      <div class="q-identity">
        <input id="qName" aria-label="Side ${index+1} · Navn" maxlength="60" required value="${esc(quickName(side))}">
        <strong id="quickTitle">${quickMetres(total)}</strong>
        <details id="qPoint"><summary>Mere</summary>
          <div class="q-more">
            ${quickHelpMenu()}
            <button id="qEditLevels">Redigér etagetyper</button>
            <form id="qDoorForm"><label>Fast dørmarkering · meter fra venstre<input id="qDoor" inputmode="decimal"></label>
            <button>Opdatér markering</button></form>
            <small>Tøm for at fjerne markeringen. Den flytter ikke dele. Vælg Dør i et arbejdsfelt for at ændre dækket.</small>
          </div>
        </details>
      </div>
      <div class="q-bar q-tools">
        <button id="qFull">Vis hele siden</button>
        <button id="qMulti" aria-pressed="false">Markér flere</button>
        <button id="qMinus" aria-label="Zoom ud">−</button><button id="qPlus" aria-label="Zoom ind">+</button>
      </div>
      <div class="q-bar q-selection">
        <strong id="qCount" role="status" hidden></strong><button id="qClear" hidden>Ryd</button>
        <small id="qGridHint"></small>
      </div>
      <div id="qBoard" tabindex="-1" role="group" aria-label="Stillads forfra" aria-describedby="qGridHint"></div>
      <small class="q-key">A · Arbejdsetage &nbsp; M · Montagelag</small>
      <div id="qDock">
        <div id="qSkipped" role="status"></div>
        <div id="qStartWarning" role="status" hidden></div>
        <div id="qPanel"></div>
        <div id="qStatus" aria-live="polite"></div>
        <div id="qGates"></div>
        <details id="qExtras"><summary>Bundramme og fødder · Rørankre</summary>
          <div id="qManual"></div>
        </details>
        ${copied?'<small>Kopien er gemt. Annullér for at kassere efterfølgende ændringer.</small>':''}
        ${quickSideMeasure(side)}
      </div>
      <div id="qError" class="error" role="alert"></div>
    </div>
    <div class="q-bar q-editor-actions">
      <button id="quickCancel">Annullér</button>
      <button id="qUndo">Fortryd</button>
      <button id="qSave" class="primary">Gem side</button>
      <strong id="qStepHint" role="status" hidden></strong><button id="qStopStep" hidden>Annullér flytning</button>
    </div>`;
  const board=$('qBoard'),panel=$('qPanel');
  const current=()=>side.bays[bi];
  const doorText=()=>side.door==null?'':`Fast dør · ${quickMetres(side.door)} fra venstre`;
  const dock=$('qDock');
  dialog.addEventListener('click',e=>{
    if(!$('qPoint').contains(e.target))$('qPoint').open=false;
  },true);
  $('qDoor').value=side.door==null?'':String(side.door/1000).replace('.',',');
  function draw(){
    const {bays}=side,door=quickDoor(side,bays);
    for(const l of levels)for(const p of l.parts){
      if(p.accessId&&!accessNumbers.has(p.accessId))accessNumbers.set(p.accessId,accessNumbers.size+1);
    }
    const minimum=zoom===1?`min(16px,calc((100% - 44px) / ${bays.length}))`:44*zoom+'px';
    const widths=bays.map(b=>`minmax(${minimum},${b.length}fr)`).join(' ');
    const selectedGate=gateAt(bays[bi].id,li);
    const rows=levels.map((l,j)=>{
      const cells=bays.map((b,i)=>{
        const parts=l.parts.filter(p=>p.bay===b.id);
        const missing=l.omitted?.includes(b.id);
        const gate=gateAt(b.id,j);
        const swap=parts.find(p=>p.kind==='swap');
        const opening=!!gate||!!swap;
        const pressed=multi?selected.has(j*bays.length+i):frame===null&&!levelFocus&&
          (li===j&&bi===i||!!gate&&gate===selectedGate);
        const label=[`Fag ${i+1}, etage ${j+1}${gate?", "+quickGateLabel(side,gate):missing?", fjernet":""}`,...parts.map(p=>p.accessId?accessName(p):quickPartName(p))].join(', ');
        const target=pickingStep&&j===li&&i!==bi&&!accessBlock(cell(i,j));
        const mark=j===0&&door?.i===i;
        return `<button data-col="${i}" data-row="${j}" ${opening?'data-opening':''} aria-label="${esc(label)}${target?', muligt mål':pickingStep&&pressed?', kilde':''}" aria-pressed="${pressed}" data-target="${target}" data-source="${pickingStep&&pressed}" class="${gate?'q-gate':missing?'q-missing':swap?'q-door-cell':''}">
          ${gate?`Port ${side.gates.indexOf(gate)+1}<br>${gate.length/1000} m`:missing?'×':swap?'Dør':''}
          ${parts.map(p=>quickIcon(p.kind)+(p.accessId?`<b class="q-route">${accessNumbers.get(p.accessId)}</b>`:'')).join('')}
          ${mark?`<i class="q-door" style="left:${door.offset}%"></i>`:''}
        </button>`;
      }).join('');
      return `<button data-role="${j}" data-focus="${levelFocus&&li===j}" aria-label="Etage ${j+1}, ${quickRoleName(l)}, vælg etage">${l.role==='work'?'A':'M'}<br>${String(l.height/1000).replace('.',',')}</button>${cells}`;
    });
    const eligible=levels.at(-1).role==='work'&&side.job==='facade';
    const tops=bays.length>1&&(eligible||side.frames?.some(r=>r.hoist));
    const topRow=tops?`<span>Top</span><div></div>${bays.slice(1).map((_,k)=>{
      const i=k+1,on=!!side.frames?.[i].hoist;
      return `<button data-hoist="${i}" data-focus="${frame===i}" aria-label="Hejseramme-top, række ${i+1}" aria-pressed="${on}"
        ${multi||(!eligible&&!on)?'disabled':''}>${on?'✓':'+'}${i+1}</button>`;
    }).join('')}`:'';
    $('qMulti').setAttribute('aria-pressed',multi);
    const moving=!!proposed||pickingStep;
    dialog.classList.toggle('q-picking',pickingStep);
    $('qStepHint').hidden=$('qStopStep').hidden=!pickingStep;
    $('quickCancel').hidden=$('qSave').hidden=$('qUndo').hidden=pickingStep;
    if(pickingStep)$('qStepHint').textContent=`Flyt stigetrin · fra fag ${bi+1}, etage ${li+1}`;
    $('qUndo').disabled=moving||!history.length;
    $('qMulti').textContent=multi?'Afslut flervalg':'Markér flere';
    $('qFull').disabled=$('qMulti').disabled=moving;
    $('qClear').hidden=$('qCount').hidden=!multi;
    $('quickTitle').hidden=multi;
    $('qFull').hidden=$('qMulti').hidden=pickingStep;
    $('qGridHint').textContent=pickingStep?'Vælg et fremhævet felt på etage '+(li+1)+'.':proposed?'Flyt hele faget · vælg plads i forhåndsvisningen.':multi?'Tryk eller stryg i felterne. Rul på målene.':
      tops?'Tryk på et felt. Top · Hejseramme-top':'Tryk på et felt for at redigere.';
    board.classList.toggle('q-multi',multi);
    board.classList.toggle('q-fit',zoom===1);
    board.style.setProperty('--rows',levels.length+(tops?2:1));
    board.innerHTML=`<div class="q-grid" style="grid-template-columns:44px ${widths}">
      ${topRow}<span>m</span>${bays.map((b,i)=>`<button class="q-handle" data-col="${i}" aria-label="Fag ${i+1}, ${fmt(b.length/1000)} m" aria-pressed="${!multi&&frame===null&&!levelFocus&&i===bi}">${fmt(b.length/1000)}</button>`).join('')}
      ${rows.reverse().join('')}</div>`;
    $('qGates').innerHTML=!moving&&side.gates?.length?`
      ${side.gates.map(gate=>`<small>${quickGateLabel(side,gate)} · ${gate.length/1000} m · ${quickGateHeight(side,gate)}</small>`).join('')}
      <small>${quickGateReminder}</small>`:'';
    $('qStatus').innerHTML=quickWarning(door)+`<small>${doorText()}</small>`;
    for(const level of levels){
      for(const ladder of level.parts){
        if(ladder.kind!=='ladder'||!level.parts.some(p=>p.kind==='swap'&&p.bay===ladder.bay))continue;
        const number=bays.findIndex(b=>b.id===ladder.bay)+1;
        $('qStatus').innerHTML+=`<div class="q-warning" role="alert">Dørvalg i konflikt med stigeopgang · fag ${number} · ${quickMetres(level.height)}. Kræver kontrol.</div>`;
      }
    }
    $('qMinus').disabled=zoom===1;
    $('qPlus').disabled=zoom===3;
    $('qSave').disabled=moving;
    $('qPoint').hidden=multi||moving;
    $('qExtras').hidden=multi||moving;
    if(!$('qExtras').open||multi||moving)dock.scrollTop=0;
    panel.hidden=false;
    panel.replaceChildren();
    drawChoices(levels[li]);
    board.inert=!!proposed;
    if(proposed)return showOrder();
    if(pickingStep){
      panel.hidden=true;
      return;
    }
    if(multi)return batchPanel();
    const l=levels[li],parts=l.parts.filter(p=>p.bay===current().id);
    if(frame!==null||levelFocus){
      const row=frames[frame];
      panel.innerHTML=frame!==null?`<strong>Rammerække ${frame+1}</strong>
        <small>Hejseramme-top · ${row.hoist?'valgt':'fravalgt'}</small>`:
        `<strong>Etage ${li+1} · ${quickRoleName(l)}</strong><small>Dæk ${quickMetres(l.height)} over jord</small>`;
      if(frame!==null)panel.insertAdjacentHTML('beforeend','<button id="qGoStart">Bundramme · række '+(frame+1)+'</button>');
      else panel.insertAdjacentHTML('beforeend','<small>Etager er låst · ret under Mere</small>');
      return;
    }
    const step=parts.find(p=>p.kind==='ladder');
    const showAddAccess=!step||(scope==='bay'&&levels.some((_,j)=>!accessBlock(cell(bi,j))));
    const consolePart=parts.find(p=>p.kind==='console');
    const special=step||parts.some(p=>p.kind==='swap');
    panel.innerHTML=`
      <div class="q-context">
        <strong>Fag ${bi+1} · Etage ${li+1}</strong>
        <small>${quickRoleName(l)} · ${quickMetres(l.height)}${parts.length?' · '+esc(parts.map(quickPartName).join(', ')):''}</small>
      </div>
      ${accessPanel(step)}
      ${special?doorChoice(l,parts):''}
      <div class="q-pair">
        <div class="q-help-line"><select id="qScope" aria-label="Område for diagonal, stige eller konsol">
          <option value="bay">Hele faget</option><option value="cell">Kun feltet</option>
          <option value="level">Konsol · etage ${li+1}</option><option value="side">Konsol · hele siden</option>
        </select>
        ${quickHelpButton('scope')}</div>
        ${special?'':doorChoice(l,parts)}
      </div>
      <div class="q-pair">
        <button data-part="brace" aria-pressed="${affected().every(level=>level.parts.some(p=>p.bay===current().id&&p.kind==='brace'))}">${quickIcon('brace')}Diagonal</button>
        ${showAddAccess?`<button data-part="ladder">${quickIcon('ladder')}Tilføj stigeopgang</button>`:''}
      </div>
      <div class="q-pair"><select id="qConsole" aria-label="Konsol"><option value="">Ingen konsol</option>
        ${quickConsoles.map(c=>`<option value="${esc(c.id)}" ${c.id===consolePart?.catalogId?'selected':''}>${esc(quickConsoleLabel(c))}</option>`).join('')}</select>
        <button id="qApply">Anvend konsolvalg</button></div>`;
    if(l.omitted?.includes(current().id)){
      const bar=panel.firstElementChild;
      panel.replaceChildren(bar);
      const gate=gateAt(current().id,li);
      panel.insertAdjacentHTML('beforeend',gate?`<div class="q-opening-actions">
        <small>${quickGateLabel(side,gate)} · ${gate.length/1000} m · ${quickGateHeight(side,gate)}</small>
        <div class="q-pair"><button data-edit-gate="${esc(gate.id)}">Redigér port</button>
          <button data-remove-gate="${esc(gate.id)}">Fjern port</button></div></div>`:
        '<small>Feltet er fjernet.</small><button id="qReinstate">Genskab felt</button>');
    }else {
      $('qScope').value=scope;
      highlightScope();
    }
    if(bays.length>1){
      const move='<button id="qMove">Flyt hele faget</button>';
      const actions=panel.querySelector('.q-access,#qDoorChoice:has(.q-opening-actions),.q-opening-actions');
      if(actions)actions.insertAdjacentHTML('afterend',move);
      else panel.firstElementChild.insertAdjacentHTML('beforeend',move);
    }
  }
  function highlightScope(){
    // The wider scopes belong to consoles only. Door choices always use the selected cell.
    const wide=scope==='level'||scope==='side';
    panel.querySelectorAll('[data-part]').forEach(button=>button.disabled=wide);
    for(const button of board.querySelectorAll('[data-row]')){
      const i=+button.dataset.col,j=+button.dataset.row;
      const inScope=(wide||i===bi)&&(scope==='bay'||scope==='side'||j===li);
      button.classList.toggle('q-scope',inScope&&!levels[j].omitted?.includes(side.bays[i].id));
    }
  }
  function cell(i,j){
    const l=levels[j],b=side.bays[i];
    const parts=l.parts.filter(p=>p.bay===b.id);
    return {i,j,l,b,parts,missing:l.omitted?.includes(b.id),
      place:`Fag ${i+1} · Etage ${j+1}`};
  }
  // Only new steps share an ID. Older registrations have no reliable route.
  const accessNumbers=new Map();
  function accessName(step){
    if(!step.accessId)return 'Tidligere stigefelt';
    return 'Opgang '+accessNumbers.get(step.accessId);
  }
  function accessPanel(step){
    if(!step)return '';
    return `<div class="q-access">
      <strong>${accessName(step)} · Etage ${li+1}</strong>
      <div class="q-pair"><button id="qAccessMove">Flyt stigetrin</button>
        <button id="qAccessDelete" class="danger">${step.accessId?'Slet opgang':'Slet trin'}</button></div>
    </div>`;
  }
  function accessBlock(c){
    if(gateAt(c.b.id,c.j))return 'Feltet indgår i en port.';
    if(c.missing)return 'Feltet er fjernet.';
    if(c.parts.some(p=>p.kind==='swap'))return 'Konflikt med dørvalg.';
    const step=c.parts.find(p=>p.kind==='ladder');
    return step?'Her er allerede en stige · '+accessName(step)+'.':'';
  }
  function addAccess(cells){
    const draft=structuredClone(levels),groups=new Map(),changes=[],skipped=[];
    for(const c of cells){
      const reason=accessBlock(c);
      if(reason){
        skipped.push(c.place+' · '+reason);
        continue;
      }
      const bay=c.b.id;
      if(!groups.has(bay))groups.set(bay,quickId());
      draft[c.j].parts.push({kind:'ladder',id:quickId(),bay,accessId:groups.get(bay)});
      changes.push(c.place+' · '+(c.l.role==='work'?'Lemdæk og løs stige':'Montagelag · optælling uafklaret'));
    }
    previewAccess('Tilføj stigeopgang',draft,changes,skipped,
      groups.size?'Én ny opgang pr. fag med gyldige trin.':'Ingen gyldige trin.');
  }
  function editAccess(remove,target){
    const step=cell(bi,li).parts.find(p=>p.kind==='ladder');
    const draft=structuredClone(levels),name=accessName(step);
    if(remove){
      const changes=[];
      for(const [j,l] of draft.entries()){
        l.parts=l.parts.filter(p=>{
          if(p.kind!=='ladder'||(step.accessId?p.accessId!==step.accessId:p.id!==step.id))return true;
          changes.push(cell(side.bays.findIndex(b=>b.id===p.bay),j).place);
          return false;
        });
      }
      return previewAccess('Slet · '+name,draft,changes,[],'Disse trin fjernes.');
    }
    const c=cell(target,li);
    const reason=target===bi?'Trinnet er allerede her.':accessBlock(c);
    if(reason)return showReason(c.place+' · '+reason);
    pickingStep=false;
    draw();
    draft[li].parts.find(p=>p.id===step.id).bay=c.b.id;
    previewAccess('Flyt stigetrin · '+name,draft,
      [`Etage ${li+1} · Fag ${bi+1} → Fag ${target+1} (${quickMetres(c.b.length)})`],[],
      'Øvrige trin bevares.',target);
  }
  function previewAccess(title,draft,changes,skipped,detail,target=bi){
    const prompt=document.createElement('dialog');
    prompt.id='qAccessDialog';
    prompt.className='q-confirm';
    const list=rows=>rows.map(esc).join('<br>');
    prompt.innerHTML=`<div class="q-help-line"><h3>${esc(title)}</h3>${quickHelpButton('ladder')}</div><p>${esc(detail)}</p>
      ${list(changes)}
      ${skipped.length?`<p class="q-warning"><b>Sprunget over</b><br>${list(skipped)}</p>`:''}
      <button id="qAccessApply" class="primary" ${changes.length?'':'disabled'}>Anvend ændring</button>
      <button id="qAccessCancel">Annullér</button>`;
    dialog.append(prompt);
    prompt.onclose=()=>prompt.remove();
    prompt.onclick=e=>{
      e.stopPropagation();
      if(e.target.id==='qAccessCancel')prompt.close();
      if(e.target.id==='qAccessApply'&&changes.length){
        prompt.close();
        commitFields(draft,skipped);
        if(target!==bi){
          bi=target;
          draw();
        }
      }
    };
    prompt.showModal();
  }
  function mark(btn,add){
    const i=+btn.dataset.col,j=+btn.dataset.row,key=j*side.bays.length+i;
    if(add&&selected.has(key))return;
    if(!selected.has(key))selected.set(key,{i,j});
    else selected.delete(key);
    btn.setAttribute('aria-pressed',selected.has(key));
    updateSelection();
  }
  function updateSelection(){
    panel.hidden=!selected.size;
    $('qCount').textContent=selected.size+' valgt';
    $('qClear').disabled=!selected.size;
    panel.querySelectorAll('[data-batch]').forEach(b=>{
      b.disabled=!selected.size;
      b.dataset.action??=b.textContent;
      b.textContent=b.dataset.action+' · '+selected.size+(selected.size===1?' felt':' felter');
    });
  }
  function batchPanel(){
    panel.innerHTML=`
      <div class="q-bar"><strong>Valgte felter</strong>${quickHelpButton('grid')}</div>
      <div class="q-pair">
        <button data-batch="brace">Tilføj diagonal</button>
        <button data-batch="ladder">Tilføj stigeopgang</button>
      </div>
      <div class="q-pair">
        <select id="qConsole" aria-label="Konsolbredde">
          ${quickConsoles.map(c=>`<option value="${esc(c.id)}">${esc(quickConsoleLabel(c))}</option>`).join('')}
          <option value="">Ingen konsol</option>
        </select>
        <button data-batch="console">Anvend konsolvalg</button>
      </div>
      <div class="q-pair">
        <button data-batch="door" id="qDoorStart">Dør</button>
        <button data-batch="gate">Lav portåbning</button>
      </div>
      <div class="q-pair">
        <button data-batch="remove" class="danger">Fjern felter</button>
        ${levels.some(l=>l.omitted?.length)?'<button data-batch="restore">Genskab tomme felter</button>':''}
      </div>`;
    updateSelection();
  }
  function doorBlock({missing,parts,l}){
    if(missing)return 'Feltet er fjernet.';
    if(parts.some(p=>p.kind==='ladder'))return 'Konflikt med stigeopgang. Afklar feltet før dørvalg.';
    return l.role!=='work'?'Montagelag · hoveddækket er uafklaret.':'';
  }
  function report(messages){
    $('qSkipped').textContent=messages.length?
      $('qName').value+' · Sprunget over\n'+messages.join('\n'):'';
  }
  function gateAt(bay,j){
    return side.gates?.find(g=>g.bays.includes(bay)&&j<quickGateTop(side,g));
  }
  function showReason(reason){
    if(pickingStep){
      $('qStepHint').textContent='Flyt stigetrin · '+reason;
      return;
    }
    $('qSkipped').textContent=reason;
    $('qSkipped').scrollIntoView({block:'nearest'});
  }
  function startGate(cells){
    if(!cells.some(c=>c.j===0))return showReason('Markér porten fra nederste etage.');
    const top=1+Math.max(...cells.map(c=>c.j));
    if(!levels[top])return showReason('Porten kræver en etage over åbningen. Markér fra nederste etage og lad øverste etage stå.');
    const left=Math.min(...cells.map(c=>c.i)),right=Math.max(...cells.map(c=>c.i));
    // The selection contains each cell once. Only a filled rectangle reaches this area.
    if(cells.length!==(right-left+1)*top)
      return showReason('Markér de samme sammenhængende fag på hver etage uden huller.');
    const bays=side.bays.slice(left,right+1).map(b=>b.id);
    const gate={id:quickId(),level:levels[0].id,bays,removedParts:[]};
    const issue=gateIssue(gate,0,top);
    if(issue)return showReason(issue);
    chooseGate(gate,top>1?levels[top].id:null);
  }
  function gateIssue(gate,from,top){
    for(let j=from;j<top;j++){
      for(const bay of gate.bays){
        const c=cell(side.bays.findIndex(b=>b.id===bay),j);
        if(gateAt(bay,j))return c.place+' overlapper en eksisterende port. Vælg andre felter.';
        if(c.missing)return c.place+' er allerede fjernet. Genskab feltet først.';
        const conflict=c.parts.find(p=>p.kind==='swap'||p.kind==='ladder');
        if(conflict)return c.place+' · '+quickPartName(conflict)+' skal fjernes først.';
      }
    }
    // When lowering the opening, its own omitted next level is restored.
    if(top>=from){
      const missing=gate.bays.find(id=>levels[top].omitted?.includes(id));
      if(missing)return cell(side.bays.findIndex(b=>b.id===missing),top).place+
        ' mangler feltet på etagen over porten.';
    }
    return '';
  }
  function gatePlan(gate,from,top){
    const draft=structuredClone(levels),entry={...gate,removedParts:[]};
    if(top>1)entry.above=levels[top].id;
    else delete entry.above;
    const retained=new Set(levels.slice(0,top).map(l=>l.id));
    const restoring=new Map(draft.slice(top,from).map(l=>[l.id,l]));
    for(const level of restoring.values()){
      level.omitted=level.omitted.filter(id=>!gate.bays.includes(id));
      if(!level.omitted.length)delete level.omitted;
    }
    for(const part of gate.removedParts){
      const {level=gate.level,...choice}=part;
      if(retained.has(level))entry.removedParts.push(part);
      else restoring.get(level).parts.push(choice);
    }
    for(let j=from;j<top;j++){
      const level=draft[j];
      for(const bay of gate.bays){
        for(const part of level.parts.filter(p=>p.bay===bay)){
          entry.removedParts.push(j?{...part,level:level.id}:part);
        }
        omitCell(level,bay);
      }
    }
    return {draft,entry};
  }
  function chooseGate(gate,initialHeight){
    const editing=gate.length!=null,from=editing?quickGateTop(side,gate):0;
    const canResize=gate.removedParts!==undefined;
    const prompt=document.createElement('dialog');
    prompt.id='qGateDialog';
    prompt.className='q-confirm';
    prompt.setAttribute('aria-labelledby','qGateTitle');
    const positions=quickGatePositions(side.bays,gate);
    const width=positions.reduce((sum,i)=>sum+side.bays[i-1].length,0);
    prompt.innerHTML=`<div class="q-help-line"><h3 id="qGateTitle">${editing?'Redigér port':'Lav portåbning'}</h3>${quickHelpButton('gate')}</div>
      <p>Fag ${positions.join(', ')} · Bredde ${quickMetres(width)}</p>
      <label>Højde til dækket over porten
        <select id="qGateHeight" ${canResize?'':'disabled'}>
          ${editing?'':'<option value="">Vælg højde</option>'}
          ${levels.slice(1).map((l,i)=>`<option value="${esc(l.id)}" ${i+1===from?'selected':''}>
            ${quickMetres(l.height)} · etage ${i+2} bevares</option>`).join('')}
        </select>
      </label>
      ${canResize?'':'<small>Højden er låst. Den tidligere port har ingen oversigt over fjernede delvalg.</small>'}
      <div id="qGateArea" aria-live="polite"></div>
      <small id="qGateRef">Skitsemål til dækket over porten.</small>
      <strong>Vælg drager</strong>
      ${[6000,8000].map(mm=>`<button data-beam="${mm}" aria-pressed="${mm===gate.length}">${quickBeamLabel(mm)}</button>`).join('')}
      <div id="qGatePreview" aria-live="polite"></div>
      <small>${quickGateReminder}.</small>
      <button id="qGateApply" class="primary" disabled>Anvend ændring</button>
      <button id="qGateCancel">Annullér</button>`;
    dialog.append(prompt);
    let next,length=gate.length;
    const height=prompt.querySelector('#qGateHeight');
    if(initialHeight)height.value=initialHeight;
    const area=prompt.querySelector('#qGateArea');
    const apply=prompt.querySelector('#qGateApply');
    const preview=prompt.querySelector('#qGatePreview');
    const beams=[...prompt.querySelectorAll('[data-beam]')];
    // Preview a height override without changing the selection or the undo stack.
    const fields=[...board.querySelectorAll('[data-row]')].filter(b=>positions.includes(+b.dataset.col+1));
    const original=fields.map(b=>b.getAttribute('aria-pressed'));
    function highlight(top){
      fields.forEach((b,i)=>b.setAttribute('aria-pressed',top?+b.dataset.row<top:original[i]));
    }
    function refresh(){
      const top=levels.findIndex(l=>l.id===height.value);
      apply.disabled=true;
      next=null;
      area.replaceChildren();
      const issue=top<1?'Vælg først højden.':gateIssue(gate,from,top);
      highlight(issue?0:top);
      for(const btn of beams){
        btn.disabled=!!issue;
        btn.setAttribute('aria-pressed',String(Number(btn.dataset.beam)===length));
      }
      if(issue){
        preview.textContent=issue;
        return;
      }
      const {draft,entry}=top===from?{draft:levels,entry:gate}:gatePlan(gate,from,top);
      const updated={...entry,length};
      const gates=editing?side.gates.map(g=>g.id===gate.id?updated:g):[...(side.gates||[]),updated];
      const restored=new Set();
      for(let j=top;j<from;j++)for(const i of positions)restored.add(j*side.bays.length+i-1);
      const above=`Etage ${top+1} · ${quickMetres(levels[top].height)}`;
      const count=positions.length*top;
      area.innerHTML=`<p>Etage ${top===1?'1':'1–'+top} · ${count} ${count===1?'felt':'felter'}</p>
        <div class="q-front">${quickFront({...side,levels:draft,gates},320,175,true,restored)}</div>
        <small>${above} ${restored.size?'genskabes som dækket over porten. Grønne felter genskabes.':'bliver liggende over porten.'}</small>`;
      if(length==null){
        preview.textContent='Vælg 6 eller 8 m aludrager.';
      }else if(top===from&&length===gate.length){
        preview.textContent='Valget er uændret.';
      }else{
        preview.innerHTML=gateDelta(draft,gates);
        next={draft,gates};
        apply.disabled=false;
      }
    }
    prompt.onclose=()=>prompt.remove();
    prompt.oncancel=()=>highlight(0);
    height.onchange=e=>{e.stopPropagation();refresh();};
    prompt.onclick=e=>{
      e.stopPropagation();
      const btn=e.target.closest('button');
      if(!btn)return;
      if(btn.id==='qGateCancel'){
        highlight(0);
        return prompt.close();
      }
      if(btn.id==='qGateApply'&&next){
        prompt.close();
        commitFields(next.draft,[],next.gates);
        return;
      }
      if(btn.dataset.beam){
        length=Number(btn.dataset.beam);
        refresh();
      }
    };
    refresh();
    prompt.showModal();
  }
  function gateDelta(draft,gates){
    // Compare whole-side counts so shared supports stay in the preview.
    const before=quickMaterials(side).lines;
    const after=quickMaterials({...side,levels:draft,gates}).lines;
    function delta(a,b){
      const counts=new Map(b.map(line=>[line.key,line.qty]));
      const changes=[];
      for(const {key,label,qty} of a){
        const n=qty-(counts.get(key)||0);
        if(n>0)changes.push(n+' × '+esc(label));
      }
      return changes.join('<br>')||'Ingen dele';
    }
    return `<p><b>Før · udgår</b><br>${delta(before,after)}</p>
      <p><b>Efter · tilføjes</b><br>${delta(after,before)}</p>`;
  }
  function removeGate(gate){
    if(!gate.removedParts)return showReason('Den tidligere port har ingen oversigt over fjernede delvalg. Porten kan ikke fjernes sikkert.');
    const {draft}=gatePlan(gate,quickGateTop(side,gate),0);
    const next=side.gates.filter(g=>g.id!==gate.id);
    const prompt=document.createElement('dialog');
    prompt.id='qGateDialog';
    prompt.className='q-confirm';
    prompt.setAttribute('aria-labelledby','qGateTitle');
    prompt.innerHTML=`<h3 id="qGateTitle">Fjern port?</h3>
      <p>${quickGateLabel(side,gate)} · portens felter og deres gemte valg genskabes.</p>
      ${gateDelta(draft,next)}
      <small>Etagen over og de øvrige felter bevares.</small>
      <button id="qGateRemove" class="danger">Fjern port</button>
      <button id="qGateCancel">Annullér</button>`;
    dialog.append(prompt);
    prompt.onclose=()=>prompt.remove();
    prompt.onclick=e=>{
      e.stopPropagation();
      if(e.target.id==='qGateCancel')prompt.close();
      if(e.target.id==='qGateRemove'){
        prompt.close();
        commitFields(draft,[],next);
      }
    };
    prompt.showModal();
  }
  function omitCell(level,bay){
    level.parts=level.parts.filter(p=>p.bay!==bay);
    (level.omitted??=[]).push(bay);
  }
  function batch(action,cells=[...selected.values()].map(({i,j})=>cell(i,j))){
    if(action==='ladder')return addAccess(cells);
    if(action==='gate')return startGate(cells);
    if(action==='restore'||action==='remove'){
      const blocked=cells.find(c=>action==='restore'?gateAt(c.b.id,c.j):
        side.gates?.some(g=>quickGateTop(side,g)===c.j&&g.bays.includes(c.b.id)));
      if(blocked)return showReason(blocked.place+(action==='restore'?
        ' indgår i en port og kan ikke genskabes separat.':
        ' ligger over en port og kan ikke fjernes.'));
    }
    const skipped=[],valid=[];
    for(const c of cells){
      let reason='';
      if(action==='restore')reason=c.missing?'':'Feltet er allerede med.';
      else if(c.missing)reason='Feltet er fjernet.';
      else if(action==='door')reason=doorBlock(c)||doorRestoreIssue(c);
      if(reason)skipped.push(c.place+' · '+reason);
      else valid.push(c);
    }
    if(!valid.length)return report(skipped);
    if(action==='door')return chooseDoor(false,valid,skipped);
    const draft=structuredClone(levels);
    for(const {j,b,place} of valid){
      const l=draft[j],bay=b.id;
      if(action==='remove'){
        omitCell(l,bay);
      }else if(action==='restore'){
        l.omitted=l.omitted.filter(id=>id!==bay);
        if(!l.omitted.length)delete l.omitted;
      }else if(action==='console'){
        if(!setConsole(l,bay,$('qConsole').value))skipped.push(place+' · Uændret konsolvalg.');
      }else if(l.parts.some(p=>p.kind===action&&p.bay===bay)){
        skipped.push(place+' · Allerede valgt.');
      }else l.parts.push({id:quickId(),kind:action,bay});
    }
    if(action==='remove'){
      const prompt=document.createElement('dialog');
      prompt.className='q-confirm';
      prompt.innerHTML=`<h3>Fjern ${valid.length} ${valid.length===1?"felt":"felter"}?</h3>
        ${skipped.length?'<div class="q-warning">Sprunget over<br>'+skipped.map(esc).join('<br>')+'</div>':''}
        <p>Felternes dæk og egne tilvalg fjernes. Faglængder, rammerækker og nabofelternes støtter bevares.</p>
        <small>${valid.map(c=>c.place).join('<br>')}</small>
        <button id="qRemoveApply" class="danger">Fjern felter</button>
        <button id="qRemoveCancel">Annullér</button>`;
      dialog.append(prompt);
      prompt.onclose=()=>prompt.remove();
      prompt.onclick=e=>{
        e.stopPropagation();
        if(e.target.id==='qRemoveApply')commitFields(draft,skipped);
        if(e.target.closest('button'))prompt.close();
      };
      prompt.showModal();
    }else commitFields(draft,skipped);
  }
  // A gate and its omitted fields are one edit. Row settings stay independent.
  function commitFields(draft,skipped=[],gates=side.gates){
    const previous=side.gates;
    const before=[];
    function assign(l,{parts,omitted}){
      l.parts=parts;
      if(omitted)l.omitted=omitted;
      else delete l.omitted;
    }
    draft.forEach((next,j)=>{
      const l=levels[j];
      if(JSON.stringify(l)===JSON.stringify(next))return;
      before.push({l,parts:l.parts,omitted:l.omitted});
      assign(l,next);
    });
    if(before.length||gates!==previous){
      if(gates!==previous){
        if(gates.length)side.gates=gates;
        else delete side.gates;
      }
      history.push({bi,li,undo(){
        before.forEach(saved=>assign(saved.l,saved));
        if(previous)side.gates=previous;
        else delete side.gates;
      }});
      selected.clear();
      draw();
    }
    report(skipped);
  }
  function toggleHoist(i){
    const hadFrames=!!side.frames;
    side.frames=frames;
    const row=frames[i];
    row.hoist=!row.hoist;
    history.push({bi,li,undo(){
      row.hoist=!row.hoist;
      if(!hadFrames&&frames.every(r=>!r.start&&!r.hoist))delete side.frames;
    }});
  }
  function doorRestoreIssue({parts}){
    const swap=parts.find(p=>p.kind==='swap'),consolePart=parts.find(p=>p.kind==='console');
    if(!swap)return '';
    if(swap.replacement!==undefined&&!Object.hasOwn(swap,'removedConsole')&&!consolePart)
      return 'Det tidligere dørvalg viser ikke, om det fjernede et konsoldæk. Delvalgene bevares.';
    if(swap.removedConsole&&consolePart&&swap.removedConsole.catalogId!==consolePart.catalogId)
      return 'Konflikt med et senere konsolvalg i feltet. Delvalgene bevares.';
    return '';
  }
  function doorCell(id){
    const j=levels.findIndex(l=>l.parts.some(p=>p.kind==='swap'&&p.id===id));
    const swap=levels[j].parts.find(p=>p.id===id);
    return cell(side.bays.findIndex(b=>b.id===swap.bay),j);
  }
  function doorChoice(l,parts){
    const swap=parts.find(p=>p.kind==='swap');
    const blocked=doorBlock({parts,l});
    const currentChoice=!swap?'':swap.replacement===undefined?'Tidligere dørvalg med to klo-dæk. Bevares, indtil du ændrer det.':
      swap.replacement==='claw'?'1 klo-dæk à '+fmt(current().length/1000)+' m i rammen.':'Ingen erstatning i rammen.';
    return `<div id="qDoorChoice">
      ${currentChoice?`<small>${currentChoice}</small>`:''}
      ${blocked?`<small class="${swap?'q-warning':''}">${swap?'Dør':'Dør ikke mulig'} · ${blocked}</small>`:''}
      <div class="q-pair ${swap?'q-opening-actions':''}">
      ${blocked?'':`<button id="qDoorStart" ${swap?`data-door-id="${esc(swap.id)}"`:''}>${swap?'Redigér dør':quickIcon('swap')+' Dør i feltet'}</button>`}
      ${swap?`<button id="qSwapRemove" data-door-id="${esc(swap.id)}">Fjern dør</button>`:''}
      </div>
    </div>`;
  }
  function chooseDoor(remove,cells=[cell(bi,li)],skipped=[]){
    const issue=cells.map(doorRestoreIssue).find(Boolean);
    if(issue)return showReason(issue);
    const existing=cells.length===1&&cells[0].parts.find(p=>p.kind==='swap');
    const consoleAt=c=>c.parts.find(p=>p.kind==='console')||c.parts.find(p=>p.kind==='swap')?.removedConsole;
    const brackets=cells.filter(consoleAt);
    const places=items=>items.map(c=>c.place+' · '+fmt(c.b.length/1000)+' m').join('<br>');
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
      if(id==='qDoorLegacy')preview(undefined);
      if(id==='qSwap'){
        if(!brackets.length)return preview('claw');
        const info=brackets.map(c=>{
          const name=catalogPart(consoleAt(c).catalogId).label;
          const decks=Object.entries(quickConsoleDecks[name]||{}).map(([type,n])=>n+' '+type+' à '+fmt(c.b.length/1000)+' m');
          return c.place+' · '+esc(name)+' cm · '+decks.join(' + ');
        });
        const kept=!!existing&&cells[0].parts.some(p=>p.kind==='console');
        show('Behold konsoldækket?',`<p>${info.join('<br>')}</p>
          <div class="q-pair"><button id="qKeep" aria-pressed="${kept}">Ja, behold</button><button id="qDrop" aria-pressed="${!!existing?.removedConsole&&!kept}">Nej, fjern</button></div>`);
      }
      if(id==='qKeep'||id==='qDrop')preview('claw',id==='qDrop');
    };
    function show(title,body){
      choice.innerHTML=`<small>${cells.length===1?cells[0].place+' · '+quickMetres(cells[0].l.height):cells.length+' gyldige felter'}</small>
        ${skipped.length?'<div class="q-warning">Sprunget over<br>'+skipped.map(esc).join('<br>')+'</div>':''}
        <div class="q-help-line"><h3 id="qDoorTitle">${title}</h3>${quickHelpButton('door')}</div>${body}
        <button id="qDoorCancel">Annullér</button><small>En fast dørmarkering ændrer ingen dele. Ingen montagegodkendelse.</small>`;
      choice.scrollTop=0;
    }
    function preview(replacement,drop=false){
      const draft=structuredClone(levels),targets=new Set(),supports=new Set();
      for(const {i,j,b,l} of cells){
        const bay=b.id,level=draft[j];
        const pos=level.parts.findIndex(p=>p.bay===bay&&p.kind==='swap');
        const swap=level.parts[pos];
        const installed=level.parts.find(p=>p.bay===bay&&p.kind==='console');
        const removed=swap?.removedConsole;
        if(replacement===null){
          level.parts.splice(pos,1);
        }else if(swap){
          if(replacement!==undefined)swap.replacement=replacement;
        }else level.parts.push({id:quickId(),kind:'swap',bay,replacement,removedConsole:null});
        if(drop&&installed){
          (swap||level.parts.at(-1)).removedConsole=installed;
          level.parts=level.parts.filter(p=>p.id!==installed.id);
        }else if(removed&&(replacement===null||replacement==='claw'&&!drop)){
          if(!installed)level.parts.push(removed);
          if(replacement!==null)swap.removedConsole=null;
        }
        targets.add(l.id+':'+bay);
        for(const row of [i+1,i+2])supports.add(l.id+':'+row);
      }
      // Count all affected cells together, including each shared support once.
      function count(levels){
        const result=new Map();
        for(const {key,label,sources} of quickMaterials({...side,levels}).lines){
          for(const s of sources){
            const support=key.startsWith('console:')&&supports.has(s.level+':'+s.position);
            if(!support&&!targets.has(s.level+':'+s.bay))continue;
            // The legacy pair includes the claw already in the frame.
            const place=support?' · række '+s.position:s.use&&!key.startsWith('claw:')?' · '+s.use:'';
            const name=label+place;
            result.set(name,(result.get(name)||0)+s.qty);
          }
        }
        return result;
      }
      const before=count(levels),after=count(draft);
      const removed=[],added=[],kept=[];
      for(const name of new Set([...before.keys(),...after.keys()])){
        const a=before.get(name)||0,b=after.get(name)||0;
        if(a>b)removed.push((a-b)+' × '+name);
        if(b>a)added.push((b-a)+' × '+name);
        if(a&&b)kept.push(Math.min(a,b)+' × '+name);
      }
      const list=items=>items.map(esc).join('<br>')||'Intet';
      const changed=draft.some((l,j)=>JSON.stringify(l)!==JSON.stringify(levels[j]));
      show(remove?'Fjern dør?':'Før og efter',`<p><b>Fjernes</b><br>${list(removed)}</p>
        <p><b>Tilføjes</b><br>${list(added)}</p>
        <p><b>Beholdes</b><br>${list(kept)}</p>
        ${changed?'':'<small>Valget er uændret.</small>'}
        <button class="primary" id="qDoorApply" ${changed?'':'disabled'}>${remove?'Fjern dør':'Anvend ændring'}</button>`);
      choice.querySelector('#qDoorApply').onclick=()=>{
        choice.close();
        commitFields(draft,skipped);
      };
    }
    const currentConsole=existing&&consoleAt(cells[0]);
    const consoleStatus=currentConsole?`<small>Valgt nu · Konsoldæk ${cells[0].parts.some(p=>p.kind==='console')?'beholdt':'fjernet'}</small>`:'';
    if(remove)preview(null);
    else show('Erstat hoveddækket med et klo-dæk?',`<p>${places(cells)}</p>${consoleStatus}${brackets.length?'':'<p>Ingen konsol eller konsoldæk i feltet.</p>'}
      ${existing&&existing.replacement===undefined?'<button id="qDoorLegacy" aria-pressed="true">Behold tidligere valg med to klo-dæk</button>':''}
      <div class="q-pair"><button id="qSwap" aria-pressed="${existing?.replacement==='claw'}">Ja, ét klo-dæk</button>
        <button id="qSwapEmpty" aria-pressed="${existing?.replacement==='none'}">Nej, ingen erstatning</button></div>`);
    choice.showModal();
  }
  function rowGround(id){
    if(!flat)return ground.get(id)||{};
    return {inner:flatGround,outer:flatGround,...flatOverrides.get(id)};
  }
  function measureStarts(key=''){
    return engine().quickStartSuggestions({
      deckMm:levels[0].height,
      padMm:quickFoundationMm(pad),
      allowedKeys:key?[key]:[...starts.keys()],
      rows:frames.map(({id})=>{
        const values=rowGround(id);
        return {id,innerGroundMm:quickFoundationMm(values.inner),outerGroundMm:quickFoundationMm(values.outer)};
      })
    });
  }
  function startOptions(selected,fit){
    const labels=new Map(fit?.candidates.map(c=>[c.variantKey,quickStartFitLabel(c)]));
    return heights.map(height=>{
      const options=variants.filter(f=>f.nominalMm===height).sort((a,b)=>a.insertMm-b.insertMm);
      return `<optgroup label="${quickCm(height)}">${options.map(f=>{
        const detail=[f.insertMm?quickCm(f.insertMm)+' indstik':'Uden indstik','bygger '+quickCm(f.buildMm),labels.get(f.key)]
          .filter(Boolean).join(' · ');
        return `<option value="${f.key}" ${f.key===selected?'selected':''}>${esc(detail)}</option>`;
      }).join('')}</optgroup>`;
    }).join('');
  }
  function exactStart(fit){
    if(fit?.status==='exact')return {start:fit.variantKey,feet:[fit.inner,fit.outer]};
  }
  function sameStart(row,choice){
    return row.start===choice.start&&choice.feet.every((f,i)=>
      row.feet?.[i]?.type===f.type&&row.feet[i].heightMm===f.heightMm);
  }
  function currentFit(row,result){
    return result.candidates.find(c=>c.variantKey===row.start);
  }
  function startIssue(row,result){
    const fit=currentFit(row,result);
    if(fit?.status==='exact'){
      return sameStart(row,exactStart(fit))?'':'Fodindstillingerne passer ikke til målene. Forslaget er '+
        quickCm(fit.inner.heightMm)+' inde og '+quickCm(fit.outer.heightMm)+' ude.';
    }
    if(!row.start&&result.status==='exact')return 'Vælg bundramme.';
    const near=fit||result.recommended;
    return near?starts.get(near.variantKey).label+' · '+quickStartFitLabel(near):quickStartFitLabel(result);
  }
  function drawChoices(l){
    const rows=fits?.rows||[];
    const issues=creating?frames.map((row,i)=>startIssue(row,rows[i])):[];
    const warning=$('qStartWarning'),n=issues.filter(Boolean).length;
    warning.hidden=!n;
    if(n){
      const i=issues.findIndex(Boolean);
      warning.className='q-warning';
      warning.textContent=(n===frames.length?'Alle rækker':'Række '+(i+1)+(n>1?' og '+(n-1)+' andre':''))+
        ' kræver valg under Bundramme og fødder. '+issues[i];
    }
    $('qManual').innerHTML=`
      <strong>Fag ${bi+1} · Etage ${li+1} · ${quickMetres(l.height)}</strong>
      <div class="q-help-line"><label>Registrerede rørankre på etage ${li+1}
        <input id="qAnchors" type="number" inputmode="numeric" min="0" max="1000" value="${l.anchors?.qty||0}">
      </label>${quickHelpButton('anchors')}</div>
      <section id="qStarts">
        <h3>Bundramme og fødder · ${frames.length} rækker</h3>
        ${creating?'<small id="qAutoStart"></small>':''}
        <small>Byggehøjde for rammen alene.${!creating&&frames.some(row=>row.feet)?' Et ændret rammevalg fjerner beregnede fodindstillinger.':''}</small>
        <button id="qSuggestStarts">Foreslå bundrammer</button>
        <label>Hele siden<select id="qStartAll">
          <option value="">Vælg variant</option>${startOptions()}
        </select></label>
        <button id="qStartUse" disabled>Brug på alle rammerækker</button>
        <small id="qStartStatus" role="status"></small>
        <strong>Fra venstre</strong>
        ${frames.map((row,i)=>`<div data-start-row><label>Række ${i+1}${row.start?' · '+quickCm(starts.get(row.start).nominalMm):''}<select data-start="${esc(row.id)}">
          <option value="">Ikke valgt</option>${startOptions(row.start,rows[i])}
        </select></label>
        ${row.feet?`<small>Inderfod ${quickFootLabel(row.feet[0])} · Yderfod ${quickFootLabel(row.feet[1])}</small>`:''}
        ${issues[i]?`<small class="q-warning">${esc(issues[i])}</small>`:''}
        ${manualRows.has(row.id)&&rows[i].status==='exact'?`<button data-auto-start="${esc(row.id)}">Brug automatisk valg igen</button>`:''}</div>`).join('')}
      </section>`;
    if(creating){
      const row=frames[0],automatic=frames.filter((r,i)=>!manualRows.has(r.id)&&!issues[i]).length;
      const uniform=!n&&!manualRows.size&&frames.every(r=>sameStart(r,row));
      const summary=uniform&&row.feet[0].heightMm===row.feet[1].heightMm?
        'Automatisk · '+starts.get(row.start).label+' · '+(row.feet[0].type==='long'?'Lange':'Almindelige')+
          ' fødder på '+quickCm(row.feet[0].heightMm):
        'Præcise automatiske valg · '+automatic+' af '+frames.length+' · Manuelle valg · '+manualRows.size;
      const terrain=flat&&flatGround.trim()?'Jord '+flatGround+' cm'+(flatOverrides.size?' med undtagelser':''):'Jord pr. række';
      $('qAutoStart').textContent=summary+' · '+terrain+' · Trykudligner '+(pad.trim()?pad+' cm':'mangler')+
        '. Skitseforslag · ingen montagegodkendelse.';
    }
  }
  function assignStart(row,{start,feet,manual}){
    row.start=start;
    if(feet)row.feet=feet;
    else delete row.feet;
    if(manual)manualRows.add(row.id);
    else manualRows.delete(row.id);
  }
  function commitStarts(updates,restoreMeasures){
    if(!updates.length)return;
    const before=updates.map(({row})=>({row,start:row.start,feet:row.feet,manual:manualRows.has(row.id)}));
    const hadFrames=!!side.frames;
    side.frames=frames;
    for(const choice of updates)assignStart(choice.row,choice);
    history.push({bi,li,undo(){
      for(const choice of before)assignStart(choice.row,choice);
      if(!hadFrames)delete side.frames;
      restoreMeasures?.();
    }});
    draw();
  }
  function manualStart(row,key){
    if(!creating)return row.start===key?null:{row,start:key};
    const result=fits.rows.find(r=>r.id===row.id);
    const choice=exactStart(result.candidates.find(c=>c.variantKey===key));
    if(row.start===key&&(!choice||sameStart(row,choice)))return null;
    return {row,start:key,feet:choice?.feet,manual:true};
  }
  function changeStart(key,targets,restoreMeasures){
    if(key!==''&&!starts.has(key))return;
    commitStarts(targets.map(row=>manualStart(row,key)).filter(Boolean),restoreMeasures);
  }
  function suggestStarts(){
    // New drafts use the same undo step for the measurements and their choices.
    const previous={ground,flatOverrides,pad,flat,flatGround,lockedVariant,fits};
    if(creating){
      ground=new Map(ground);
      flatOverrides=new Map(flatOverrides);
    }
    const restoreMeasures=creating?()=>{
      ({ground,flatOverrides,pad,flat,flatGround,lockedVariant,fits}=previous);
    }:null;
    const prompt=document.createElement('dialog');
    prompt.id='qFoundationDialog';
    prompt.className='q-confirm';
    prompt.setAttribute('aria-labelledby','qFoundationTitle');
    const measureInput=(label,kind,value,sign=false)=>`<div class="q-measure"><label>${label} (cm)
        <input type="text" inputmode="decimal" autocomplete="off" data-measure="${kind}" value="${esc(value||'')}"></label>
        ${sign?`<button data-sign aria-label="Skift fortegn for ${label.toLowerCase()}">+/−</button>`:''}</div>`;
    prompt.innerHTML=`
      <div class="q-help-line"><h3 id="qFoundationTitle">Foreslå bundrammer</h3>${quickHelpButton('foundation')}</div>
      <p>Bundramme og fødder skal få første dæk til at ramme den valgte højde. Dækkene ovenover fortsætter med 2 m mellemrum.</p>
      <p>Første dæks overside · ${quickCm(levels[0].height)}. Jordniveau 0 cm er skitsens højdenul, som dækhøjderne måles fra.</p>
      <button id="qFlatGround" aria-pressed="${flat}">Fladt underlag</button>
      <div id="qFlatMeasure" ${flat?'':'hidden'}>
        ${measureInput('Fælles jordniveau','flat',flatGround,true)}
      </div>
      ${measureInput('Trykudligner','pad',pad)}
      <small>Brug 0 ved ingen tykkelse. Målene bruges i denne redigering.</small>
      <label>Varianter<select id="qFoundationVariant"><option value="">Alle 15 varianter</option>
        ${startOptions(lockedVariant)}</select></label>
      <p>Afvigelser er reference. Kun præcise forslag kan anvendes. Skitseforslag · ingen montagegodkendelse.</p>
      ${frames.map(({id},i)=>`<fieldset data-foundation-row="${esc(id)}"><legend>Rammerække ${i+1}</legend>
        <p data-row-fit></p>
        <details ${flat?'':'open'}>
          <summary>Ret denne række</summary>
          ${measureInput('Jord ved inderfod','inner',rowGround(id).inner,true)}
          ${measureInput('Jord ved yderfod','outer',rowGround(id).outer,true)}
          <button data-ground-reset ${flat&&flatOverrides.has(id)?'':'hidden'}>Brug fælles jordniveau</button>
          <label>Bundrammevariant<select data-row-start><option value="">Ikke valgt</option>${startOptions(frames[i].start)}</select></label>
          <button data-row-start-use disabled>Brug variant på denne række</button>
        </details>
      </fieldset>`).join('')}
      <div class="q-foundation-actions">
        <p id="qFoundationSummary" role="status"></p>
        <button id="qFoundationUse" class="primary">Brug præcise forslag</button>
        <button id="qFoundationCancel">Annullér</button>
      </div>`;
    dialog.append(prompt);
    let updates=[],apply=false;
    const fields=[...prompt.querySelectorAll('[data-foundation-row]')];
    function refresh(){
      fits=measureStarts();
      const {issues,rows}=lockedVariant?measureStarts(lockedVariant):fits;
      updates=[];
      const skipped=new Map();
      for(const [index,result] of rows.entries()){
        const row=frames[index],manual=manualRows.has(row.id);
        const fit=manual?currentFit(row,fits.rows[index]):result.recommended;
        const field=fields[index];
        let status=quickStartFitLabel(fit??result);
        if(result.status==='input-error'){
          const invalid=[...issues,...result.issues].some(issue=>issue.reason!=='missing');
          status=invalid?'Ugyldigt mål':'Mangler mål';
        }
        let text=status;
        if(fit?.inner){
          const feet=[fit.inner,fit.outer],start=fit.variantKey;
          text+=` · ${starts.get(start).label} · Inderfod ${quickFootLabel(feet[0])} · Yderfod ${quickFootLabel(feet[1])}`;
        }
        if(manual){
          const issue=startIssue(row,fits.rows[index]);
          status='Manuelt valg';
          text='Manuelt valg bevares · '+(issue||text);
        }else if(fit?.status==='exact'){
          const choice=exactStart(fit);
          if(!sameStart(row,choice))updates.push({row,...choice});
          else status='Allerede valgt';
        }
        if(status!=='Præcist'){
          const reason=!manual&&fit?.status==='deviation'?'Afvigelse':status;
          skipped.set(reason,(skipped.get(reason)||0)+1);
        }
        field.querySelector('[data-row-fit]').textContent=text;
        field.querySelector('[data-ground-reset]').hidden=!flat||!flatOverrides.has(row.id);
        const picker=field.querySelector('[data-row-start]');
        const value=picker.value;
        picker.innerHTML='<option value="">Ikke valgt</option>'+startOptions(value,fits.rows[index]);
        field.querySelector('[data-row-start-use]').disabled=!manualStart(row,value);
      }
      prompt.querySelector('#qFoundationUse').disabled=!updates.length;
      const reasons=[...skipped].map(([reason,n])=>n+' · '+reason.toLowerCase());
      prompt.querySelector('#qFoundationSummary').textContent=
        updates.length+(updates.length===1?' række ændres.':' rækker ændres.')+
        (reasons.length?' Uændret: '+reasons.join(' · ')+'.':'');
    }
    function refreshGround(){
      for(const field of fields){
        const values=rowGround(field.dataset.foundationRow);
        for(const input of field.querySelectorAll('[data-measure]'))input.value=values[input.dataset.measure]??'';
      }
      refresh();
    }
    prompt.oninput=e=>{
      e.stopPropagation();
      const {measure}=e.target.dataset;
      if(measure==='flat'){
        flatGround=e.target.value;
        refreshGround();
        return;
      }
      if(measure==='pad')pad=e.target.value;
      else if(measure){
        const id=e.target.closest('[data-foundation-row]').dataset.foundationRow;
        const inputs=flat?flatOverrides:ground;
        inputs.set(id,{...inputs.get(id),[measure]:e.target.value});
      }else if(e.target.id==='qFoundationVariant')lockedVariant=e.target.value;
      else if(e.target.hasAttribute('data-row-start')){
        const field=e.target.closest('[data-foundation-row]');
        const row=frames.find(r=>r.id===field.dataset.foundationRow);
        field.querySelector('[data-row-start-use]').disabled=!manualStart(row,e.target.value);
        return;
      }
      refresh();
    };
    prompt.onchange=e=>e.stopPropagation();
    prompt.onclick=e=>{
      e.stopPropagation();
      const btn=e.target.closest('button');
      if(!btn)return;
      if(btn.id==='qFlatGround'){
        flat=!flat;
        btn.setAttribute('aria-pressed',String(flat));
        prompt.querySelector('#qFlatMeasure').hidden=!flat;
        for(const field of fields)field.querySelector('details').open=!flat;
        refreshGround();
      }
      if(btn.hasAttribute('data-ground-reset')){
        flatOverrides.delete(btn.closest('[data-foundation-row]').dataset.foundationRow);
        refreshGround();
      }
      if(btn.hasAttribute('data-row-start-use')){
        const field=btn.closest('[data-foundation-row]');
        const row=frames.find(r=>r.id===field.dataset.foundationRow);
        apply=true;
        prompt.close();
        changeStart(field.querySelector('[data-row-start]').value,[row],restoreMeasures);
      }
      if(btn.hasAttribute('data-sign')){
        const input=btn.previousElementSibling.querySelector('input');
        input.value=input.value.startsWith('-')?input.value.slice(1):'-'+input.value;
        input.dispatchEvent(new Event('input',{bubbles:true}));
        input.focus();
        input.setSelectionRange(input.value.length,input.value.length);
      }
      if(btn.id==='qFoundationUse'&&updates.length){
        apply=true;
        prompt.close();
        commitStarts(updates,restoreMeasures);
      }
      if(btn.id==='qFoundationCancel')prompt.close();
    };
    prompt.onclose=()=>{
      prompt.remove();
      if(!dialog.isConnected||!dialog.open)return;
      if(!apply){
        restoreMeasures?.();
        draw();
      }
      $('qSuggestStarts')?.focus({preventScroll:true});
    };
    refresh();
    prompt.showModal();
  }
  function previewStarts(){
    const key=$('qStartAll').value;
    if(!starts.has(key))return;
    const count=frames.filter(row=>row.start!==key).length;
    if(!count)return;
    const prompt=document.createElement('dialog');
    prompt.id='qStartDialog';
    prompt.className='q-confirm';
    prompt.innerHTML=`<h3>Brug på alle ${frames.length} rammerækker?</h3>
      <strong>${esc(starts.get(key).label)}</strong>
      ${!creating&&frames.some(row=>row.start!==key&&row.feet)?'<small>Et ændret rammevalg fjerner beregnede fodindstillinger for rækken.</small>':''}
      <p>${count} ${count===1?'række ændres':'rækker ændres'} på ${esc($('qName').value.trim()||quickName(side))}.</p>
      <button id="qStartApply" class="primary">Anvend ændring</button>
      <button id="qStartCancel">Annullér</button>`;
    dialog.append(prompt);
    prompt.onclose=()=>prompt.remove();
    prompt.onclick=e=>{
      e.stopPropagation();
      if(e.target.id==='qStartCancel')prompt.close();
      if(e.target.id==='qStartApply'){
        prompt.close();
        changeStart(key,frames);
      }
    };
    prompt.showModal();
  }
  function affected(source=levels){
    return (scope==='cell'?[source[li]]:source).filter(l=>!l.omitted?.includes(current().id));
  }
  function toggle(kind){
    const bay=current().id,draft=structuredClone(levels);
    const remove=affected().every(l=>l.parts.some(p=>p.kind===kind&&p.bay===bay));
    for(const l of affected(draft)){
      const old=l.parts.find(p=>p.kind===kind&&p.bay===bay);
      if(remove)l.parts.splice(l.parts.indexOf(old),1);
      else if(!old)l.parts.push({id:quickId(),bay,kind});
    }
    commitFields(draft);
  }
  function setConsole(l,bay,catalogId){
    const old=l.parts.find(p=>p.bay===bay&&p.kind==='console');
    if(l.omitted?.includes(bay)||(old?.catalogId||'')===catalogId)return false;
    if(!catalogId)l.parts.splice(l.parts.indexOf(old),1);
    else if(old)old.catalogId=catalogId;
    else l.parts.push({id:quickId(),kind:'console',bay,catalogId});
    return true;
  }
  function applyConsole(){
    const catalogId=$('qConsole').value,draft=structuredClone(levels);
    const bays=['side','level'].includes(scope)?side.bays:[current()];
    for(const l of ['side','bay'].includes(scope)?draft:[draft[li]]){
      for(const b of bays)setConsole(l,b.id,catalogId);
    }
    commitFields(draft);
  }
  function moveTo(dest){
    frame=null;
    levelFocus=false;
    proposed=side.bays.slice();
    proposed.splice(bi,1);
    proposed.splice(dest,0,current());
    draw();
    panel.scrollIntoView({block:'nearest'});
  }
  function splitGate(){
    return side.gates?.find(g=>{
      const positions=quickGatePositions(proposed,g);
      return positions.at(-1)-positions[0]+1!==positions.length;
    });
  }
  function showOrder(){
    const split=splitGate();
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
      ${split?'<div class="q-warning">Flytningen vil splitte '+quickGateLabel(side,split)+'. Vælg en anden plads.</div>':''}
      <div class="q-pair"><button id="qBack">Annullér flyt</button><button class="primary" id="qAccept" ${split||dest===bi?'disabled':''}>Acceptér</button></div>`;
  }
  dialog.onchange=e=>{
    const el=e.target,l=levels[li];
    if(el.dataset.start!=null)return changeStart(el.value,frames.filter(row=>row.id===el.dataset.start));
    if(el.id==='qStartAll'){
      const same=starts.has(el.value)&&frames.every(row=>row.start===el.value);
      $('qStartUse').disabled=!starts.has(el.value)||same;
      $('qStartStatus').textContent=same?'Alle rækker har allerede denne variant.':'';
      return;
    }
    if(el.id==='qAnchors'&&el.validity.valid){
      const qty=Number(el.value),before=l.anchors;
      if(qty===(before?.qty||0))return;
      history.push({bi,li,undo(){
        if(before)l.anchors=before;
        else delete l.anchors;
      }});
      $('qUndo').disabled=false;
      if(qty)l.anchors={id:l.anchors?.id||quickId(),catalogId:l.anchors?.catalogId||null,qty};
      else delete l.anchors;
    }
    if(e.target.id==='qDest')moveTo(+e.target.value);
    if(el.id==='qScope'){
      const value=$('qConsole').value;
      scope=el.value;
      draw();
      $('qConsole').value=value;
      $('qScope').focus({preventScroll:true});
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
    const before=side.door,next=s?mm:null;
    if(next!==(before??null)){
      history.push({bi,li,undo(){
        if(before===undefined)delete side.door;
        else side.door=before;
        input.value=before==null?'':String(before/1000).replace('.',',');
      }});
      side.door=next;
    }
    $('qPoint').open=false;
    draw();
  };
  $('qDoor').oninput=e=>e.target.setCustomValidity('');
  dialog.onclick=async e=>{
    e.stopPropagation();
    const btn=e.target.closest('button');
    if(!btn||btn.type==='submit'&&btn.form)return;
    if(board.contains(btn)&&ignoreClick&&e.detail)return;
    const {col,row,role,part,hoist}=btn.dataset;
    if(btn.id==='qFull')return quickOverview(dialog,[side],false,$('qName').value.trim(),multi?selected:null);
    if(btn.dataset.batch)return batch(btn.dataset.batch);
    report([]);
    if(btn.dataset.autoStart){
      const row=frames.find(r=>r.id===btn.dataset.autoStart);
      const choice=exactStart(fits.rows.find(r=>r.id===row.id).recommended);
      if(choice)commitStarts([{row,...choice}]);
      return;
    }
    if(btn.dataset.editGate)return chooseGate(side.gates.find(g=>g.id===btn.dataset.editGate));
    if(btn.dataset.removeGate)return removeGate(side.gates.find(g=>g.id===btn.dataset.removeGate));
    if(pickingStep&&board.contains(btn)){
      if(row==null||+row!==li)return showReason('Vælg et felt på etage '+(li+1)+'.');
      return editAccess(false,+col);
    }
    if(hoist!=null){
      frame=+hoist;
      levelFocus=false;
      toggleHoist(+hoist);
      draw();
      return;
    }
    if(multi&&(col!=null||role!=null)){
      // Pointer taps finish on pointerup. Keep keyboard activation via click.
      if(row!=null&&!e.detail)mark(btn,false);
      return;
    }
    if(col!=null){
      frame=null;levelFocus=false;
      if(scope==='side'||scope==='level')scope='bay';
      bi=+col;
      if(row!=null)li=+row;
    }else if(role!=null){
      frame=null;levelFocus=true;
      li=+role;
    }else if(part==='ladder')return addAccess(scope==='cell'?[cell(bi,li)]:levels.map((_,j)=>cell(bi,j)));
    else if(part)return toggle(part);
    else switch(btn.id){
      case 'quickCancel':dialog.close();return;
      case 'qDoorStart':chooseDoor(false,btn.dataset.doorId?[doorCell(btn.dataset.doorId)]:undefined);return;
      case 'qSwapRemove':chooseDoor(true,[doorCell(btn.dataset.doorId)]);return;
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
      case 'qMulti':frame=null;levelFocus=false;multi=!multi;selected.clear();break;
      case 'qClear':selected.clear();break;
      case 'qReinstate':return batch('restore',[cell(bi,li)]);
      case 'qAccessMove':
        pickingStep=true;
        draw();
        board.querySelector('[data-source="true"]').scrollIntoView({block:'nearest',inline:'nearest'});
        return;
      case 'qStopStep':pickingStep=false;break;
      case 'qAccessDelete':return editAccess(true);
      case 'qEditLevels':
        $('qPoint').open=false;
        return quickLevelChoices(dialog,side,false,undo=>{
          history.push({bi,li,undo});
          draw();
        });
      case 'qGoStart':{
        $('qExtras').open=true;
        const field=$('qManual').querySelectorAll('[data-start]')[frame];
        field.focus();
        field.scrollIntoView({block:'nearest'});
        return;
      }
      case 'qApply':return applyConsole();
      case 'qPlus':zoom++;break;
      case 'qMinus':zoom--;break;
      case 'qMove':moveTo(bi);return;
      case 'qBack':proposed=null;break;
      case 'qAccept':
        if(splitGate())return;
        history.push({bays:side.bays,bi});
        bi=proposed.indexOf(current());
        side.bays=proposed;
        proposed=null;
        break;
      case 'qSuggestStarts':return suggestStarts();
      case 'qStartUse':return previewStarts();
      case 'qUndo':{
        const prev=history.pop();
        selected.clear();
        if(prev.bays)side.bays=prev.bays;
        else{
          prev.undo();
          li=prev.li;
        }
        bi=prev.bi;
        break;
      }
      default:return;
    }
    draw();
    if(row!=null||role!=null||hoist!=null)dock.scrollTop=0;
  };
  // Paint only in explicit selection mode. Sample between touch events so
  // a fast stroke includes narrow bays. A second pointer cancels the stroke.
  let stroke=null;
  function paint(e){
    if(!stroke||stroke.id!==e.pointerId)return;
    const dx=e.clientX-stroke.x,dy=e.clientY-stroke.y,dist=Math.hypot(dx,dy);
    if(!stroke.moved&&dist<8)return;
    stroke.moved=true;
    ignoreClick=true;
    const steps=Math.max(1,Math.ceil(dist/4));
    for(let n=0;n<=steps;n++){
      const target=document.elementFromPoint(stroke.x+dx*n/steps,stroke.y+dy*n/steps)?.closest('[data-row]');
      if(target&&board.contains(target))mark(target,true);
    }
    stroke.x=e.clientX;
    stroke.y=e.clientY;
  }
  function cancelStroke(){
    if(!stroke)return;
    selected=stroke.before;
    stroke=null;
    ignoreClick=true;
    for(const btn of board.querySelectorAll('[data-row]')){
      const key=Number(btn.dataset.row)*side.bays.length+Number(btn.dataset.col);
      btn.setAttribute('aria-pressed',selected.has(key));
    }
    updateSelection();
  }
  // Outside selection mode only a stationary long press starts a reorder.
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
    if(multi){
      if(!e.isPrimary)return cancelStroke();
      if(cell?.dataset.row!=null&&e.button===0){
        report([]);
        stroke={start:cell,id:e.pointerId,x:e.clientX,y:e.clientY,before:new Map(selected)};
        cell.setPointerCapture(e.pointerId);
      }
      return;
    }
    if(!e.isPrimary||e.button!==0)return;
    press={x:e.clientX,y:e.clientY,id:e.pointerId};
    if(!cell||pickingStep||side.bays.length===1)return;
    const col=+cell.dataset.col;
    press.col=col;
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
    if(multi)return paint(e);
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
  function interrupt(){
    ignoreClick=true;
    cancelStroke();
    reset();
  }
  // The second finger can land outside the grid, before native pinch takes over.
  dialog.addEventListener('pointerdown',e=>{
    if(!e.isPrimary&&(stroke||press))interrupt();
  },true);
  board.onpointercancel=interrupt;
  board.onlostpointercapture=e=>{
    // A held cell transfers capture to the board when the drag starts.
    if(board.hasPointerCapture(e.pointerId))return;
    if(e.pointerId===stroke?.id||e.pointerId===press?.id)interrupt();
  };
  board.onpointerup=e=>{
    if(multi){
      if(stroke?.id===e.pointerId){
        paint(e);
        // Chromium can suppress the click immediately after a long touch stroke.
        if(!stroke.moved)mark(stroke.start,false);
        stroke=null;
      }
      return;
    }
    if(!press||press.id!==e.pointerId)return;
    const {col,dest,drag}=press;
    reset();
    if(drag&&dest!=null&&dest!==col){bi=col;moveTo(dest);}
  };
  dialog.addEventListener('cancel',e=>{
    if(e.target!==dialog)return;
    if($('qPoint').open){e.preventDefault();$('qPoint').open=false;return;}
    if(pickingStep||proposed||multi){
      e.preventDefault();
      if(pickingStep)pickingStep=false;
      else if(proposed)proposed=null;
      else{multi=false;selected.clear();}
      draw();
      board.focus({preventScroll:true});
      return;
    }
    // Back/Escape must not silently discard a draft. Annullér is explicit.
    const original=readQuickSides().find(saved=>saved.id===side.id);
    if((!original||$('qName').value!==quickName(side)||JSON.stringify(original)!==JSON.stringify(side))&&
        !confirm('Kassér ugemte ændringer på siden?'))e.preventDefault();
  });
  const resize=new ResizeObserver(()=>{if(stroke||press)interrupt();});
  resize.observe(board);
  dialog.addEventListener('close',()=>{reset();resize.disconnect();});
  draw();
  dialog.scrollTop=0;
  board.focus({preventScroll:true});
}
