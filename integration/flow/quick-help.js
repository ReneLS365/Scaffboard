const quickHelpTopics={
  cases:['Sager og sider',[
    'Vælg Hurtig skitse på forsiden. Tryk Ny sag, eller åbn en gemt sag med Vis sider. Under Sider giver du sagen et navn og vælger Tilføj side for hver lige stilladsside.',
    'Tryk på en side for at redigere den. Kopiér side gemmer en selvstændig kopi og åbner den. Annullér lukker redigeringen, men en allerede gemt kopi bliver i sagen.',
    'Slet side fjerner den valgte side. Brug Fortryd sletning i sideoversigten for at hente den tilbage. Fortryd ændring genskaber den seneste gemte sideredigering, når knappen vises. Slet sag i Dine sager kræver bekræftelse og kan ikke fortrydes.'
  ]],
  purpose:['Formål, mål og fag',[
    'Vælg Tagudskiftning eller Omfugning. Valget giver et startforslag til etagetyperne og bruges i optællingen. Tagudskiftning starter med arbejde på øverste etage, og Omfugning starter med arbejdsetager hele vejen op.',
    'Skriv længde, højde til øverste dæk og antal etager. Et fag er stykket mellem to rammerækker. Tryk Vis fagforslag, vælg en kombination og tryk Redigér i gitteret. Med Vælg fag selv kan du sætte fagene sammen og trykke Brug fag og redigér.',
    'Tillad margen på denne side giver plads til en kortere eller længere fagkombination. Se den faktiske længde før du vælger. Brug Ret mål eller Skift formål for at gå tilbage under oprettelsen.'
  ]],
  levels:['Dækhøjder og etagetyper',[
    'Se højden ved hver etage. Dækkene ligger med 2 m mellemrum. A står for arbejdsetage og M for montagelag. Etagevalget bruges til at tælle dele.',
    'Vælg typen for hver etage, og tryk Lås etager og fortsæt. I gitteret viser et tryk på etagens mærke etagen uden at skifte dens type.',
    'Brug Mere → Redigér etagetyper for at rette typer eller formål. Kontrollér de berørte etager, og lås igen. Annullér kasserer de ventende valg, og Fortryd genskaber typer og formål efter en ændring.'
  ]],
  grid:['Gitter, zoom og flervalg',[
    'Gitteret viser hele siden forfra. Tryk på et felt for at se mulighederne for dets fag og etage. Brug + til små felter og − til at zoome ud igen.',
    'Tryk Markér flere, og tryk eller stryg i de felter, du vil arbejde med. Se antallet og de markerede felter før du vælger en handling. Ryd tømmer markeringen, og Afslut flervalg går tilbage til redigering af ét felt.',
    'Markering og zoom ændrer ikke materialerne. Fjern felter viser, hvilke felter der bliver tomme. Genskab tomme felter åbner almindelige fjernede felter igen, hvor det er muligt. Brug Fortryd efter en anvendt ændring.'
  ]],
  scope:['Områdevalg, diagonal og konsol',[
    'Tryk på et felt. Vælg Hele faget eller Kun feltet for at se det markerede område før valg af diagonal, stige eller konsol. En diagonal er en skrå afstiver. En konsol udvider stilladsets dæk til siden.',
    'For konsoller kan du også vælge Konsol · etage eller Konsol · hele siden. Vælg bredde og tryk Anvend konsolvalg. Vælg Ingen konsol og anvend for at fjerne valget. Se markeringen før du anvender.',
    'Brug Flyt hele faget for at ændre rækkefølgen. Kontrollér før og efter, og vælg Acceptér eller Annullér flyt. Fortryd ruller den seneste redigering tilbage.'
  ]],
  door:['Dør og fast dørmarkering',[
    'Dør i feltet ændrer dækket i det valgte arbejdsfelt. Vælg ét klo-dæk eller fjern hoveddækket uden erstatning. Når der findes konsoldæk og du vælger klo-dæk, kan du vælge om konsoldækket bliver liggende.',
    'Se Før og efter, og anvend eller annullér. Tryk på en eksisterende dør for at redigere eller fjerne den. Læs en eventuel konflikt med en stige eller en uklar tidligere registrering, før du fortsætter. Brug Fortryd efter en anvendt ændring.',
    'Mere → Fast dørmarkering placerer en reference målt fra venstre. Opdatér markering gemmer den på kladden. Tøm feltet og opdatér for at fjerne den. Markeringen ændrer ingen dele.'
  ]],
  gate:['Port og dragere',[
    'Markér de samme sammenhængende fag på hver etage fra bunden med Markér flere. Tryk Lav portåbning. Markér kun bundfelterne, hvis du vil vælge højden i dialogen.',
    'Se bredde, felter og højden til dækket over porten. Vælg 6 eller 8 m aludrager. En port fjerner de viste felter og tæller to dragere. Husk at tilføje ramme ved dragerne. En drager er en bjælke over åbningen.',
    'Huller i markeringen, en port uden dæk over eller konflikter med dør, stige eller andre fjernede felter afvises. Tryk på en gemt port for Redigér port eller Fjern port. Se ændringen før du anvender, eller vælg Annullér. Fortryd genskaber den forrige åbning og optælling.'
  ]],
  ladder:['Stigetrin og stigeopgange',[
    'Tryk på et felt og vælg område, eller brug Markér flere. Med Tilføj stigeopgang ser du de trin, der kan tilføjes, og de felter, der springes over. En markering over flere fag kan give selvstændige opgange. På en arbejdsetage bruges lemdæk og løs stige.',
    'Tryk på et eksisterende trin og vælg Flyt stigetrin. Tryk på det fremhævede målfelt på samme etage. Øvrige trin bliver stående. Brug Slet opgang for at få vist alle trin, der fjernes, eller Slet trin ved en tidligere enkeltregistrering.',
    'Kontrollér forhåndsvisningen og tryk Anvend ændring. Brug Annullér, Annullér flytning eller Fortryd efter behov.'
  ]],
  frame:['Rammerækker og Hejseramme-top',[
    'En rammerække står ved kanten af et fag. Tryk på en indre rammerække i Top-linjen for at slå Hejseramme-top til eller fra. Enderne er særskilte. Et topvalg ændrer topdelen på den valgte række.',
    'Brug Fortryd for at genskabe det foregående valg. Bundramme · række åbner bundrammevalget for rækken.'
  ]],
  foundation:['Bundramme og fødder',[
    'Ved etagelåsen vælger nye sider præcise bundrammer og spindelfødder ud fra fladt underlag i kote 0 og 4 cm trykudligner. Trykudligneren ligger under foden. En afvigelse vises som reference og ændrer ikke første dækhøjde. Gemte valg bevares ved genåbning.',
    'Åbn Bundramme og fødder · Rørankre og tryk Foreslå bundrammer. Angiv fælles jordniveau og tykkelse i cm. Åbn Ret denne række for at angive jord ved hver fod. Se indstik, byggehøjde og fodindstillinger før du anvender præcise forslag.',
    'Vælg ramme manuelt pr. række eller brug Brug på alle rammerækker. I en ny kladde bevares manuelle undtagelser ved ændring af fælles mål. Se en eventuel konflikt. Annullér lukker uden at anvende forslagene, og Fortryd genskaber de foregående valg.'
  ]],
  anchors:['Rørankre',[
    'Tryk på den ønskede etage i gitteret. Åbn Bundramme og fødder · Rørankre. Indtast antallet i Registrerede rørankre på etagen. Tallet er din registrering og giver materialebehov for ankre og tilbehør.',
    'Ret antallet samme sted, eller skriv 0 for at fjerne registreringen. Brug Fortryd for at rulle ændringen tilbage.'
  ]],
  materials:['Overblik, gem og materialeliste',[
    'Vis hele siden giver et overblik over den åbne kladde. Se alle sider i sideoversigten viser de gemte sider. Visningerne ændrer ikke skitsen.',
    'Gem side gemmer kladden og går tilbage til Sider. Materialeliste tæller delene på sagens gemte sider. Tryk på en linje for at se, hvor delene er talt. Kopiér som tekst tager listen med til en anden app.',
    'Kontrollér uafklarede valg i listen. Hurtig skitse registrerer mål og valgte dele. En dokumenteret montageplan kræver særskilt kontrol af den konkrete opstilling, blandt andet underlag, forankring og belastning.'
  ]],
  backup:['Offline, opdatering og HTML-backup',[
    'Åbn appen med internet én gang, og vent på Klar til offlinebrug. Derefter kan du åbne den på samme adresse og arbejde videre med gemte sager på enheden.',
    'Gem siden og tag en HTML-kopi før en opdatering. Behold samme browserprofil og appadresse med samme port. Lad browserdata blive, og vent på at det nye build er klar til offlinebrug.',
    'Fra forsiden vælger du Planlæg ud fra bygningen → Sager → Åbn sag for den sag, du vil kopiere. Gem HTML-kopi henter den redigérbare sag. Ved import vælger du Sager → Importér / eksportér fil → Åbn skitsefil. Vælg HTML-filen for at åbne den som en separat sag. Materialelistens tekstkopi kan bruges til at dele antal.'
  ]]
};

