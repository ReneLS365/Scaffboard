// Front view only. Both sheets project the same side in millimetres, independent
// of the editor's minimum touch sizes, scroll position and current zoom.
const quickFloorCount=side=>side.levels.length+(side.levels.length===1?' etage':' etager');

function quickFront(side,width,height,mini,selected){
  const {bays,levels}=side,total=quickTotal(side),top=levels.at(-1).height;
  const left=mini?5:12,right=mini?5:54,above=mini?13:26,below=mini?6:42;
  const scale=Math.min((width-left-right)/total,(height-above-below)/top);
  if(scale<=0)return '';
  const x0=left+(width-left-right-total*scale)/2;
  const ground=above+(height-above-below+top*scale)/2;
  const edges=[x0];
  for(const bay of bays)edges.push(edges.at(-1)+bay.length*scale);
  const end=edges.at(-1),roof=ground-top*scale;
  const label=mm=>(mm/1000).toLocaleString('da-DK',{maximumFractionDigits:3});
  const drawing=[],marks=[];
  const gates=(side.gates||[]).map(gate=>({gate,top:quickGateTop(side,gate),bays:new Set(gate.bays)}));
  for(const [j,l] of levels.entries()){
    const y=ground-l.height*scale,base=ground-(levels[j-1]?.height||0)*scale;
    const floor=base-y,work=l.role==='work';
    const missing=new Set(l.omitted),uprights=new Set(),decks=[],symbols=[];
    const parts=new Map();
    for(const part of l.parts){
      if(!parts.has(part.bay))parts.set(part.bay,[]);
      parts.get(part.bay).push(part);
    }
    for(const [i,b] of bays.entries()){
      const x=edges[i],w=edges[i+1]-x;
      if(selected?.has(j*bays.length+i)){
        marks.push(`<rect class="q-front-selected" x="${x}" y="${y}" width="${w}" height="${floor}"/>`);
      }
      if(missing.has(b.id)){
        if(!gates.some(g=>j<g.top&&g.bays.has(b.id))){
          const r=Math.min(w/4,floor/4,mini?3:6),cx=x+w/2,cy=y+floor/2;
          symbols.push(`<path stroke="#81928d" d="M${cx-r} ${cy-r}l${2*r} ${2*r}M${cx-r} ${cy+r}l${2*r} ${-2*r}"><title>Fag ${i+1} fjernet</title></path>`);
        }
        continue;
      }
      uprights.add(x).add(edges[i+1]);
      decks.push(`M${x} ${y}h${w}`);
      for(const p of parts.get(b.id)||[]){
        const size=Math.min(w*.48,floor*.9,mini?13:26);
        const dx=p.kind==='console'?0:p.kind==='ladder'?w-size:(w-size)/2;
        const dy=p.kind==='console'?0:p.kind==='swap'?floor-size:(floor-size)/2;
        const path=p.kind==='brace'?`M${x} ${base}l${w} ${-floor}`:quickPaths[p.kind];
        const move=p.kind==='brace'?'':`transform="translate(${x+dx} ${y+dy}) scale(${size/22})"`;
        symbols.push(`<path data-symbol="${p.kind}" d="${path}" ${move} vector-effect="non-scaling-stroke">
          <title>Fag ${i+1} · ${esc(quickPartName(p))}</title></path>`);
      }
    }
    drawing.push(`<g data-level="${l.id}">
      <title>${quickRoleName(l)} · ${quickMetres(l.height)}</title>
      <path class="q-posts" d="${[...uprights].map(x=>`M${x} ${base}V${y}`).join('')}"/>
      <path class="q-decks" d="${decks.join('')}" ${work?'':'stroke-dasharray="4 2"'}/>
      ${symbols.join('')}
      ${mini?'':`<text x="${end+6}" y="${y+4}">${work?'A':'M'} ${label(l.height)}</text>`}
    </g>`);
  }
  for(const {gate,top} of gates){
    const positions=quickGatePositions(bays,gate);
    const x=edges[positions[0]-1],w=edges[positions.at(-1)]-x,h=levels[top-1].height*scale;
    const beam=gate.length?' · '+quickBeamLabel(gate.length):'';
    drawing.push(`<g data-opening="${gate.id}">
      <title>${quickGateLabel(side,gate)} · ${quickGateHeight(side,gate)}${beam}</title>
      <rect x="${x}" y="${ground-h}" width="${w}" height="${h}" fill="#def1fe"/>
      <path d="M${x} ${ground-h}h${w}m0 ${Math.min(h/3,mini?2:4)}h${-w}" stroke="#175881"/>
      ${!mini&&h>=18&&w>=53?`<text text-anchor="middle" x="${x+w/2}" y="${ground-h/2+6}">Port${gate.length?' · '+gate.length/1000+' m':''}</text>`:''}
    </g>`);
  }
  for(const [i,row] of (side.frames||[]).entries()){
    if(!row.hoist)continue;
    const r=mini?4:8;
    drawing.push(`<g data-top="${row.id}" transform="translate(${edges[i]} ${roof-r-2})">
      <title>Hejseramme-top · række ${i+1}</title>
      <rect x="${-r}" y="${-r}" width="${2*r}" height="${2*r}" rx="2" fill="#205444"/>
      <path d="M${-r/2} ${-r*.62}v${r*1.24}M${r/2} ${-r*.62}v${r*1.24}M${-r/2} 0h${r}" stroke="white"/>
    </g>`);
  }
  const door=quickDoor(side,bays);
  if(door){
    const x=x0+side.door*scale,r=mini?2:4;
    drawing.push(`<path class="q-fixed" d="M${x-r} ${ground}v${-r*3}h${2*r}v${r*3}">
      <title>Fast dør · ${quickMetres(side.door)}</title></path>`);
  }
  drawing.push(`<path d="M${x0-3} ${ground}H${end+3}" stroke="#78908a"/>`);
  if(!mini&&bays.every(b=>b.length*scale>=11)){
    const rotate=bays.some(b=>b.length*scale<8*label(b.length).length+4);
    for(const [i,b] of bays.entries()){
      const x=(edges[i]+edges[i+1])/2;
      const pos=rotate?`transform="translate(${x+3} ${ground+8}) rotate(-90)" text-anchor="end"`
        :`x="${x}" y="${ground+17}" text-anchor="middle"`;
      drawing.push(`<text ${pos}>${label(b.length)}</text>`);
    }
  }
  return `<svg role="img" aria-label="Forfra · ${quickMetres(total)} · ${quickFloorCount(side)}"
    viewBox="0 0 ${width} ${height}" fill="none">${drawing.join('')}${marks.join('')}</svg>`;
}

