// Merge registered quantities with current demand only when displaying the case.
// A removed variant retains its last known label and can still be corrected.
function quickBalances(lines,packed){
  const variants=new Map();
  for(const {key,label,qty} of lines){
    // In the packing view there is no expanded trace to distinguish bay lengths.
    const bay=key.match(/^(?:base-)?brace:unknown:(\d+)$/);
    const name=bay?label+' · fag '+fmt(Number(bay[1])/1000)+' m':label;
    variants.set(key,{key,label:name,need:qty});
  }
  // Sum legacy stock before computing shortages, including stock with zero demand.
  for(const item of packed.values()){
    const key=quickAnchorKeys.has(item.key)?quickAnchorKey:item.key;
    if(!variants.has(key)){
      const bracket=quickConsoles.find(c=>'console:'+c.id===key);
      const label=key===quickAnchorKey?'Røranker':bracket?quickConsoleLabel(bracket):item.label;
      variants.set(key,{key,label,need:0});
    }
    const row=variants.get(key);
    row.count=(row.count||0)+item.qty;
  }
  return [...variants.values()].map(({key,label,need,count=0})=>({
    key,label,need,count,missing:Math.max(0,need-count),extra:Math.max(0,count-need)
  }));
}

function quickRestStatus(report){
  return report?'Alle pakbare linjer er pakket. Konsoldæk kræver stadig kontrol.':'Ingen mangler på de viste varianter.';
}

const quickPackWarning='Delvis liste · Kræver kontrol';
const quickPackDisclaimer='Ikke alle varenumre og montagemål er verificeret. Ingen montagegodkendelse.';
const quickListDisclaimer='Ingen montagegodkendelse.';

function quickPackText(title,rest,rows,{notes,report,warning,materials}){
  const text=[title,rest?'Restliste':'Samlet materialeliste'];
  if(rest||warning)text.push(rest?quickPackWarning:warning);
  text.push(rest?quickPackDisclaimer:quickListDisclaimer);
  text.push(...notes.map(packClean),'');
  if(rest&&report){
    text.push(report.title);
    if(report.status)text.push(report.status);
    text.push(report.info);
    for(const group of report.groups){
      text.push([group.title,group.status,group.reason].filter(Boolean).join(' · '));
      for(const source of group.sources)text.push('  '+packClean(source.text));
    }
    text.push('','Pakbare mangler');
  }
  // The list includes every deck. Surplus always uses the packing balance.
  const balances=new Map(rows.map(row=>[row.key,row]));
  const selected=rest?rows.filter(r=>r.missing):materials;
  if(!selected.length)text.push(rest?quickRestStatus(report):'Intet aktuelt behov.');
  for(const item of selected){
    if(!rest&&item.qty!==item.packingNeed){
      text.push(item.qty+' × '+packClean(item.label));
      continue;
    }
    const r=balances.get(item.key);
    text.push((rest?r.missing:r.need)+' × '+packClean(r.label)+
      ' · Behov '+r.need+' · Pakket '+r.count+' · Mangler '+r.missing);
  }
  const extra=rows.filter(r=>r.extra);
  if(extra.length){
    text.push('','For meget pakket');
    for(const r of extra)text.push(r.extra+' × '+packClean(r.label)+' · Behov '+r.need+' · Pakket '+r.count);
  }
  return text.join('\n');
}

