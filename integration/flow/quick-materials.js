// Quantities per work cell, not a match to a product or a mounting dimension.
const quickConsoleDecks={
  'Konsol 35':{halvdæk:1},
  'Konsol 70':{heldæk:1},
  'Konsol 100':{heldæk:1,halvdæk:1},
  'Konsol 140':{heldæk:2}
};

// Reuse the material-neutral key that older cases used for unspecified anchors.
const quickAnchorKey='anchor:unknown';

const quickGateReminder='Skitseåbning · ingen montagegodkendelse';
const quickGateTop=(side,gate)=>gate.above===undefined?1:side.levels.findIndex(l=>l.id===gate.above);
const quickGateHeight=(side,gate)=>'Højde til dækket over porten · '+quickMetres(side.levels[quickGateTop(side,gate)].height);
const quickBeamLabel=mm=>mm/1000+' m aludrager · 45 cm høj';
function quickGatePositions(bays,gate){
  const ids=new Set(gate.bays);
  return bays.map((b,i)=>ids.has(b.id)?i+1:0).filter(Boolean);
}
function quickGateLabel(side,gate){
  const positions=quickGatePositions(side.bays,gate);
  const range=positions.length===1?positions[0]:positions[0]+'–'+positions.at(-1);
  return 'Port '+(side.gates.indexOf(gate)+1)+' · fag '+range;
}

