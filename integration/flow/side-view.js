// The frame's inside edge is x=0. Positive x points away from the building.
// Dimensions are in mm. Never use a part name, nominal width or quantity as geometry.
const directionName={in:'Ind mod mur',out:'Ud fra mur'};
const seatName={frame:'Rammedæk',in:'Konsoldæk ind mod mur',out:'Konsoldæk ud fra mur'};
function sideSummary(a){
  const dir=a.slot==='extra'&&(a.consoleDirection||(a.consoleMm?'in':null));
  const title=dir==='unknown'?'Retning mangler':directionName[dir]||seatName[a.deckSeat];
  return title?' · '+esc(title)+(a.consoleMm?' · '+esc(a.consoleMm)+' mm':''):'';
}
function sideFields(f,rule){
  const opts=(names,val)=>Object.entries(names).map(([v,n])=>`<option value="${v}" ${v===val?'selected':''}>${n}</option>`).join('');
  return `<label>Konsolretning<select id="consoleDirection"><option value="">Ikke angivet</option>${opts(directionName,f.consoleDirection)}</select></label>
    <small>Vælg retning for en konsol. Angiv kun kendte mål.</small>
    <div id="deckGeometry" ${isDeckForm(f)?'':'hidden'}>
      <label>Dækkets placering<select id="deckSeat"><option value="">Ikke angivet</option>${opts(seatName,f.deckSeat)}</select></label>
      <label>Inderkant · indryk (mm)<input id="deckInset" inputmode="numeric" value="${esc(f.deckInsetMm)}"></label>
      <small>Fra rammens eller konsollens kant mod muren og udad til nærmeste dækkant. Skriv 0 ved flugt. Tomt betyder ukendt.</small>
      <label>Samlet dækbredde i rækken (mm)<input id="deckWidth" inputmode="numeric" value="${esc(f.deckWidthMm)}"></label>
    </div>
    <label>Murforskydning på dette fag og niveau (mm)<input id="wallShift" inputmode="text" placeholder="Som på planen" value="${esc(rule?.wallShiftMm)}"></label>
    <small>Positivt mål flytter muren mod stilladset. Gælder alle dæk her. Gem med delen.</small>`;
}
function isDeckForm(f){
  return f.slot==='deck'||f.slot==='auto'&&/^(Gulvplade|Ståldæk|Smalt ståldæk|Stigedæk)/.test(catalogPart(f.id)?.label);
}
function updateSideFields(){
  $('deckGeometry').hidden=!isDeckForm(assemblyForm);
  if($('deckGeometry').hidden){
    for(const k of ['deckSeat','deckInset','deckWidth'])$(k).value='';
    rememberAssembly();
  }
}

