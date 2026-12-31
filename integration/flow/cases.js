// The default address is the front page. Existing ?skitse= links and portable
// documents still open the building workflow unless the quick view was chosen.
function frontPage(){
  root.innerHTML=`<main class="shell start-page">
    <h1>Scaffboard</h1>
    <p>Hvordan vil du planlægge?</p>
    <button id="quickCases" aria-label="Hurtig skitse" class="start-choice primary">
      <svg viewBox="0 0 64 48" aria-hidden="true"><path d="M6 43h8m14 0h8m14 0h8M10 43V5m22 38V5m22 38V5M10 9h44M10 23h44M10 37h44M10 37l22-14L10 9"/></svg>
      <strong>Hurtig skitse</strong><span>Åbn en sag eller start en ny. Tegn sider og se materialer.</span>
    </button>
    <button id="planBuilding" aria-label="Planlæg ud fra bygningen" class="start-choice">
      <svg viewBox="0 0 64 48" aria-hidden="true"><path d="M4 23 32 4l28 19M11 19v24h42V19M25 43V27h14v16M32 5v9"/></svg>
      <strong>Planlæg ud fra bygningen</strong><span>Indtast bygningens mål og gå videre til stillads og pakning.</span>
    </button>
    <small id="startStatus"></small><p class="error" role="alert" id="startError"></p>
  </main>`;
  updateStatus();
}

function caseTitle(title,id){
  return title?.trim() || (id?'Sag '+id.slice(0,8):'Lokal kladde');
}

function caseLink(item,quick){
  const search=new URLSearchParams();
  if(item.id)search.set('skitse',item.id);
  if(quick)search.set('vis','skitse');
  else if(!item.id)search.set('vis','bygning');
  return esc(location.pathname+'?'+search);
}

async function listCases(quick=false,notice=''){
  const host=window.flowHost;
  root.innerHTML=`<main class="shell case-list${quick?' quick-cases':''}">
    <header><h1>Dine sager</h1><a class="back-home" href="${esc(location.pathname)}">Forside</a></header>
    <p>${quick?'Hurtig skitse':'Bygning, stillads og pakning'} · Gemt på denne enhed</p>
    <div class="row"><button id="createCase" class="primary">Ny sag</button>
    ${quick?'':'<button data-step="0">Tilbage til sagen</button>'}</div>
    ${quick?'<details class="q-help-menu"><summary>Mere</summary>'+quickHelpMenu(true)+'</details>':''}
    <p class="error" id="caseListError" role="alert">${esc(notice)}</p>
    <div id="caseRows" aria-live="polite">Henter sager …</div>
    <div class="row"><button id="reloadCases">Opdatér oversigt</button>
    ${quick?'':'<button data-action="files">Importér / eksportér fil</button>'}</div>
  </main>`;
  root.scrollTop=0;
  const rows=$('caseRows'),error=$('caseListError');
  $('createCase').onclick=async e=>{
    e.stopPropagation();
    const button=e.currentTarget;
    button.disabled=true;
    try{await host.newCase(quick);}
    catch(err){error.textContent='Sagen kunne ikke oprettes. '+err.message;button.disabled=false;}
  };
  $('reloadCases').onclick=e=>{e.stopPropagation();listCases(quick);};
  try{
    const items=await host.savedCases();
    if(!rows.isConnected)return;
    rows.innerHTML=items.map((item,i)=>`<section class="case-row">
      <a href="${caseLink(item,quick)}"><strong>${esc(caseTitle(item.title,item.id))}</strong>
      <small>${item.sides} ${item.sides===1?'side':'sider'} · ${item.id?'ID '+esc(item.id.slice(0,8)):'Lokal kladde'}</small>
      <span>${quick?'Vis sider':'Åbn sag'} →</span></a>
      <button class="danger" data-delete-case="${i}">Slet sag</button>
    </section>`).join('')||'<p>Ingen gemte sager endnu.</p>';
    rows.onclick=e=>{
      const button=e.target.closest('[data-delete-case]');
      if(!button)return;
      e.stopPropagation();
      const item=items[button.dataset.deleteCase];
      const dialog=document.createElement('dialog');
      dialog.className='delete-case';
      dialog.setAttribute('aria-labelledby','deleteTitle');
      dialog.innerHTML=`<h2 id="deleteTitle">Slet sag?</h2>
        <strong>${esc(caseTitle(item.title,item.id))}</strong>
        <small>${item.id?'ID '+esc(item.id.slice(0,8)):'Lokal kladde'}</small>
        <p>Hele sagen med alle sider, tegninger, fotos og pakkestatus fjernes fra enheden. Det kan ikke fortrydes.</p>
        <div class="row"><button autofocus>Annullér</button><button class="danger" id="confirmDelete">Slet sag</button></div>`;
      dialog.onclose=()=>dialog.remove();
      dialog.onclick=async event=>{
        event.stopPropagation();
        if(!event.target.closest('button'))return;
        if(event.target.id!=='confirmDelete'){dialog.close();return;}
        dialog.inert=true;
        try{
          await host.deleteCase(item);
          dialog.close();
          await listCases(quick);
        }catch(err){
          dialog.close();
          error.textContent='Sagen kunne ikke slettes. '+err.message;
          error.scrollIntoView({block:'center'});
        }
      };
      root.append(dialog);
      dialog.showModal();
    };
  }catch(err){
    rows.textContent='';
    error.textContent='Kunne ikke hente sager. '+err.message;
  }
}

function openStartScreen(){
  switch(window.flowHost.screen){
    case 'home':frontPage();break;
    case 'cases':listCases(true);break;
    case 'missing':listCases(true,'Sagen er slettet eller findes ikke på enheden.');break;
    case 'quick':root.replaceChildren();openQuickSketch(true);break;
    default:render();
  }
}