function quickPacking(dialog,materials,notes,decks,warning){
  const lines=materials.filter(line=>line.packingNeed).map(({key,label,packingNeed})=>
    ({key,label,qty:packingNeed}));
  const tools=$('qPackTools'),view=$('qPackView');
  const title=packClean(engine().flowRead()?.input.name)||packClean(engine().active()?.title)||'Lokal kladde';
  const context=$('qListContext').textContent;
  let packed=new Map(engine().quickPackedRead().map(row=>[row.key,row]));
  let mode='all',busy=false,report;
  function card(row){
    const {key,label,need,count,missing,extra}=row;
    const editing=mode==='pack';
    return `<article class="qp-row" data-variant="${esc(key)}">
      <strong>${esc(label)}</strong>
      ${extra?`<small class="qp-extra">${extra} for meget pakket</small>`:''}
      <dl><div><dt>Behov</dt><dd>${need}</dd></div>
        <div><dt>Pakket</dt><dd>${count}</dd></div>
        <div><dt>Mangler</dt><dd>${missing}</dd></div></dl>
      ${editing?`<form>
        <input aria-label="Pakket antal for ${esc(label)}" type="number" inputmode="numeric" min="0" step="1" required value="${count}">
        <button type="submit">Gem antal</button>
        <button type="button" class="primary" data-done ${missing?'':'disabled'}>${missing?'Færdig':'✓ Klar'}</button>
      </form><small role="status"></small>`:''}
    </article>`;
  }
  function surplus(rows){
    const extra=rows.filter(r=>r.extra);
    if(!extra.length)return '';
    return `<section class="qp-surplus"><strong>For meget pakket</strong>
      ${extra.map(r=>`<div>${r.extra} × ${esc(r.label)} · behov ${r.need}</div>`).join('')}</section>`;
  }
  function render(){
    const all=mode==='all',rest=mode==='rest';
    const rows=quickBalances(lines,packed);
    const notice=$('qListNotice');
    notice.classList.toggle('notice',!all||!!warning);
    notice.querySelector('strong').textContent=all?warning:quickPackWarning;
    notice.querySelector('small').textContent=all?quickListDisclaimer:quickPackDisclaimer;
    report=all?null:quickDeckReport(decks,rest);
    showQuickDeckReport(report,rest);
    $('qLines').hidden=$('qHint').hidden=!all;
    view.hidden=all;
    $('qListContext').textContent=all?context:title;
    $('quickTitle').textContent=all?'Materialer':rest?'Restliste':'Pakning';
    tools.innerHTML=`
      <div class="qp-actions">
        ${all?'':'<button data-mode="all">Samlet liste</button>'}
        ${mode==='pack'?'':`<button data-mode="pack" class="primary">${packed.size?'Fortsæt pakning':'Start pakning'}</button>`}
        ${rest?'':'<button data-mode="rest">Restliste</button>'}
      </div>
      <button id="qCopyList">${rest?'Kopiér restliste':'Kopiér samlet liste'}</button>
      <div id="qCopyStatus" role="status"></div>
      <div id="qSurplus">${surplus(rows)}</div>`;
    if(all)return;
    const shown=rest?rows.filter(r=>r.missing):rows;
    view.innerHTML=`<small>${rest?'Mangler på pakkelinjer':'Færdig sætter pakket til behovet. Brug Gem antal til delpakning eller rettelser.'}</small>
      ${shown.map(card).join('')||'<p>'+quickRestStatus(report)+'</p>'}`;
  }
  async function register(article,done){
    if(busy)return;
    const rows=quickBalances(lines,packed);
    const row=rows.find(r=>r.key===article.dataset.variant);
    const qty=done?row.need:article.querySelector('input').valueAsNumber;
    const status=article.querySelector('[role=status]');
    if(!Number.isSafeInteger(qty)||qty<0){
      status.textContent='Angiv et helt antal fra 0.';
      return;
    }
    const next=new Map(packed);
    // Replace the old split counts only on an explicit change of their total.
    if(qty!==row.count){
      if(row.key===quickAnchorKey)for(const key of quickAnchorKeys)next.delete(key);
      if(qty)next.set(row.key,{key:row.key,label:row.label,qty});
      else next.delete(row.key);
    }
    busy=true;
    dialog.inert=true;
    status.textContent='Gemmer …';
    try{
      await window.flowHost.saveQuick(engine().quickRead(),[...next.values()]);
      packed=next;
      $('qCopyStatus').replaceChildren();
      const updated=quickBalances(lines,packed);
      const current=updated.find(r=>r.key===row.key);
      $('qSurplus').innerHTML=surplus(updated);
      if(!current)article.remove();
      else{
        article.insertAdjacentHTML('afterend',card(current));
        article.nextElementSibling.querySelector('[role=status]').textContent='Gemt på enheden';
        article.remove();
      }
    }catch(error){
      status.textContent=error.message;
    }finally{
      dialog.inert=false;
      busy=false;
    }
  }
  view.onsubmit=e=>{
    e.preventDefault();
    register(e.target.closest('article'),false);
  };
  view.onclick=e=>{
    if(e.target.closest('[data-done]'))register(e.target.closest('article'),true);
  };
  tools.onclick=async e=>{
    const button=e.target.closest('button');
    if(!button||busy)return;
    if(button.dataset.mode){
      mode=button.dataset.mode;
      render();
      dialog.scrollTop=0;
    }else if(button.id==='qCopyList'){
      const message=$('qCopyStatus');
      const rest=mode==='rest';
      const rows=quickBalances(lines,packed);
      const text=quickPackText(title,rest,rows,{notes,report,warning,materials});
      try{
        await navigator.clipboard.writeText(text);
        message.textContent='Listen er kopieret.';
      }catch{
        message.innerHTML='<label>Kopiér selv den markerede tekst<textarea rows="6" readonly></textarea></label>';
        const area=message.querySelector('textarea');
        area.value=text;
        area.focus();
        area.select();
      }
    }
  };
  render();
}
