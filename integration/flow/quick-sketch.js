// Nominal bays from the compiled profile. No component or mounting dimensions.
const quickLengths=[...new Set(profile.companyBayLengthsMm||[])]
  .filter(mm=>Number.isSafeInteger(mm)&&mm>0).sort((a,b)=>b-a);

function compareBays(a,b){
  const rank=b.threes-a.threes || a.kinds-b.kinds || a.count-b.count;
  if(rank)return rank;
  for(let i=0;i<a.counts.length;i++){
    if(a.counts[i]!==b.counts[i])return b.counts[i]-a.counts[i];
  }
  return 0;
}

const quickMaxTotal=160000+quickLengths.at(-1);
function quickAllowed(delta,margin){
  return delta===0||!!margin&&Math.abs(delta)<=margin.mm&&
    (margin.direction==='both'||margin.direction===(delta<0?'shorter':'longer'));
}

// The margin ranking must run before pruning each subtotal. A useful remainder
// can be outside the four best exact-mode rows even at the same total.
function quickSuggestions(target,margin=null){
  const shortest=quickLengths.at(-1);
  const limit=margin?Math.min(quickMaxTotal,target+(margin.direction==='shorter'?0:margin.mm)):target+shortest;
  const short=quickLengths.indexOf(700),scarce=quickLengths.indexOf(1000);
  function compareMargin(a,b){
    for(const i of [short,scarce]){
      if(i>=0&&a.counts[i]!==b.counts[i])return a.counts[i]-b.counts[i];
    }
    if(a.threes!==b.threes)return b.threes-a.threes;
    for(let i=0;i<quickLengths.length;i++){
      if(a.counts[i]!==b.counts[i])return b.counts[i]-a.counts[i];
    }
    return 0;
  }
  function best(rows){
    return margin?rows.sort(compareMargin).slice(0,6):rows.sort(compareBays).slice(0,4);
  }
  function gcd(a,b){return b?gcd(b,a%b):a;}
  const unit=quickLengths.reduce(gcd);
  const empty={counts:quickLengths.map(()=>0),count:0,kinds:0,threes:0,total:0};
  const solutions=new Map([[0,[empty]]]);
  for(const [index,length] of quickLengths.entries()){
    // Separate the first copy from repeats: only the first adds a distinct length.
    const withLength=new Map();
    for(let total=length;total<=limit;total+=unit){
      const prev=total-length;
      const from=[...(solutions.get(prev)||[]),...(withLength.get(prev)||[])];
      if(!from.length)continue;
      const rows=from.map(row=>{
        const counts=row.counts.slice();
        const first=counts[index]++===0;
        return {counts,count:row.count+1,kinds:row.kinds+Number(first),
          threes:row.threes+Number(length===3000),total};
      });
      withLength.set(total,best(rows));
    }
    for(const [total,rows] of withLength)solutions.set(total,best([...(solutions.get(total)||[]),...rows]));
  }
  const exact=solutions.get(target);
  if(margin){
    const choices=[];
    for(const [total,rows] of solutions){
      if(total&&quickAllowed(total-target,margin))choices.push(...rows);
    }
    const ranked=best(choices);
    // Keep an exact alternative and both permitted directions in reach, even
    // when several high-ranking combinations have the very same length.
    for(const option of [exact?.[0],choices.find(r=>r.total<target),choices.find(r=>r.total>target)]){
      if(option&&!ranked.includes(option))ranked.push(option);
    }
    return ranked.sort(compareMargin);
  }
  if(exact)return exact;
  const totals=[...solutions.keys()].filter(n=>n>0).sort((a,b)=>a-b);
  const lower=totals.filter(n=>n<target).at(-1),upper=totals.find(n=>n>target);
  return [lower,upper].filter(Boolean).map(n=>solutions.get(n)[0])
    .sort((a,b)=>Math.abs(a.total-target)-Math.abs(b.total-target)||a.total-b.total);
}

