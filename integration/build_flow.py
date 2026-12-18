"""Build the existing building-flow app. The verified predecessor in app/ stays untouched."""
from pathlib import Path
import sys,re,base64,hashlib,shutil,argparse
sys.path.insert(0,str(Path(__file__).parent))
from build_engine import engine_html
from flow_profile import load_profile, inline
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--profile', type=Path, required=True)
parser.add_argument('--out', type=Path, default=ROOT/'app-flow')
args=parser.parse_args()
profile,documents=load_profile(args.profile)
out=args.out
if profile.get('synthetic') and out.resolve()==(ROOT/'app-flow').resolve():
    parser.error('Testprofil kræver en separat --out')
out.mkdir(parents=True,exist_ok=True)
lookup='const profile='+inline(profile)+';\n'+(ROOT/'integration/flow/catalog.js').read_text()+'\n'
version='skitsebraet-flow-15' if not profile.get('synthetic') else 'skitsebraet-flow-15001'
source=engine_html()
review_validator=next(line for line in (ROOT/'integration/flow/reconcile.js').read_text().splitlines() if line.startswith('function flowReviewValid'))
source=source.replace('<script id="sketchCode">','<script id="sketchCode">'+review_validator+'\n')
# Explicit control chains, not inferred manufacturer rules. Every section is retained.
source=source.replace("      return r;\n    });\n    const polys=runs.map", """      if(b.bosta){
        let elevation=b.base+b.bosta.foot;
        r.controlLevels=b.bosta.sections.map((height,index)=>({index,section:height,elevation:M.round(elevation+=height),...b.bosta.layers[index]}));
        const ys=r.controlLevels.map(l=>l.elevation);
        r.stack={target:ys.at(-1),ys,frames:b.bosta.sections.map(n=>Math.round(n*100)),jack:Math.round(b.bosta.foot*100),socket:b.socket,error:'Til faglig afklaring: effektive Bosta-mål og montagebetingelser er ikke dokumenteret.'};
        for(const [bi,bay] of r.bays.entries()){bay.ys=[...ys];bay.controlLevels=M.copy(r.controlLevels);bay.parts=s.manual?.[bi]?.parts||Object.fromEntries(r.controlLevels.map((l,i)=>[i,{removed:l.deck?{}:{deck:r.decks},added:[]}]));bay.edgeScreen=false;bay.screen=null;}
        r.levels=ys.length;r.plan.top=ys.at(-1);
        r.plan.issues.push(r.stack.error);
      }
      return r;
    });
    const polys=runs.map""")

source=source.replace("!validNum(s.ridge,.1,48)","!(s.ridge==null&&s.kind!=='gable')&&!validNum(s.ridge,.1,48)")
if profile.get('legacyName'):
    key='function add(key,name,spec,count,group) {'
    source=source.replace(key,key+'\n      if(name==='+inline(profile['legacyName'])+')name+=" (udgået)";')
# Unverified control chains never contribute automatic component quantities.
source=source.replace('  function bom(p) {', "  function bom(p) {\n    if(p.buildings?.some(b=>b.bosta))p={...p,runs:p.runs.filter(r=>!r.controlLevels),buildings:p.buildings.filter(b=>!b.bosta)};")
source=source.replace("  function problem(b) {", """  function problem(b) {
    if(b?.flowRoles!=null&&(typeof b.flowRoles!=='object'||Array.isArray(b.flowRoles)||Object.entries(b.flowRoles).some(([k,v])=>!Number.isInteger(+k)||+k<0||+k>=200||!['work','assembly'].includes(v))))return 'Ugyldige niveauroller.';
    if(!flowReviewValid(b))return 'Ugyldige valg til afklaring.';
    if(b?.bosta){const c=b.bosta;if(c.source!==null||c.status!=='Til faglig afklaring'||!Array.isArray(c.sections)||!c.sections.length||c.sections.length>20||c.sections.some(n=>!Number.isFinite(n)||n<=0||n>4)||!Number.isFinite(c.foot)||c.foot<0||c.foot>2||!Number.isFinite(c.target)||Math.abs(c.target)>100||!Array.isArray(c.layers)||c.layers.length!==c.sections.length||c.layers.some(l=>!l||!['work','assembly'].includes(l.role)||['deck','console','edge'].some(k=>typeof l[k]!=='boolean')||['diagonal','consoleWidth','edgeHeight'].some(k=>typeof l[k]!=='string'||l[k].length>200)))return 'Ugyldigt Bosta-kontrolscenarie.';}
""")
# Per-side terrain belongs to each generated run, including frame-height calculations.
source=source.replace("function generate(b,system='frame') {", "function generate(building,system='frame') {\n    const b=building;")
source=source.replace("const s=e.s,profilePts=profile(s),start=", "const s=e.s,b={...building,base:e.s.ground??building.base},profilePts=profile(s),start=")