function quickHelpButton(topic){
  const [title]=quickHelpTopics[topic];
  return `<button type="button" class="q-help-icon" data-quick-help="${topic}" aria-label="Hjælp · ${title}">?</button>`;
}

function quickHelpMenu(backup=false){
  return `<button type="button" data-quick-help="all">Sådan bruger du Hurtig skitse</button>${backup?quickHelpButton('backup'):''}`;
}

root.addEventListener('click',event=>{
  const opener=event.target.closest('button[data-quick-help]');
  if(!opener)return;
  // Handle help before the editor, form or preview sees this click.
  event.preventDefault();
  event.stopPropagation();
  const topic=opener.dataset.quickHelp;
  const guide=topic==='all';
  const dialog=document.createElement('dialog');
  dialog.id='quickHelp';
  dialog.setAttribute('aria-labelledby','quickHelpTitle');
  const paragraphs=rows=>rows.map(row=>`<p>${esc(row)}</p>`).join('');
  dialog.innerHTML=`
    <header class="q-help-head">
      <h2 id="quickHelpTitle">${guide?'Sådan bruger du Hurtig skitse':esc(quickHelpTopics[topic][0])}</h2>
      <button type="button" id="qHelpClose">Luk hjælp</button>
    </header>
    <div class="q-help-content">${guide?`
      <p class="q-help-path">Ny sag → Tilføj side → Vælg formål → Indtast mål → Vælg og lås etagetyper → Tegn og ret → Gem side → Materialeliste.</p>
      ${Object.entries(quickHelpTopics).map(([id,[title,rows]])=>`
        <details data-help-topic="${id}">
          <summary>${esc(title)}</summary>
          ${paragraphs(rows)}
        </details>`).join('')}`:
      `<section data-help-topic="${topic}">${paragraphs(quickHelpTopics[topic][1])}</section>`}
    </div>`;
  dialog.addEventListener('close',()=>{
    dialog.remove();
    if(opener.isConnected)opener.focus({preventScroll:true});
  },{once:true});
  dialog.addEventListener('click',event=>event.stopPropagation());
  root.append(dialog);
  dialog.querySelector('#qHelpClose').onclick=()=>dialog.close();
  dialog.showModal();
  dialog.querySelector('#qHelpClose').focus({preventScroll:true});
},true);