const quickMetres=mm=>(mm/1000).toLocaleString('da-DK',{minimumFractionDigits:2,maximumFractionDigits:3})+' m';
function quickDifference(delta){
  if(!delta)return 'Præcist match';
  return (delta>0?'+':'−')+fmt(Math.abs(delta)/10)+' cm';
}

function quickDeviation(delta){
  if(!delta)return 'Præcist match';
  return fmt(Math.abs(delta)/10)+' cm '+(delta<0?'kortere':'længere');
}
function quickMarginText(margin){
  const names={shorter:'kortere',longer:'længere',both:'begge retninger'};
  return 'Margen '+fmt(margin.mm/10)+' cm · '+names[margin.direction];
}
function quickBayOrder(row){
  return row.counts.flatMap((count,i)=>Array(count).fill(quickLengths[i]));
}
function quickElevation(row,levels){
  const bays=quickBayOrder(row);
  const label=mm=>(mm/1000).toLocaleString('da-DK',{maximumFractionDigits:3});
  const left=12,width=levels.some(mm=>label(mm).length>3)?226:248,right=left+width,top=18;
  // Keep the labels apart even for very long sides or a low first deck.
  const pitch=Math.max(25,Math.min(42,width*2000/row.total));
  const first=Math.max(16,Math.min(130,pitch*levels[0]/2000));
  const ground=top+(levels.length-1)*pitch+first;
  const edges=[left];
  for(const mm of bays)edges.push(edges.at(-1)+width*mm/row.total);
  const labels=bays.map(mm=>fmt(mm/1000));
  const fits=labels.every((label,i)=>edges[i+1]-edges[i]>=label.length*8+5);
  const desc=bays.length+' fag, '+(bays.length+1)+' rammerækker. Dækhøjder i meter: '+levels.map(label).join(' / ');
  return `<svg id="quickElevation" viewBox="0 0 320 ${ground+(fits?49:12)}" role="img" aria-label="${desc}">
    <defs><pattern id="quickGrid" width="12" height="12" patternUnits="userSpaceOnUse"><path d="M12 0H0V12" fill="none" stroke="#e0e9e5"/></pattern></defs>
    <rect width="100%" height="100%" fill="url(#quickGrid)"/>
    <path d="M4 ${ground}H${right+8}" stroke="#65877e" stroke-width="2"/>
    ${edges.map(x=>`<path class="quick-frame" d="M${x} ${ground}V${top}" stroke="#244d47" stroke-width="2"/>`).join('')}
    ${levels.map((mm,i)=>{
      const y=top+(levels.length-1-i)*pitch;
      return `<path d="M${left} ${y}H${right}" stroke="#137566" stroke-width="4"/>
        <path d="M${right+3} ${y}h6" stroke="#759690"/>
        <text x="315" y="${y+5}" text-anchor="end" class="quick-level">${label(mm)} m</text>`;
    }).join('')}
    ${fits?`<g stroke="#967047"><path d="M${left} ${ground+11}H${right}"/>
      ${edges.map(x=>`<path d="M${x} ${ground+5}v12"/>`).join('')}</g>
      ${labels.map((label,i)=>`<text class="quick-bay" x="${(edges[i]+edges[i+1])/2}" y="${ground+34}" text-anchor="middle">${label}</text>`).join('')}` : ''}
  </svg>${fits?'':`<div class="quick-chain">${quickChain(row)}</div>`}`;
}

function quickChain(row){
  return row.counts.flatMap((count,i)=>{
    const label=fmt(quickLengths[i]/1000);
    if(count>=4||row.count>6&&count>1)return [count+' × '+label];
    return Array(count).fill(label);
  }).join(' + ')+' m';
}