function quickOverview(parent,sides,all,name,selected){
  const sheet=document.createElement('dialog');
  sheet.id='qOverview';
  sheet.setAttribute('aria-labelledby','qOverviewTitle');
  const side=sides[0];
  const symbols=new Set(side.levels.flatMap(l=>l.parts.map(p=>p.kind)));
  const summary=s=>quickMetres(quickTotal(s))+' · '+s.bays.length+' fag · '+quickFloorCount(s);
  sheet.innerHTML=`<div class="q-bar">
      <button id="qReturn">‹ Tilbage</button>
      <strong id="qOverviewTitle">${all?'Alle sider · '+sides.length:esc(name||quickName(side))}</strong>
    </div>
    ${all?`<div id="qGallery">${sides.map((s,i)=>`
      <button data-side-action="edit" data-id="${esc(s.id)}">
        <strong>${i+1} · ${esc(quickName(s))}</strong>
        <span class="q-front"></span>
        <small>${quickMetres(quickTotal(s))} · ${quickFloorCount(s)}</small>
      </button>`).join('')}</div>`:`
      <strong class="q-dimensions">${summary(side)}</strong>
      <div class="q-front"></div>
      <div class="q-legend">
        <strong>Forfra · mål i meter</strong>
        <small>A · Arbejdsetage &nbsp; M · Montagelag</small>
        <div>${[...symbols].map(kind=>`<span>${quickIcon(kind)}${kind==='console'?'Konsol':quickPartName({kind})}</span>`).join('')}</div>
        ${selected?.size?`<small>${selected.size} markeret i gitteret</small>`:''}
        ${side.frames?.some(r=>r.hoist)?'<small>H · Hejseramme-top</small>':''}
        ${side.door!=null?`<small>Fast dør · ${quickMetres(side.door)} fra venstre</small>`:''}
        ${(side.gates||[]).map(g=>`<small>${quickGateLabel(side,g)} · ${g.length/1000} m drager · ${quickGateHeight(side,g)}</small>`).join('')}
      </div>`}`;
  parent.append(sheet);
  const boxes=[...sheet.querySelectorAll('.q-front')];
  const resize=new ResizeObserver(entries=>{
    for(const {target,contentRect:{width,height}} of entries){
      target.innerHTML=quickFront(sides[boxes.indexOf(target)],width,height,all,selected);
    }
  });
  for(const box of boxes)resize.observe(box);
  sheet.onclose=()=>{resize.disconnect();sheet.remove();};
  sheet.onclick=e=>{
    // Gallery buttons bubble to quickSideMenu's existing ID-based edit action.
    if(all&&e.target.closest('[data-side-action]'))return sheet.close();
    e.stopPropagation();
    if(e.target.closest('#qReturn'))sheet.close();
  };
  sheet.showModal();
}