# Keep the highlight in the live drawing, outside the printable project.
source=source.replace('hits=D.render(ctx,w,h,p,camera,{...preferences,', 'hits=D.render(ctx,w,h,p,camera,{flowFocus,...preferences,')
source=source.replace("const part=ScaffoldParts.shown(r,i,level,opts);", """const part=ScaffoldParts.shown(r,i,level,opts);
          if(opts.flowFocus){
            // Safety items have no verified drawing heights. The grid reports manual quantities.
            part.guard=part.toe=part.screen=0;
            part.brace=(f.parts?.[level]?.added||[]).some(a=>a.slot==='brace');
          }""").replace('if(opts.guards!==false&&!front)', 'if(!opts.flowFocus&&opts.guards!==false&&!front)')
# Draw only dimensioned, explicitly requested control details; orange means unverified.
source=source.replace("if(r.plan){PlanDrawing.run(ctx,p,r,q,opts,scale);continue;}", """if(r.plan){PlanDrawing.run(ctx,p,r,q,opts,scale);
        const focus=opts.flowFocus;
        if(focus?.rid===r.id&&r.bays[focus.bi]){
          const a=positions[focus.bi],e=positions[focus.bi+1],y=r.bays[focus.bi].ys[focus.li];
          if(p.view==='plan')poly([q(a,0),q(e,0),q(e,W),q(a,W)],'rgba(7,103,158,.38)','#07679e');
          else line(q(a,0,y),q(e,0,y),'#07679e',5);
          const point=q((a+e)/2,0,y);
          const short=r.name.slice(-1)+(focus.bi+1)+' · N'+(focus.li+1);
          PlanDrawing.tag(ctx,short,[Math.max(36,Math.min(w-36,point[0])),point[1]+11],{size:11,ink:'#fff',fill:'#075b87'});
        }
        r.bays.forEach((bay,bi)=>Object.entries(bay.parts||{}).forEach(([li,rule])=>{
          if(+li>=bay.ys.length||opts.layer!=null&&opts.layer!==+li)return;
          const y=bay.ys[+li],a=positions[bi],e=positions[bi+1],extras=rule.added.filter(x=>x.slot==='extra');
          for(const part of extras){
            if(part.consoleMm){const cw=part.consoleMm/1000;line(q(a,W,y),q(a,W+cw,y),'#bc7627',2);line(q(e,W,y),q(e,W+cw,y),'#bc7627',2);line(q(a,W+cw,y),q(e,W+cw,y),'#bc7627',2);}
          }
        }));
        if(r.controlLevels&&p.view!=='plan'){
          ctx.save();ctx.setLineDash([5,4]);
          for(const l of r.controlLevels){
            if(opts.layer!=null&&opts.layer!==l.index)continue;
            const y=l.elevation,cw=Number(String(l.consoleWidth||'').replace(',','.')),eh=Number(String(l.edgeHeight||'').replace(',','.'));
            if(l.console&&cw>0&&cw<=2){for(const x of positions)line(q(x,W,y),q(x,W+cw,y),'#bc7627',2);line(q(0,W+cw,y),q(L,W+cw,y),'#bc7627',2);}
            if(l.edge&&eh>0&&eh<=3){line(q(0,0,y+eh),q(L,0,y+eh),'#bc7627',2);for(const x of positions)line(q(x,0,y),q(x,0,y+eh),'#bc7627',2);}
            r.bays.forEach((bay,i)=>{const key=r.name.slice(-1)+(i+1);if(String(l.diagonal||'').split(';').map(x=>x.trim()).includes(key))line(q(positions[i],0,l.index?r.controlLevels[l.index-1].elevation:r.plan.base),q(positions[i+1],0,y),'#bc7627',2);});
            PlanDrawing.tag(ctx,(l.role==='assembly'?'Montage':'Arbejde')+' '+M.m(y),q(L,W,y),{size:10,ink:'#925215'});
          }ctx.restore();
        }continue;}""")