// One saved side. Frame rows are positions, while cell choices travel with bay IDs.
function quickMaterials(side){
  const starts=engine().quickStartChoices();
  const {bays,levels}=side,lines=new Map(),notes=new Set();
  const top=levels.at(-1),rows=side.frames||bays.concat(null).map((_,i)=>({id:side.id+'-'+i}));
  function add(key,label,source,qty=1){
    if(!lines.has(key))lines.set(key,{key,label,qty:0,sources:[]});
    const line=lines.get(key);
    line.qty+=qty;
    line.sources.push({side:side.id,...source,qty});
  }
  for(const gate of side.gates||[]){
    add('beam:'+gate.length,quickBeamLabel(gate.length),{level:gate.level,gate:gate.id},2);
  }
  if(side.job==='roof')notes.add('Tagets afslutning er uafklaret og ikke medregnet.');
  for(const [i,row] of rows.entries()){
    const at={row:row.id,position:i+1};
    if(row.start)add('start:'+row.start,'Startramme '+starts.get(row.start),at);
    else notes.add('Der mangler valg af startrammer.');
    if(row.feet){
      for(const [leg,foot] of row.feet.entries()){
        const long=foot.type==='long';
        add(long?'foot:long':'foot',long?'Lang spindelfod':'Spindelfod',
          {...at,use:(leg?'Yderfod':'Inderfod')+' · '+quickCm(foot.heightMm)});
      }
    }else add('foot','Spindelfod',at,2);
    add('pad','Trykudligner',at,2);
    for(const level of levels.slice(1))add('frame:2000','Ramme 2 m',{...at,level:level.id});
    if(top.role==='work'&&side.job==='facade'){
      const end=i===0||i===bays.length;
      const label=end?'Ende-G':row.hoist?'Hejseramme-top 2 m':'L-rør';
      add(end?'end-g':row.hoist?'hoist:2000':'l-tube',label,{...at,level:top.id});
    }else if(row.hoist)add('hoist:2000','Hejseramme-top 2 m',{...at,level:top.id});
  }
  for(const [j,l] of levels.entries()){
    const work=l.role==='work',supports=new Map();
    // Deck placement by bay, independent of shared supports and stock matches.
    // Missing means no deck, null means the placement could not be resolved.
    const consoleDecks=new Map();
    const height='dæk '+(l.height/1000).toLocaleString('da-DK')+' m over jord';
    if(work&&side.job==='roof')notes.add(height+' · Gelændere og fodspark er uafklarede og ikke medregnet på denne etage.');
    if(!work)notes.add('Montagelag og opgang på montagelag er ikke fuldt afklaret.');
    if(l.anchors){
      const a=l.anchors,at={level:l.id,choices:[a.id]};
      add(quickAnchorKey,'Røranker',at,a.qty);
      add('coupler:right','Retvinklet kobling',at,a.qty);
      add('plug','Rawlplug',at,a.qty);
      add('eye-screw','Øjeskrue',at,a.qty);
    }
    for(const [i,b] of bays.entries()){
      if(l.omitted?.includes(b.id))continue;
      const at={bay:b.id,level:l.id};
      const parts=l.parts.filter(p=>p.bay===b.id);
      const get=kind=>parts.find(p=>p.kind===kind);
      const brace=get('brace'),ladder=get('ladder'),bracket=get('console'),swap=get('swap');
      const length=fmt(b.length/1000)+' m';
      if(brace){
        const variant=j&&profile.bracing?.[b.length]?.find(name=>name.startsWith('Diagonaler '));
        const item=variant&&profile.items.find(p=>p.label===variant);
        const key=item?'brace:'+item.id:(j?'brace:unknown:':'base-brace:unknown:')+b.length;
        add(key,!j?'Bunddiagonal · variant uafklaret':variant||'Diagonal · variant uafklaret',{...at,choices:[brace.id]});
      }
      const consoleName=bracket&&catalogPart(bracket.catalogId).label;
      const field='Fag '+(i+1)+' · '+height;
      const allowance=quickConsoleDecks[consoleName];
      if(bracket){
        // Count a support only once even if two neighbouring decks use it.
        for(const pos of [i,i+1]){
          if(!supports.has(pos))supports.set(pos,[]);
          supports.get(pos).push(bracket);
        }
      }
      // Preserve explicit pre-change swaps until the user replaces them.
      const legacy=swap&&swap.replacement===undefined;
      if(swap&&(!work||legacy&&(consoleName!=='Konsol 70'||ladder))){
        consoleDecks.set(b.id,null);
        const reasons=[];
        if(ladder)reasons.push('konflikt med opgang');
        if(legacy&&consoleName!=='Konsol 70')reasons.push('mangler kompatibelt dækvalg');
        if(!work)reasons.push('montagelag');
        const omitted=ladder?'Dæk i ramme og på konsol, klo-dæk, lemdæk og løs stige':'Dæk i ramme og på konsol samt klo-dæk';
        notes.add(field+' · Dørudskiftning · '+reasons.join(' og ')+'. '+omitted+' er ikke medregnet.');
        if(work&&side.job==='facade')notes.add(field+' · Gelænder og fodspark er uafklarede og ikke medregnet.');
        continue;
      }
      if(!work)continue;
      if(legacy){
        const replacement={...at,choices:[swap.id,bracket.id]};
        add('claw:'+b.length,'Klo-dæk '+length,replacement,2);
        consoleDecks.set(b.id,replacement);
      }else{
        if(swap){
          if(!ladder&&swap.replacement==='claw')add('claw:'+b.length,'Klo-dæk '+length,{...at,use:'ramme',choices:[swap.id]});
        }else if(ladder){
          const from={...at,choices:[ladder.id]};
          add('hatch:'+b.length,'Lemdæk '+length,from);
          add('ladder','Løs stige',from);
        }else add('deck:'+b.length,'Heldæk '+length,{...at,use:'ramme'});
        if(bracket){
          const from={...at,use:'konsol',choices:[bracket.id]};
          consoleDecks.set(b.id,allowance?from:null);
          if(!allowance)notes.add(field+' · Ukendt konsoltype. Konsoldæk er ikke medregnet.');
          for(const [type,qty] of Object.entries(allowance||{})){
            const full=type==='heldæk';
            add((full?'deck:':'half-deck:')+b.length,(full?'Heldæk ':'Halvdæk ')+length,
              {...from,type,length:b.length,consoleName},qty);
          }
        }
        if(swap&&ladder){
          notes.add(field+' · Dørudskiftning · konflikt med opgang. Hoveddæk, klo-dæk, lemdæk og løs stige er ikke medregnet.');
          if(side.job==='facade')notes.add(field+' · Gelænder og fodspark er uafklarede og ikke medregnet.');
          continue;
        }
      }
      if(side.job==='roof')continue;
      add('guard:'+b.length,'Udvendigt gelænder '+length,swap?{...at,choices:[swap.id]}:at,swap?1:2);
      if(!swap)add('toe:'+b.length,'Fodspark '+length,at);
    }
    for(const [i,parts] of supports){
      const at={row:rows[i].id,position:i+1,level:l.id,choices:parts.map(p=>p.id)};
      if(parts.some(p=>p.catalogId!==parts[0].catalogId)){
        notes.add('Rammerække '+(i+1)+' · '+height+' · Forskellige konsoltyper deler én støtte. Varianten er uafklaret.');
        const ids=parts.map(p=>p.catalogId).sort();
        add('console:unknown:'+ids.join(':'),ids.map(id=>quickConsoleLabel(catalogPart(id))).join(' / ')+' · variant uafklaret',at);
      }else add('console:'+parts[0].catalogId,quickConsoleLabel(catalogPart(parts[0].catalogId)),at);
    }
    // Two free ends on a single facade. The top has Ende-G in place of singles.
    if(work&&side.job==='facade'){
      for(const i of [0,bays.length]){
        const end={row:rows[i].id,position:i+1,level:l.id};
        const bay=bays[i===0?0:i-1].id;
        if(l.omitted?.includes(bay))continue;
        if(l!==top)add('cross:single','Enkelt tværgelænder',end,2);
        const deck=consoleDecks.get(bay);
        if(deck===null){
          const field=i===0?'Fag 1':'Fag '+i;
          const name=i===0?'Venstre ende':'Højre ende';
          notes.add(field+' · '+height+' · '+name+' · Dobbelt tværgelænder uafklaret og ikke medregnet. Dækplaceringen er ukendt.');
        }else if(deck)add('cross:double','Dobbelt tværgelænder',{...end,bay,choices:deck.choices});
      }
    }
  }
  const ordered=[...lines.values()].sort((a,b)=>a.label.localeCompare(b.label,'da',{numeric:true}));
  return {lines:ordered,notes:[...notes]};
}

