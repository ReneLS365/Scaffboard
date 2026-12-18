// Coordinates are metres from the start of the wall, elevations share the case datum.
function compareGable(profile,bays){
  const spans=[],eps=1e-8;
  const at=(a,b,x)=>a[1]+(b[1]-a[1])*(x-a[0])/(b[0]-a[0]);
  const cuts=[...new Set([...profile.map(p=>p[0]),...bays.flatMap(b=>[b.x,b.end])])]
    .filter(x=>x>=profile[0][0]&&x<=profile.at(-1)[0]).sort((a,b)=>a-b);
  for(let i=1;i<cuts.length;i++){
    const x=cuts[i-1],end=cuts[i];
    if(end-x<eps)continue;
    const j=profile.findIndex(p=>p[0]>=end-eps);
    const target=u=>at(profile[j-1],profile[j],u)+1;
    const bay=bays.find(b=>b.x<=x+eps&&b.end>=end-eps);
    const push=(a,b,status)=>spans.push({x:a,end:b,y:target(a),z:target(b),status,bay:bay?.index});
    if(!bay||bay.open){push(x,end,'gap');continue;}
    if(![bay.y,bay.z].every(Number.isFinite)){push(x,end,'missing');continue;}
    const diff=u=>at([bay.x,bay.y],[bay.end,bay.z],u)-target(u);
    const l=diff(x),r=diff(end);
    if(Math.min(l,r)<-eps&&Math.max(l,r)>eps){
      const cross=x+(end-x)*l/(l-r);
      push(x,cross,l<0?'low':'ok');push(cross,end,r<0?'low':'ok');
    }else push(x,end,Math.min(l,r)<-eps?'low':'ok');
  }
  return spans;
}
const gableLabels={low:'Under mållinje',gap:'Ingen dækning i skitsen',missing:'Mangler mål',ok:'Mållinje nået i skitsen'};
const gableColors={low:'#bf2727',gap:'#ac5200',missing:'#7151a0',ok:'#007866'};
function gableHeight(value){
  const n=num(value);
  return /^[+-]?\d+(?:[.,]\d{1,3})?$/.test(String(value).trim())&&Math.abs(n)<=1000?n:NaN;
}
const gNum=n=>n.toLocaleString('da-DK',{maximumFractionDigits:3,minimumFractionDigits:2});
function gableConfig(r){return data.gables?.find(g=>g.id===r.id&&g.building===r.buildingId);}
function gableModel(r){
  const d=data.input,b=JSON.parse(proposal().building),i=b.sides.findIndex(s=>s.id===r.id);
  const s=b.sides[i],g=gableConfig(r);
  if(!g?.on||d.job!=='roof'||s?.kind!=='gable')return null;
  let x=r.plan.start;
  const bays=r.bays.map((bay,index)=>{
    const start=x;x+=bay.length;
    const key=[Math.round(start*1000),Math.round(x*1000)].join('/');
    const row=g.rows.find(a=>a.key===key)||{};
    return {key,index,x:start,end:x,open:!!row.open,y:gableHeight(row.left),z:gableHeight(present(row.right)?row.right:row.left),row,deck:bay.ys.at(-1)};
  });
  const result={id:r.id,bays,depth:r.width+b.gap+(b.align==='overhang'?s.overhang:0)-s.overhang};
  const missing=reason=>({...result,error:'Kan ikke kontrolleres – mangler '+reason});
  if(!present(d.settings.base)||!['common-datum','terrain-underside'].includes(d.measurementMode))return missing('fælles højdenul');
  if(!Number.isFinite(ridgeRun(i)))return missing('kipplacering');
  const profile=clone(r.plan.profile);
  if(profile.length<3||profile.some(([u,h],k)=>![u,h].every(Number.isFinite)||k&&profile[k-1][0]>=u))return missing('entydig tagprofil');
  if(d.shape==='rect'){
    const a=b.sides[i===1?0:2].overhang,c=b.sides[i===1?2:0].overhang;
    if((a||c)&&!['wall','edge'].includes(d.runReference))return missing('målepunkt for vandret løb i Bygning');
    if(d.runReference==='edge'){profile[0][0]-=a;profile.at(-1)[0]+=c;}
    else if(a||c)result.note='Kun mellem murene. Kan ikke kontrolleres – mangler højder ved udhængets kanter.';
  }else if(s.overhang&&d.runReference!=='wall')return missing('målepunkt ved mur');
  const spans=compareGable(profile,bays);
  for(const t of spans)t.color=gableColors[t.status];
  return {...result,profile,spans};
}
function gableReport(m){
  if(m.error)return '<p class="notice">Mangler mål · '+esc(m.error)+'</p>';
  const issues=[];
  for(const t of m.spans){
    if(t.status==='ok')continue;
    const prev=issues.at(-1);
    if(prev&&prev.end===t.x&&prev.status===t.status&&prev.bay===t.bay)prev.end=t.end;
    else issues.push({...t});
  }
  return '<p>Tagkant → mållinje (kote i m)<br>'+m.profile.map(([x,y])=>gNum(x)+' m · '+gNum(y)+' → '+gNum(y+1)).join('<br>')+'</p>'+
    (m.note?'<p>'+esc(m.note)+'</p>':'')+
    (!issues.length&&!m.note?'<strong>Mållinje nået i skitsen</strong>':'')+
    issues.map(t=>'<p style="border-left:5px solid '+gableColors[t.status]+';padding-left:8px"><b>'+gableLabels[t.status]+'</b><br>'+
    (t.bay==null?'':'Fag '+(t.bay+1)+' · ')+gNum(t.x)+'–'+gNum(t.end)+' m'+(t.status==='missing'?'<br>Kan ikke kontrolleres – mangler overkant':'')+'</p>').join('');
}
function gablePanel(r){
  if(data.input.job!=='roof'||r.plan.kind!=='gable')return '';
  const m=gableModel(r);
  return `<section class="notice" id="gablePanel"><label><input id="gableOn" type="checkbox" ${m?'checked':''}> Gavlkontrol · ${esc(r.name)}</label>
  ${m?`<p>Tagprofil i brun · mållinje stiplet 1.000 mm lodret over tagkanten · tegnet rækværk i blå. Afstand fra murens start. Koter i meter med højst tre decimaler. Kun skitsegeometri.</p>
  ${m.bays.map(f=>`<div><strong>Fag ${f.index+1} · ${gNum(f.x)}–${gNum(f.end)} m<br>Øverste dæk ${fmt(f.deck)} m</strong>
    <div class="grid">${['left','right'].map((k,j)=>`<label>${j?'Slut (tom = vandret)':'Overkant, kote (m)'}<input maxlength="16" inputmode="decimal" data-gable="${k}" data-index="${f.index}" value="${esc(f.row[k])}" ${f.open?'disabled':''}></label>`).join('')}</div>
    <label><input type="checkbox" data-gable="open" data-index="${f.index}" ${f.open?'checked':''}> Åbning i skitsen</label></div>`).join('')}
    <div id="gableReport" aria-live="polite">${gableReport(m)}</div>
    <div class="row"><button data-view="front">Facade</button><button data-view="iso">3D</button></div>`:''}</section>`;
}
root.addEventListener('input',e=>{
  const el=e.target,k=el.dataset.gable;
  if(!k&&el.id!=='gableOn')return;
  const {r}=assemblyTarget();
  if(historyInput!==el){snapshot();historyInput=el;}
  let g=gableConfig(r);
  if(!g){g={id:r.id,building:r.buildingId,on:false,rows:[]};(data.gables??=[]).push(g);}
  if(!k)g.on=el.checked;
  else{
    const {key}=gableModel(r).bays[+el.dataset.index];
    let row=g.rows.find(a=>a.key===key);
    if(!row){row={key};g.rows.push(row);}
    row[k]=k==='open'?el.checked:el.value.slice(0,32);
  }
  store();
  if(!k||k==='open')$('gablePanel').outerHTML=gablePanel(r);
  else $('gableReport').innerHTML=gableReport(gableModel(r));
});