source=source.replace('return {version:1,active:s.active,projects,drafts,prefs};','return {version:1,active:s.active,projects,drafts,prefs,workflow:validFlow(s.workflow)};')
source=source.replace('return {version:1, active:p.id, projects, prefs:', 'return {version:1, workflow:structuredClone(flowDraft), active:p.id, projects, prefs:')
source=source.replace('function loadCase(s) {','function loadCase(s) {\n    flowDraft=validFlow(s.workflow);')
source=source.replace('  const seed=null;',lookup+(ROOT/'integration/flow/reconcile.js').read_text()+'\n'+(ROOT/'integration/flow/engine.js').read_text()+'\n'+(ROOT/'integration/flow/copy.js').read_text()+'\n  const seed=null;')
# Use the measured eave reference also for the facade outline, avoiding two roof traces.
source=source.replace('const points=r.plan.profile.map', 'const points=(window.caseEngine?.flowOverlay?.()?.find(m=>m.id===r.id)?.profile||r.plan.profile).map')
source=source.replace('for(const [x,h] of r.plan.profile){','for(const [x,h] of (opts.flowFocus?.gables?.find(m=>m.id===r.id)?.profile||r.plan.profile)){')
draw='    PlanDrawing.wallDetails(ctx,p,screen,opts,scale,w);'
assert source.count(draw)==1
source=source.replace(draw,draw+'\n'+(ROOT/'integration/flow/gable-drawing.js').read_text())
source=source.replace('const dots=visibleRuns(p).flatMap(r=>corners(p,r)).concat(PlanDrawing.bounds(p));', '''const dots=visibleRuns(p).flatMap(r=>corners(p,r)).concat(PlanDrawing.bounds(p));
    if(p.view!=='plan')for(const r of visibleRuns(p)){
      const m=window.caseEngine?.flowOverlay?.()?.find(g=>g.id===r.id);
      if(!m?.profile)continue;
      const add=(x,h,d)=>dots.push(project(p.view,r,x-r.plan.start,d,h,p.orbit,p.pitch));
      m.profile.forEach(([x,y])=>add(x,y+1,m.depth));
      for(const f of m.bays)if(!f.open&&[f.y,f.z].every(Number.isFinite)){add(f.x,f.y,0);add(f.end,f.z,0);}
    }''')
css='body.flow-view .top,body.flow-view .projecthead,body.flow-view .inspector,body.flow-view .metrics,body.flow-view .mobile-nav,body.flow-view .board-head,body.flow-view .board-foot,body.flow-view #workDock,body.flow-view #toolrack,body.flow-view #axis,body.flow-view #planLegend{display:none!important}body.flow-view main{padding:0!important;margin:0!important;max-width:none!important}body.flow-view .workspace{display:block!important}body.flow-view .board{display:block!important;position:fixed;inset:0;margin:0;border:0}body.flow-view #stage{height:100%!important;min-height:0!important}'
source=source.replace('</head>','<style>'+css+'</style></head>')
code=re.search(r'<script id="sketchCode">(.*?)</script>',source,re.S)[1]
digest=base64.b64encode(hashlib.sha256(code.encode()).digest()).decode()
source=re.sub(r"script-src 'sha256-[^']+'",f"script-src 'sha256-{digest}'",source)
html=(ROOT/'app/index.html').read_text()
html=re.sub(r'(<script id="scaffoldSource" type="application/octet-stream">).*?(</script>)',lambda m:m[1]+base64.b64encode(source.encode()).decode()+m[2],html,flags=re.S)
html=html.replace('() => ready && !isImporting', '() => ready && !window.flowMeasureBusy?.() && !isImporting')
html=html.replace('skitsebraet-shell-9',version)
# A height-only keyboard resize must not change the drawing camera behind the flow.
html=html.replace('if (ready && !state.cameraLocked && wasFitted && newLayout) {', '''if (ready && prevW === state.vpW && !document.getElementById('flowRoot').hidden) {
                // Keep both the zoom and the paper origin through keyboard open/close.
            } else if (ready && !state.cameraLocked && wasFitted && newLayout) {''')
html=html.replace('</head>','<style>'+ (ROOT/'integration/flow/style.css').read_text()+'</style></head>')
html=html.replace('<body','<body',1).replace('<button id="caseButton"','<section id="flowRoot" aria-label="Bygning, stillads og pakning"><div class="shell"><h1>Tilføj bygning</h1><p>Åbner sagen…</p></div></section><button id="flowReturn" hidden>Tilbage til bygning og stillads</button>\n<button id="caseButton"',1)
html=html.replace('        start();','''        window.flowHost={paper:()=>({denom:state.scaleDenom}),engine:()=>engine, drawing:()=>{returnToDrawing();}, view:(v,s,focus)=>{openCaseArea();engine.flowView(v,s,focus);}, legacy:()=>{engine.flowLegacy();returnToDrawing();}, export:()=>exportEditable(), files:()=>{returnToDrawing();el('saveBtn').click();}, newCase:async()=>{
            if(pendingWrites||draftFailed)throw new Error('Vent til sagen er gemt, eller hent en sikkerhedskopi.');
            const id=crypto.randomUUID(), db=await openDraftDB(newDraftName(id));
            await initializeDraft(db,{version:2,id,steps:[],cursor:-1,scaffold:null},new Map());db.close();
            location.href=location.pathname+'?skitse='+id;
        }};
        start();''')