// Finish each side first, including its shared supports. Only variant totals cross sides.
function combinedQuickMaterials(sides){
  const totals=new Map(),notes=[];
  for(const [index,side] of sides.entries()){
    const name=(index+1)+' · '+quickName(side);
    const result=quickMaterials(side);
    for(const note of result.notes)notes.push(name+' · '+note);
    for(const {key,label,qty,sources} of result.lines){
      if(!totals.has(key))totals.set(key,{key,label,qty:0,contributions:[]});
      const line=totals.get(key);
      line.qty+=qty;
      line.contributions.push({side,name,qty,sources});
    }
  }
  const lines=[...totals.values()].sort((a,b)=>a.label.localeCompare(b.label,'da',{numeric:true}));
  return {lines,notes};
}

function quickDeckReason(type,length){
  const width=type==='heldæk'?'70':'35';
  const found=profile.items.some(item=>!item.discontinued&&
    /^(Gulvplade|Ståldæk) /.test(item.label)&&item.designationCodes?.width===width&&
    item.dimensions.designation.length.valueMm===length);
  return found?'Dæktypen findes i denne længde. Kombinationen med konsollen er ikke dokumenteret.'
    :'Der mangler en katalogvariant i denne længde.';
}

async function copyQuickList(lines,notes,warning){
  const title=packClean(engine().flowRead()?.input.name)||packClean(engine().active()?.title)||'Lokal kladde';
  const text=[title,'Samlet materialeliste'];
  if(warning)text.push(warning);
  text.push('Ingen montagegodkendelse.',...notes.map(packClean),'');
  for(const {key,label,qty} of lines){
    const bay=key.match(/^(?:base-)?brace:unknown:(\d+)$/);
    text.push(qty+' × '+packClean(label)+(bay?' · fag '+fmt(Number(bay[1])/1000)+' m':''));
  }
  const message=$('qCopyStatus'),content=text.join('\n');
  try{
    await navigator.clipboard.writeText(content);
    message.textContent='Listen er kopieret.';
  }catch{
    message.innerHTML='<label>Kopiér selv den markerede tekst<textarea rows="6" readonly></textarea></label>';
    const area=message.querySelector('textarea');
    area.value=content;
    area.focus();
    area.select();
  }
}

