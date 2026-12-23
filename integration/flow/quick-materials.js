// Quantities per work cell, not a match to a product or a mounting dimension.
// All known decks belong in materials. Only the 70 cm allowance is already
// part of the packing balance shared with frame decks.
const quickConsoleDecks={
  'Konsol 35':{halvdæk:1},
  'Konsol 70':{heldæk:1},
  'Konsol 100':{heldæk:1,halvdæk:1},
  'Konsol 140':{heldæk:2}
};

// Reuse the material-neutral key that older cases used for unspecified anchors.
const quickAnchorKey='anchor:unknown';
const quickAnchorKeys=new Set([quickAnchorKey,...profile.anchors.map(id=>'anchor:'+id)]);

// One saved side. Frame rows are positions, while cell choices travel with bay IDs.
function quickMaterials(side){
  const {bays,levels}=side,lines=new Map(),notes=new Set(),decks=[];
  const top=levels.at(-1),rows=side.frames||bays.concat(null).map((_,i)=>({id:side.id+'-'+i}));
  function add(key,label,source,qty=1,packingNeed=qty){
    if(!lines.has(key))lines.set(key,{key,label,qty:0,packingNeed:0,sources:[]});
    const line=lines.get(key);
    line.qty+=qty;
    line.packingNeed+=packingNeed;
    line.sources.push({side:side.id,...source,qty});
  }
  if(side.job==='roof')notes.add('Tagets afslutning er uafklaret og ikke medregnet.');
  for(const [i,row] of rows.entries()){
    const at={row:row.id,position:i+1};
    if(row.start)add('start:'+row.start,row.start==='66'?'Startramme 66 cm med 25 cm indstik':'Startramme 80 cm uden indstik',at);
    else notes.add('Der mangler valg af startrammer.');
    add('foot','Spindelfod',at,2);
    add('pad','Trykudligner',at,2);
    for(const level of levels.slice(1))add('frame:2000','Ramme 2 m',{...at,level:level.id});
    if(top.role==='work'&&side.job==='facade'){
      const end=i===0||i===bays.length;
      const label=end?'Ende-G':row.hoist?'Hejseramme 2 m':'L-rør';
      add(end?'end-g':row.hoist?'hoist:2000':'l-tube',label,{...at,level:top.id});
    }else if(row.hoist)add('hoist:2000','Hejseramme 2 m',{...at,level:top.id});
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
            const counted=consoleName==='Konsol 70';
            const full=type==='heldæk';
            add((full?'deck:':'half-deck:')+b.length,(full?'Heldæk ':'Halvdæk ')+length,
              from,qty,counted?qty:0);
            decks.push({...from,side:side.id,type,qty,length:b.length,counted,
              field,consoleName});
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
        if(l!==top)add('cross:single','Enkelt tværgelænder',end,2);
        const bay=bays[i===0?0:i-1].id;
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
  return {lines:ordered,notes:[...notes],decks};
}

// Finish each side first, including its shared supports. Only variant totals cross sides.
function combinedQuickMaterials(sides){
  const totals=new Map(),notes=[],needs=new Map();
  for(const [index,side] of sides.entries()){
    const name=(index+1)+' · '+quickName(side);
    const result=quickMaterials(side);
    for(const note of result.notes)notes.push(name+' · '+note);
    // Group needs by bay length and deck type only for display. Unmatched
    // needs have no stock key and never enter the variant balance.
    for(const deck of result.decks){
      const {type,length,qty,counted,field,consoleName}=deck;
      const key=type+':'+length;
      if(!needs.has(key))needs.set(key,{type,length,qty:0,counted:0,sources:[]});
      const need=needs.get(key);
      need.qty+=qty;
      if(counted)need.counted+=qty;
      const width=consoleName.slice('Konsol '.length);
      const part=qty+' '+type+' til '+width+' cm-konsol, faglængde '+fmt(length/1000)+' m';
      const text=name+' · '+field+' · '+part+(counted?' · medregnet i heldæklinjen':' · uafklaret');
      need.sources.push({deck,text});
    }
    for(const {key,label,qty,packingNeed,sources} of result.lines){
      if(!totals.has(key))totals.set(key,{key,label,qty:0,packingNeed:0,contributions:[]});
      const line=totals.get(key);
      line.qty+=qty;
      line.packingNeed+=packingNeed;
      line.contributions.push({side,name,qty,sources});
    }
  }
  const lines=[...totals.values()].sort((a,b)=>a.label.localeCompare(b.label,'da',{numeric:true}));
  const decks=[...needs.values()].sort((a,b)=>b.length-a.length||a.type.localeCompare(b.type,'da'));
  return {lines,notes,decks};
}

// A matching catalogue designation explains what is missing. It does not
// authorise a stock line or change the legacy 70 cm allowance.
function quickDeckReason(type,length){
  const width=type==='heldæk'?'70':'35';
  const found=profile.items.some(item=>!item.discontinued&&
    /^(Gulvplade|Ståldæk) /.test(item.label)&&item.designationCodes?.width===width&&
    item.dimensions.designation.length.valueMm===length);
  return found?'Dæktypen findes i denne længde. Kombinationen med konsollen er ikke dokumenteret.'
    :'Der mangler en katalogvariant i denne længde.';
}

function quickDeckReport(decks,rest){
  const groups=[];
  let total=0,packable=0;
  for(const {qty,type,length,counted,sources} of decks){
    const pending=qty-counted;
    if(rest&&!pending)continue;
    total+=qty;
    packable+=counted;
    groups.push({
      title:(rest?pending:qty)+' '+type+' · fag '+fmt(length/1000)+' m',
      status:rest?'':'Pakbare '+counted+' · Uafklarede '+pending,
      reason:pending?quickDeckReason(type,length):'',
      sources:rest?sources.filter(s=>!s.deck.counted):sources
    });
  }
  if(!groups.length)return null;
  const title=rest?'Uafklarede konsoldæk · '+(total-packable):'Konsoldæk';
  const status=rest?'':'Behov '+total+' · Pakbare '+packable+' · Uafklarede '+(total-packable);
  const info=rest?'Kræver kontrol. Kan ikke markeres som pakket.':
    (packable?'70 cm-konsollens dæk indgår i heldæklinjen uden bekræftet producentmatch. ':'')+
    (total>packable?'Uafklarede dæk kan ikke pakkes.':'');
  return {title,status,info,groups};
}

function showQuickDeckReport(report,rest){
  const slot=$('qDeckInfo');
  slot.replaceChildren();
  if(!report)return;
  const {title,status,info,groups}=report;
  slot.innerHTML=`<section class="q-decks" id="${rest?'qDeckRest':'qDeckNeeds'}">
    <strong>${title}</strong>${status?`<div>${status}</div>`:''}<small>${info} Tryk for at se detaljer.</small>
    ${groups.map(g=>`<details><summary>${g.title}${g.status?`<small>${g.status}</small>`:''}</summary>
      ${g.reason?`<p>${g.reason}</p>`:''}</details>`).join('')}</section>`;
  slot.querySelectorAll('details').forEach((group,i)=>{
    group.addEventListener('toggle',()=>{
      if(!group.open||group.querySelector('ul'))return;
      group.insertAdjacentHTML('beforeend',`<ul>${groups[i].sources.map(({deck,text})=>
        `<li data-source="${esc(JSON.stringify(deck))}">${esc(text)}</li>`).join('')}</ul>`);
    });
  });
}

function showQuickMaterials(dialog,sides){
  const {lines,notes,decks}=combinedQuickMaterials(sides);
  const review=notes.length||lines.some(line=>line.key.includes(':unknown:'));
  const warning=review?'Delvis liste · Kræver kontrol':'';
  function trace(side,s){
    const l=side.levels.find(l=>l.id===s.level);
    const bay=side.bays.findIndex(b=>b.id===s.bay);
    const place=[s.position?'Række '+s.position:'',bay>=0?'Fag '+(bay+1):'',
      l?quickMetres(l.height):'',s.use||''].filter(Boolean).join(' · ');
    const choices=(s.choices||[]).map(id=>{
      if(l.anchors?.id===id)return 'Registreret røranker';
      const p=l.parts.find(p=>p.id===id);
      return quickPartName(p)+' i fag '+(side.bays.findIndex(b=>b.id===p.bay)+1);
    });
    return `<li data-source="${esc(JSON.stringify(s))}">${s.qty} × ${place}${choices.length?'<small>'+esc(choices.join(' · '))+'</small>':''}</li>`;
  }
  function contribution({side,name,qty,sources}){
    const summary=`<strong>${esc(name)}</strong><b>${qty} stk.</b>`;
    // Keep the full traces out of the DOM until requested on larger cases.
    if(sides.length>1)return `<details class="q-from" data-id="${esc(side.id)}">
      <summary>${summary}</summary></details>`;
    return `<div class="q-from" data-id="${esc(side.id)}">${summary}</div>
      <ul>${sources.map(s=>trace(side,s)).join('')}</ul>`;
  }
  dialog.innerHTML=`<div class="quick-head"><h2 id="quickTitle">Materialer</h2><button id="qCloseList">Luk</button></div>
    <strong id="qListContext">${sides.length===1?'Gemt side · '+quickMetres(quickTotal(sides[0])):'Samlet liste · '+sides.length+' sider'}</strong>
    <small>To frie ender pr. side · Ingen hjørnesamlinger</small>
    <div id="qListNotice"><strong></strong><small></small>
      ${notes.map(n=>'<small>'+esc(n)+'</small>').join('')}
      <div id="qDeckInfo"></div></div>
    <div id="qPackTools"></div>
    <p id="qHint">Tryk på en linje for at se, hvor delene er talt.</p>
    <section id="qPackView" hidden></section>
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
  quickPacking(dialog,lines,notes,decks,warning);
  $('qCloseList').focus({preventScroll:true});
}