html=html.replace('                ready = true;','                ready = true;\n                window.dispatchEvent(new Event("scaffboard-ready"));')
# Install the UI before the asynchronous engine boot completes, with no external runtime.
html=html.replace('<script id="skitseData"', '<script>'+ (ROOT/'integration/flow/ui.js').read_text().replace('/* GABLE */',(ROOT/'integration/flow/gable.js').read_text()).replace('/* PACKING */',(ROOT/'integration/flow/packing.js').read_text()).replace('/* BUILDING */',(ROOT/'integration/flow/building.js').read_text()).replace('/* BOSTA_PANEL */',lookup+'const BOSTA_DOCUMENTS='+inline(documents)+';\n'+(ROOT/'integration/flow/bosta.js').read_text()+'\n'+(ROOT/'integration/flow/placement.js').read_text()+'\n'+(ROOT/'integration/flow/assembly.js').read_text())+'</script>\n<script id="skitseData"',1)
(out/'index.html').write_text(html)
for name in ['sw.js','install.js','manifest.webmanifest','icon-192.png','icon-512.png','icon-512-maskable.png']:
    shutil.copyfile(ROOT/'app'/name,out/name)
p=out/'sw.js';p.write_text(p.read_text().replace('skitsebraet-shell-9',version).replace("key.startsWith('skitsebraet-shell-')","key.startsWith('skitsebraet-flow-')"))

# Recognize this existing app's flow version namespace on subsequent PWA upgrades.
p=out/'install.js'
p.write_text(p.read_text().replace(r'/^skitsebraet-shell-\d+$/',r'/^skitsebraet-(?:shell|flow)-\d+$/').replace('if (workers.controller !== controller) return;', 'if (workers.controller !== controller || version === pageVersion) return;'))

# An older worker serves install.js?v=3 from its cache even during an online upgrade.
for name in ['index.html','sw.js']:
    p=out/name
    body=p.read_text().replace('install.js?v=3','install.js?v=5')
    if name=='sw.js':
        body=body.replace("request.url === new URL('./install.js?v=2', scope).href",
                          "[2,3,4].some(v => request.url === new URL('./install.js?v=' + v, scope).href)")
    p.write_text(body)

p=out/'install.js'
body=p.read_text().replace('let reloadTimer;', 'let reloadTimer, readinessTimer, attempts = 0;')
old='if (!controller || registration.active !== controller) return;'
assert old in body
p.write_text(body.replace(old,'''clearTimeout(readinessTimer);
        if (!controller) return;
        // controllerchange may arrive before the registration reflects the new worker.
        if (registration.active !== controller || controller.state === 'installed') {
            readinessTimer = setTimeout(checkOfflineState, 250);
            return;
        }'''))
# Retry a missed readiness reply, without relaxing the controller and version checks.
body=p.read_text().replace("if (controller.state === 'activated') controller.postMessage({ type: 'offline-readiness' });", """if (controller.state === 'activated') {
            if (++attempts < 6) readinessTimer = setTimeout(checkOfflineState, 1000);
            controller.postMessage({ type: 'offline-readiness' });
        }""").replace("offlineState.textContent = 'Klar til offlinebrug';","""clearTimeout(readinessTimer);
            offlineState.textContent = 'Klar til offlinebrug';""").replace("offlineState.textContent = 'Klargør offlinebrug …';","""attempts = 0;
        offlineState.textContent = 'Klargør offlinebrug …';""")
p.write_text(body)

# Gate both entry points before either can access a draft. The gate and installer
# are absent from portable HTML; its two inline entry points run immediately.
p=out/'index.html'
html=p.read_text().replace('    <script data-pwa src="./install.js?v=5" defer></script>\n', '')
gate=(ROOT/'integration/flow/shell.js').read_text()
guard='if(window.shellReady && !await window.shellReady)return;'
assert html.count("<script>(()=>{'use strict';")==1
html=html.replace("<script>(()=>{'use strict';","<script data-pwa>"+gate+"</script>\n<script>(async()=>{'use strict';"+guard)
host='(function () {\n        // --- KONSTANTER'
assert html.count(host)==1
if profile.get('synthetic'):
    html=html.replace('<title>', '<title>SYNTETISK TEST · ').replace('class="brand">','class="brand">SYNTETISK TEST · ')
p.write_text(html.replace(host,'(async function () {\n        '+guard+'\n        // --- KONSTANTER'))