function showQuickMaterials(dialog,sides){
  const {lines,notes}=combinedQuickMaterials(sides);
  const reminders=sides.flatMap((side,i)=>(side.gates||[]).map(gate=>
    (i+1)+' · '+quickName(side)+' · '+quickGateLabel(side,gate)+' · '+quickGateReminder));
  if(lines.some(line=>line.key.startsWith('start:')))
    reminders.push('Bundrammer er angivet med nominel højde. Kontrollér de effektive montagemål.');
  const review=notes.length||lines.some(line=>line.key.includes(':unknown:'));
  const warning=review?'Delvis liste · Kræver kontrol':'';
  function trace(side,s){
    const l=side.levels.find(l=>l.id===s.level);
    const bay=side.bays.findIndex(b=>b.id===s.bay);
    const gate=s.gate&&side.gates.find(g=>g.id===s.gate);
    const place=[gate?quickGateLabel(side,gate):'',s.position?'Række '+s.position:'',bay>=0?'Fag '+(bay+1):'',
      gate?quickGateHeight(side,gate):l?quickMetres(l.height):'',s.use||''].filter(Boolean).join(' · ');
    const choices=(s.choices||[]).map(id=>{
      if(l.anchors?.id===id)return 'Registreret røranker';
      const p=l.parts.find(p=>p.id===id);
      return quickPartName(p)+' i fag '+(side.bays.findIndex(b=>b.id===p.bay)+1);
    });
    const detail=s.use==='konsol'&&s.consoleName!=='Konsol 70'
      ?'<small>'+quickDeckReason(s.type,s.length)+'</small>':'';
    return `<li data-source="${esc(JSON.stringify(s))}">${s.qty} × ${place}${choices.length?'<small>'+esc(choices.join(' · '))+'</small>':''}${detail}</li>`;
  }
  function contribution({side,name,qty,sources}){
    const summary=`<strong>${esc(name)}</strong><b>${qty} stk.</b>`;
    // Keep the full traces out of the DOM until requested on larger cases.
    if(sides.length>1)return `<details class="q-from" data-id="${esc(side.id)}">
      <summary>${summary}</summary></details>`;
    return `<div class="q-from" data-id="${esc(side.id)}">${summary}</div>
      <ul>${sources.map(s=>trace(side,s)).join('')}</ul>`;
  }
  dialog.innerHTML=`<div class="quick-head"><h2 id="quickTitle">Materialeliste</h2><button id="qCloseList">${window.flowHost.screen==='quick'?'‹ Sider':'Luk'}</button></div>
    <strong id="qListContext">${sides.length===1?'Gemt side · '+quickMetres(quickTotal(sides[0])):'Samlet liste · '+sides.length+' sider'}</strong>
    <small>To frie ender pr. side · Ingen hjørnesamlinger</small>
    <button id="qCopyList" class="primary">Kopiér som tekst</button><div id="qCopyStatus" role="status"></div>
    <div id="qListNotice" class="${warning?'notice':''}"><strong>${warning}</strong><small>Ingen montagegodkendelse.</small>
      ${[...notes,...reminders].map(n=>'<small>'+esc(n)+'</small>').join('')}
    </div>
    <p id="qHint">Tryk på en linje for at se, hvor delene er talt.</p>
    <section id="qLines">${lines.map(line=>`<details>
      <summary><span>${esc(line.label)}</span><b>${line.qty}</b></summary>
      ${line.key.includes(':unknown:')?'<small>Variant uafklaret · Kræver kontrol</small>':''}
      ${line.contributions.map(contribution).join('')}
    </details>`).join('')}</section>`;
  const details=$('qLines').children;
  lines.forEach((line,i)=>{
    details[i].querySelectorAll('details.q-from').forEach((el,j)=>{
      el.addEventListener('toggle',()=>{
        if(!el.open||el.querySelector('ul'))return;
        const {side,sources}=line.contributions[j];
        el.insertAdjacentHTML('beforeend',`<ul>${sources.map(s=>trace(side,s)).join('')}</ul>`);
      });
    });
  });
  dialog.scrollTop=0;
  dialog.onclick=e=>{
    e.stopPropagation();
    if(e.target.id==='qCloseList')dialog.close();
  };
  $('qCopyList').onclick=()=>copyQuickList(lines,[...notes,...reminders],warning);
  $('qCloseList').focus({preventScroll:true});
}
