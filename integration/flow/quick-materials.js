// One saved side. Frame rows are positions, while cell choices travel with bay IDs.
function quickMaterials(side){
  const {bays,levels}=side,lines=new Map(),notes=new Set();
  const top=levels.at(-1),rows=side.frames||bays.concat(null).map((_,i)=>({id:side.id+'-'+i}));
  function add(key,label,source,qty=1){
    if(!lines.has(key))lines.set(key,{key,label,qty:0,sources:[]});
    const line=lines.get(key);
    line.qty+=qty;
    line.sources.push({side:side.id,...source,qty});
  }
  if(side.job==='roof')notes.add('Tagets afslutning, gelændere og fodspark er ikke afklaret.');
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
    if(!work)notes.add('Montagelag og opgang på montagelag er ikke fuldt afklaret.');
    if(l.anchors){
      const a=l.anchors,at={level:l.id,choices:[a.id]};
      add('anchor:'+(a.catalogId||'unknown'),a.catalogId?catalogPart(a.catalogId).label:'Røranker · variant uafklaret',at,a.qty);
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
      const wide=consoleName==='Konsol 70';
      if(bracket){
        // Count a support only once even if two neighbouring decks use it.
        for(const pos of [i,i+1]){
          if(!supports.has(pos))supports.set(pos,[]);
          supports.get(pos).push(bracket);
        }
        if(!wide)notes.add('Dæk på andre konsoltyper end 70 cm er ikke afklaret.');
      }
      if(!work)continue;
      if(swap&&(!wide||ladder)){
        notes.add('Dørudskiftning kræver afklaring ved opgang eller manglende 70 cm-konsol. Dæk i feltet er udeladt.');
      }else if(swap){
        add('claw:'+b.length,'Klo-dæk '+length,{...at,choices:[swap.id,bracket.id]},2);
      }else{
        if(ladder){
          const from={...at,choices:[ladder.id]};
          add('hatch:'+b.length,'Lemdæk '+length,from);
          add('ladder','Løs stige',from);
        }else add('deck:'+b.length,'Heldæk '+length,{...at,use:'ramme'});
        if(wide)add('deck:'+b.length,'Heldæk '+length,{...at,use:'konsol',choices:[bracket.id]});
      }
      if(side.job==='roof')continue;
      add('guard:'+b.length,'Udvendigt gelænder '+length,swap?{...at,choices:[swap.id]}:at,swap?1:2);
      if(!swap)add('toe:'+b.length,'Fodspark '+length,at);
    }
    for(const [i,parts] of supports){
      const at={row:rows[i].id,position:i+1,level:l.id,choices:parts.map(p=>p.id)};
      if(parts.some(p=>p.catalogId!==parts[0].catalogId)){
        notes.add('Forskellige konsoltyper deler rammerække. Varianten er uafklaret.');
        const ids=parts.map(p=>p.catalogId).sort();
        add('console:unknown:'+ids.join(':'),ids.map(id=>catalogPart(id).label).join(' / ')+' · variant uafklaret',at);
      }else add('console:'+parts[0].catalogId,catalogPart(parts[0].catalogId).label,at);
    }
    // Two free ends on a single facade. The top has Ende-G in place of singles.
    if(work&&side.job==='facade'){
      for(const i of [0,bays.length]){
        const end={row:rows[i].id,position:i+1,level:l.id};
        if(l!==top)add('cross:single','Enkelt tværgelænder',end,2);
        add('cross:double','Dobbelt tværgelænder',end);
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

function showQuickMaterials(dialog,sides){
  const {lines,notes}=combinedQuickMaterials(sides);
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
    <div class="notice"><strong>Delvis liste · Kræver kontrol</strong>
      <small>Varenumre og montagemål er ikke verificeret. Ingen montagegodkendelse.</small>
      ${notes.map(n=>'<small>'+esc(n)+'</small>').join('')}</div>
    <div id="qPackTools"></div>
    <p id="qHint">Tryk på en linje for at se, hvor delene er talt.</p>
    <section id="qPackView" hidden></section>
    <section id="qLines">${lines.map(line=>`<details>
      <summary><span>${esc(line.label)}</span><b>${line.qty}</b></summary>
      <small>Varenummer og montagemål · Kræver kontrol</small>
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
  quickPacking(dialog,lines,notes);
  $('qCloseList').focus({preventScroll:true});
}