function endGeometry({r,bay},li,b){
  const side=b.sides.find(s=>s.id===r.id),rule=bay.parts?.[li],parts=rule?.added||[];
  const shift=rule?.wallShiftMm??0,level=r.controlLevels?.[li];
  const mm=m=>Number.isFinite(m)?Math.round(m*1000):NaN;
  const overhang=b.align==='wall'?0:b.align==='overhang'?mm(side?.overhang):NaN;
  const gap=mm(b.gap)+overhang-shift,width=mm(r.width);
  const consoles=[],decks=[],missing=new Set();
  if(!side||!Number.isInteger(shift)||Math.abs(shift)>10000||!Number.isFinite(gap)||!(width>0)||!Number.isFinite(bay.ys[li]))
    return {missing:['Mur eller ramme kan ikke placeres.']};
  for(const a of parts){
    if(!partSymbol(a)?.startsWith('console'))continue;
    // Old consoleMm was explicitly entered under “Konsol indad”.
    const dir=consoleDirection(a);
    const depth=Number.isInteger(a.consoleMm)&&a.consoleMm>0&&a.consoleMm<=2000?a.consoleMm:null;
    consoles.push({dir,depth});
  }
  if(level?.console){
    const depth=mm(num(level.consoleWidth));
    consoles.push({dir:'in',depth:depth>0&&depth<=2000?depth:null,scenario:true});
  }
  for(const a of parts.filter(p=>p.slot==='deck')){
    const seat=a.deckSeat,inset=a.deckInsetMm;
    let base=0;
    if(!['frame','in','out'].includes(seat)||!Number.isInteger(inset)||inset<0||inset>6000){
      missing.add('Angiv placering og indryk for hvert dæk.');continue;
    }
    if(seat!=='frame'){
      const depths=new Set(consoles.filter(c=>c.dir===seat&&!c.scenario).map(c=>c.depth));
      const [depth]=depths;
      if(depths.size!==1||!depth){missing.add('Konsollens retning eller dybde er uafklaret.');continue;}
      if(inset>=depth){missing.add('Indryk ligger uden for konsollen.');continue;}
      base=seat==='in'?-depth:width;
    }
    if(seat==='frame'&&inset>=width){missing.add('Indryk ligger uden for rammen.');continue;}
    const size=a.deckWidthMm;
    decks.push({seat,x:base+inset,size:Number.isInteger(size)&&size>0&&size<=6000?size:null});
  }
  if(!parts.some(p=>p.slot==='deck'))missing.add('Intet dæk med registreret placering på niveauet.');
  const edge=decks.length?Math.min(...decks.map(d=>d.x)):null;
  const distance=missing.size||edge==null?null:gap+edge;
  return {gap,width,shift,consoles,decks,edge,distance,missing:[...missing]};
}
function sideElevation(target,li,b){
  const {gap,width,shift,consoles,decks,edge,distance,missing}=endGeometry(target,li,b);
  const symbols=registeredSymbols(target.bay.parts?.[li]);
  const registrations=symbols.length?`<div class="end-registrations"><b>Registreret på faget</b>
    <ul>${symbols.map(({key,qty})=>`<li data-part="${key}">${partIcon(key)}<span>${partSymbols[key].label} · ${qty} stk.</span></li>`).join('')}</ul>
    ${symbols.some(s=>s.key==='anchor')?'<small>Rørankerets præcise placering er ikke registreret.</small>':''}</div>`:'';
  if(!decks)return '<p id="wallDistance">Mangler mål</p><p>'+esc(missing.join(' '))+'</p>'+registrations;
  const y=target.bay.ys[li];
  const status=distance==null?'Mangler mål':distance===0?'Kontakt · 0 mm':distance<0?'Overlap · '+(-distance)+' mm':distance+' mm';
  const supports=consoles.filter(c=>c.depth&&['in','out'].includes(c.dir)).map(c=>
    c.dir==='in'?{...c,a:0,z:-c.depth}:{...c,a:width,z:width+c.depth});
  const points=[-gap,0,width,...supports.flatMap(c=>[c.a,c.z]),...decks.flatMap(d=>[d.x,d.x+(d.size||0)])];
  const min=Math.min(...points),max=Math.max(...points),x=n=>30+260*(n-min)/(max-min);
  const wall=x(-gap),left=x(0),right=x(width);
  const measurement=distance==null?'':`<path d="M${wall} 75V37 M${x(edge)} 88V37 M${wall} 45H${x(edge)}" stroke-dasharray="3 2"/>
    <path d="M${wall-4} 49l8 -8 M${x(edge)-4} 49l8 -8"/>
    <text x="${Math.max(62,Math.min(258,(wall+x(edge))/2))}" y="29">${status}</text>`;
  return `<div class="end-sheet"><div class="end-title">Opstalt fra siden · niveau ${li+1} · kote ${fmt(y)} m</div>
    <h2>Mur til dækkant</h2><strong id="wallDistance">${status}</strong>
    <svg viewBox="0 0 320 214" role="img" aria-label="Fra enden af faget. Mur til venstre. ${status}">
      <defs><pattern id="brick" width="7" height="7" patternUnits="userSpaceOnUse"><path d="M0 7L7 0" stroke="#90a5a1"/></pattern></defs>
      <rect x="${wall-18}" y="60" width="18" height="120" fill="url(#brick)"/>
      <g stroke="currentColor" fill="none" stroke-width="2">
        <path d="M${wall} 60V180"/>
        <path d="M${left} 177V103H${right}V177 M${left} 158H${right}" stroke-width="4"/>
        ${supports.map(({a,z,dir,scenario})=>{
          const color=scenario?'#596a70':partSymbols.consoleIn.color;
          const arrow=x(z)+(dir==='in'?5:-5);
          return `<path ${scenario?'data-control="console" stroke-dasharray="1 4" stroke-linecap="round"':`data-support="${dir}"`}
            d="M${x(a)} 143L${x(z)} 103H${x(a)}${scenario?'':` M${arrow} 98L${x(z)} 103 ${arrow} 108`}" stroke="${color}" stroke-width="2.5"/>`;
        }).join('')}
        ${decks.map(d=>`<path data-seat="${d.seat}" d="M${x(d.x)} 84V101${d.size?'H'+x(d.x+d.size)+'V88H'+x(d.x)+'Z':''}" fill="#07679e" stroke="#07679e" stroke-width="1"/>`).join('')}
      </g>
      <g stroke="#07679e" stroke-width="1.5" fill="#07679e">${measurement}</g>
      <text x="${wall-9}" y="198">Mur</text>
      <text x="${(left+right)/2}" y="198">Ramme</text>
    </svg>
    ${registrations}
    ${missing.map(t=>`<p>${t}</p>`).join('')}
    <div class="end-notes">
      ${consoles.map(c=>`<p><b>${c.scenario?'Uafklaret skitsekontrol · ':''}Konsol</b> · ${esc(directionName[c.dir]||'Mangler retning')} · ${c.depth?c.depth+' mm':'Mangler mål'}</p>`).join('')}
      ${consoles.length&&!target.bay.parts?.[li]?.added.some(a=>a.slot==='deck'&&['in','out'].includes(a.deckSeat))?'<p>Intet konsoldæk registreret.</p>':''}
      ${decks.map(d=>`<p><b>${seatName[d.seat]}</b> · ${d.size?d.size+' mm bredt':'Kun inderkant vist · bredde ukendt'}</p>`).join('')}
      <p>Stilladsbredde på planen ${width} mm${shift?' · mur forskudt '+shift+' mm':''}</p>
    </div><small>Vandret mål ved valgt niveau. Skitse · ingen montagegodkendelse.</small></div>`;
}