function openQuickSketch(dedicated=false){
  // close() queues its event. Release the old controls' IDs before reusing them.
  root.querySelector('#quickSketch:not([open])')?.remove();
  const dialog=document.createElement('dialog');
  dialog.id='quickSketch';
  dialog.setAttribute('aria-labelledby','quickTitle');
  dialog.innerHTML=`<div class="quick-head"><h2 id="quickTitle" tabindex="-1">Hurtig skitse</h2>
      <button type="button" id="quickCancel">Annullér</button></div>
    <section id="qSides"></section>
    <form id="quickForm" autocomplete="off">
      <div class="q-help-line q-help-purpose">
        <section id="qPurpose">
          <h3>Hvad skal stilladset bruges til?</h3>
          <button type="button" data-job="roof">Tagudskiftning</button>
          <button type="button" data-job="facade">Omfugning</button>
        </section>
        ${quickHelpButton('purpose')}
      </div>
      <div id="qDimensions" hidden>
      <button type="button" id="qChangePurpose"></button>
      <p>Mål for én lige side · ${esc(profile.system)}</p>
      <label>Ønsket stilladslængde (m)<input id="quickLength" inputmode="decimal" placeholder="13,00"></label>
      <label>Højde til øverste dæk (m)<input id="quickHeight" inputmode="decimal" placeholder="9,00"></label>
      <label>Antal etager<input id="quickFloors" inputmode="numeric" placeholder="5"></label>
      <small>Ét dæk pr. etage. Der er 2 m mellem dækkene.</small>
      <div id="qTolerance">
        <label class="q-opt"><input type="checkbox" id="qAllow">Tillad margen på denne side</label>
        <div id="qBounds" hidden>
          <label>Retning<select id="qDirection"><option value="shorter">Kortere</option><option value="longer">Længere</option><option value="both">Begge</option></select></label>
          <label>Margen (cm)<input id="qMargin" inputmode="decimal" value="15"></label>
        </div>
      </div>
      <p class="error" id="quickError" role="alert"></p>
      <button class="primary" type="submit">Vis fagforslag</button>
      <button id="qPick" type="submit">Vælg fag selv</button>
      </div>
    </form>
    <section id="quickResult" hidden></section>
    <section id="qCustom" hidden>
      <div class="q-readout">
        <div class="quick-target"><strong id="qGoal"></strong><button id="qRetarget">Ret mål</button></div>
        <div id="qMeasure" aria-live="polite"></div>
      </div>
      <h3>Vælg fag selv</h3>
      <div class="q-lengths">${quickLengths.map(mm=>`<button data-length="${mm}">+ ${quickMetres(mm)}</button>`).join('')}</div>
      <p id="qSequenceTitle"></p>
      <div id="qSequence"></div>
      <div id="qLimits"></div>
      <p id="qReason" role="status"></p>
      <button class="primary" id="qUse">Brug fag og redigér</button>
      <button id="qSuggest">Vis forslag</button>
    </section>
    <small class="quick-note">Skitsen er ikke en montagegodkendelse.</small>`;
  root.append(dialog);
  const form=$('quickForm'),result=$('quickResult');
  quickSideMenu(dialog,form);
  if(dedicated){
    const id=new URL(location.href).searchParams.get('skitse');
    const current=engine().active();
    const name=caseTitle(engine().flowRead()?.input.name || (current.title==='Ny fagplan'?'':current.title),id);
    const title=document.createElement('div');
    title.className='quick-case';
    title.innerHTML=`
      ${data.proposal||current.buildings?.length?'<strong>'+esc(name)+'</strong>':
        '<label>Sagsnavn<input id="quickCaseName" maxlength="100" value="'+esc(name)+'"></label>'}
      <small>${id?'Sag · '+esc(id.slice(0,8)):'Lokal kladde'}</small>
      <small id="flowSave" role="status"></small>`;
    $('qSides').before(title);
    updateStatus();
    if($('quickCaseName'))$('quickCaseName').onchange=e=>{
      data.input.name=e.target.value.trim()||name;
      e.target.value=data.input.name;
      store();
    };
  }
  let target,levels,rows,selected,margin,job;
  function purpose(button){
    job=button?.dataset.job;
    $('qPurpose').hidden=!!job;
    $('qDimensions').hidden=!job;
    dialog.scrollTop=0;
    if(job){
      $('qChangePurpose').textContent=button.textContent+' · Skift formål';
      $('quickLength').focus();
    }else $('qPurpose').querySelector('button').focus();
  }
  const custom=$('qCustom'),tolerance=$('qTolerance'),manual=[];
  function readMargin(){
    if(!$('qAllow').checked)return null;
    const value=$('qMargin').value.trim();
    const mm=/^\d+(?:[,.]\d)?$/.test(value)?Math.round(num(value)*10):NaN;
    if(!Number.isSafeInteger(mm)||mm<=0)return false;
    return {mm,direction:$('qDirection').value};
  }
  function preview(index,explicit=false){
    selected=index;
    const row=rows[index];
    const delta=row?row.total-target:0;
    const allowed=quickAllowed(delta,margin);
    const difference=margin?quickDeviation:quickDifference;
    result.innerHTML=`<div class="quick-target">Ønsket ${quickMetres(target)}<button id="quickEdit">Ret mål</button></div>
      <small>${margin?quickMarginText(margin):'Præcis længde'}</small>
      <button id="qManualBays">Vælg fag selv</button>
      ${row?`<div class="quick-actual"><strong>Forslag · ${quickMetres(row.total)}</strong>
        <span>${difference(delta)}</span></div>
      ${!allowed?'<p class="notice">Ingen præcis kombination. Tillad margen under Ret mål for at vælge en anden længde.</p>':''}
      <h3>${row.count} fag · ${row.count+1} rammerækker</h3>
      <div class="quick-paper">${quickElevation(row,levels)}</div>
      <small>Fagmål i meter · Højder fra jorden</small>
      <button id="quickChoose" class="primary spaced" ${allowed?'':'disabled'}>${delta?'Vælg '+quickMetres(row.total)+' · '+quickDeviation(delta):'Redigér i gitteret'}</button>
      <h3 class="spaced">Fagkombinationer</h3>
      ${rows.map((r,i)=>`<button class="quick-choice" data-quick="${i}" aria-pressed="${index===i&&(explicit||r.total===target)}">
        <span>${quickChain(r)}</span>${margin?`<small>${quickMetres(r.total)} · ${quickDeviation(r.total-target)}</small>`:r.total!==target?`<b>${quickDifference(r.total-target)}</b>`:''}</button>`).join('')}`:
        '<p class="notice">Ingen kombination inden for margenen. Ret mål eller margen.</p>'}`;
    dialog.scrollTop=0;
  }
  function suggestions(){
    margin=readMargin();
    if(margin===false)return $('qReason').textContent=marginError;
    rows=quickSuggestions(target,margin);
    $('quickError').before(tolerance);
    custom.hidden=form.hidden=true;
    result.hidden=false;
    preview(0);
    $('quickEdit').focus({preventScroll:true});
  }
  const marginError='Angiv en positiv margen i cm med højst én decimal.';
  function updateManual(){
    margin=readMargin();
    const total=manual.reduce((sum,n)=>sum+n,0),delta=total-target;
    const allowed=quickAllowed(delta,margin);
    const remaining=delta<0&&!allowed?'Mangler '+quickMetres(-delta):quickDeviation(delta);
    $('qMeasure').innerHTML=`Fag i alt ${quickMetres(total)}<strong>${remaining}</strong>`;
    $('qSequenceTitle').textContent=manual.length?manual.length+' fag · '+(manual.length+1)+' rammerækker · Tryk for at fjerne':'Tryk på en længde for at tilføje et fag.';
    $('qSequence').innerHTML=manual.map((mm,i)=>`<button data-remove="${i}" aria-label="Fjern fag ${i+1}, ${quickMetres(mm)}">${i+1}. ${fmt(mm/1000)} m ×</button>`).join('');
    let reason='';
    if(margin===false)reason=marginError;
    else if(total>quickMaxTotal)reason='Fagsummen må højst være '+quickMetres(quickMaxTotal)+'. Fjern et fag.';
    else if(manual.length&&!allowed){
      reason=margin?'Uden for valgt margen. Ret fag, retning eller margen.':'Præcis længde er valgt. Ret fag eller tillad margen.';
    }
    $('qReason').textContent=reason;
    $('qUse').disabled=!manual.length||margin===false||total>quickMaxTotal||!allowed;
    $('qSuggest').disabled=margin===false;
  }
  function pick(){
    result.hidden=form.hidden=true;
    custom.hidden=false;
    $('qLimits').append(tolerance);
    $('qGoal').textContent='Ønsket '+quickMetres(target);
    updateManual();
    dialog.scrollTop=0;
    $('qRetarget').focus({preventScroll:true});
  }
  tolerance.oninput=()=>{
    $('qBounds').hidden=!$('qAllow').checked;
    if(!custom.hidden)updateManual();
  };
  function choose(order){
    const total=order.reduce((sum,n)=>sum+n,0);
    if(!order.length||total>quickMaxTotal||margin===false||!quickAllowed(total-target,margin))return;
    const sides=readQuickSides();
    const side=newQuickSide(order,levels,target,margin,job);
    side.name=availableQuickName(sides);
    quickLevelChoices(dialog,side,true,()=>editQuick(dialog,side,sides.length,{creating:true}));
  }
  function metres(input){
    const value=input.value.trim();
    return /^\d+(?:[,.]\d{1,3})?$/.test(value)?Math.round(num(value)*1000):NaN;
  }
  form.onsubmit=event=>{
    event.preventDefault();
    if(!job)return purpose();
    target=metres($('quickLength'));
    const top=metres($('quickHeight')),floorText=$('quickFloors').value.trim(),floors=Number(floorText);
    const error=$('quickError');
    if(!(target>0&&target<=160000))return error.textContent='Angiv en positiv længde op til 160 m med højst tre decimaler.';
    if(!(top>=0&&top<=100000))return error.textContent='Angiv en dækhøjde op til 100 m med højst tre decimaler.';
    if(!/^\d+$/.test(floorText)||floors<1||floors>20)return error.textContent='Angiv et helt antal etager fra 1 til 20.';
    const first=top-(floors-1)*2000;
    if(first<=0)return error.textContent='Første dæk skal være over jorden. Hæv øverste dæk eller vælg færre etager.';
    error.textContent='';
    levels=Array.from({length:floors},(_,i)=>first+i*2000);
    if(readMargin()===false)return error.textContent=marginError;
    if(event.submitter?.id==='qPick')pick();
    else suggestions();
  };
  dialog.onclick=event=>{
    event.stopPropagation();
    const button=event.target.closest('button');
    if(!button)return;
    if(button.dataset.job)return purpose(button);
    if(button.id==='qChangePurpose')return purpose();
    if(button.id==='quickCancel')dialog.close();
    if(button.id==='quickChoose')choose(quickBayOrder(rows[selected]));
    if(button.id==='qManualBays')pick();
    if(button.id==='qSuggest')suggestions();
    if(button.dataset.length){
      manual.push(Number(button.dataset.length));
      updateManual();
    }
    if(button.dataset.remove!=null){
      manual.splice(Number(button.dataset.remove),1);
      updateManual();
    }
    if(button.id==='qUse')choose(manual);
    if(button.id==='quickEdit'||button.id==='qRetarget'){
      $('quickError').before(tolerance);
      result.hidden=custom.hidden=true;
      form.hidden=false;
      $('quickLength').focus();
    }
    if(button.dataset.quick!=null){
      const index=Number(button.dataset.quick);
      preview(index,true);
      result.querySelectorAll('.quick-choice')[index].focus({preventScroll:true});
    }
  };
  dialog.onclose=()=>{
    if(!dialog.isConnected||dialog.open)return;
    dialog.remove();
    if(!dedicated)return;
    const menu=dialog.querySelector('#qSides');
    if(menu&&!menu.hidden&&result.hidden)location.assign(location.pathname+'?vis=sager');
    else openQuickSketch(true);
  };
  dialog.showModal();
  if(dedicated)($('qMaterials')||$('qAdd')).focus({preventScroll:true});
}
