"""Generate Scaffboard from one host template, one engine and an explicit catalog."""
from pathlib import Path
import argparse
import base64
import hashlib
import json
import re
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


def once(text, key, value):
    if text.count(key) != 1:
        raise ValueError(f"Forventede ét indsætningspunkt for {key[:64]!r}, fandt {text.count(key)}")
    return text.replace(key, value, 1)


def component(filename):
    return (ROOT / 'integration/flow' / filename).read_text(encoding="utf-8")


assets = ROOT / 'app'
if out.resolve() in (ROOT, assets, ROOT/'integration', ROOT/'baseline', ROOT/'evidence'):
    parser.error('Vælg en separat outputmappe')

lookup='const profile='+inline(profile)+';\n'+component('catalog.js')+'\n'
source=engine_html()
review_validator=next(line for line in component('reconcile.js').splitlines() if line.startswith('function flowReviewValid'))
source=once(source, '<script id="sketchCode">','<script id="sketchCode">'+review_validator+'\n')
# Explicit control chains, not inferred manufacturer rules. Every section is retained.
source=once(source, "      return r;\n    });\n    const polys=runs.map", """      if(b.bosta){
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

source=once(source, "!validNum(s.ridge,.1,48)","!(s.ridge==null&&s.kind!=='gable')&&!validNum(s.ridge,.1,48)")
if profile.get('legacyName'):
    key='function add(key,name,spec,count,group) {'
    source=once(source, key,key+'\n      if(name==='+inline(profile['legacyName'])+')name+=" (udgået)";')
# Unverified control chains never contribute automatic component quantities.
source=once(source, '  function bom(p) {', "  function bom(p) {\n    if(p.buildings?.some(b=>b.bosta))p={...p,runs:p.runs.filter(r=>!r.controlLevels),buildings:p.buildings.filter(b=>!b.bosta)};")
source=once(source, "  function problem(b) {", """  function problem(b) {
    if(b?.flowRoles!=null&&(typeof b.flowRoles!=='object'||Array.isArray(b.flowRoles)||Object.entries(b.flowRoles).some(([k,v])=>!Number.isInteger(+k)||+k<0||+k>=200||!['work','assembly'].includes(v))))return 'Ugyldige niveauroller.';
    if(!flowReviewValid(b))return 'Ugyldige valg til afklaring.';
    if(b?.bosta){const c=b.bosta;if(c.source!==null||c.status!=='Til faglig afklaring'||!Array.isArray(c.sections)||!c.sections.length||c.sections.length>20||c.sections.some(n=>!Number.isFinite(n)||n<=0||n>4)||!Number.isFinite(c.foot)||c.foot<0||c.foot>2||!Number.isFinite(c.target)||Math.abs(c.target)>100||!Array.isArray(c.layers)||c.layers.length!==c.sections.length||c.layers.some(l=>!l||!['work','assembly'].includes(l.role)||['deck','console','edge'].some(k=>typeof l[k]!=='boolean')||['diagonal','consoleWidth','edgeHeight'].some(k=>typeof l[k]!=='string'||l[k].length>200)))return 'Ugyldigt Bosta-kontrolscenarie.';}
""")
# Per-side terrain belongs to each generated run, including frame-height calculations.
source=once(source, "function generate(b,system='frame') {", "function generate(building,system='frame') {\n    const b=building;")
source=once(source, "const s=e.s,profilePts=profile(s),start=", "const s=e.s,b={...building,base:e.s.ground??building.base},profilePts=profile(s),start=")

# Native camera commands normally persist the project. Preview is transient.
source=once(source, '  function save(){\n    const other=', "  function save(){\n    if(window.caseEngine?.isFlowPreview?.())return;\n    const other=")
source=once(source, "if(g.mode==='pan'&&!g.moved&&p.view==='plan'){", "if(!flowFocus&&g.mode==='pan'&&!g.moved&&p.view==='plan'){")
# Keep the highlight in the live drawing, outside the printable project.
source=once(source, 'hits=D.render(ctx,w,h,p,camera,{...preferences,...desk.drawable(),',
    "hits=D.render(ctx,w,h,p,camera,{flowFocus,...preferences,...desk.drawable(),...(flowFocus?{layer:p.view==='plan'?flowFocus.li:null}:{}),")
source=once(source, "const extras=rule.added.filter(row=>row.slot==='extra').map(row=>row.name);",
    "const extras=rule.added.filter(row=>row.slot==='extra'&&(!opts.flowFocus||!partSymbol(row))).map(row=>row.name);")
source=once(source, "if(f.parts&&Object.keys(f.parts).length)tag(ctx,'•',",
    "if(opts.flowFocus?f.parts?.[opts.flowFocus.li]?.added?.some(a=>!partSymbol(a)):f.parts&&Object.keys(f.parts).length)tag(ctx,'•',")
source=once(source, "const part=ScaffoldParts.shown(r,i,level,opts);", """const part=ScaffoldParts.shown(r,i,level,opts);
          if(opts.flowFocus){
            // Safety items have no verified drawing heights. The grid reports manual quantities.
            part.guard=part.toe=part.screen=0;
            part.brace=false; // Registered diagonals use the live overlay.
          }""")
source=once(source, 'if(opts.guards!==false&&!front)', 'if(!opts.flowFocus&&opts.guards!==false&&!front)')
source=once(source, 'const SketchDrawing = (() => {',
    component('part-symbols.js')+'\n'+component('part-drawing.js')+'\nconst SketchDrawing = (() => {')
# Draw the selection before dimensions, and the registration badges beside the bay.
source=once(source, 'const w=ctx.measureText(str).width+9,h=size+7;',
    'const w=ctx.measureText(str).width+9,h=size+7; reservePartMarkerSpace(ctx,p,w+2,h+2,angle);')
source=once(source, 'rect(-tw/2,-8,tw,16,3,',
    'reservePartMarkerSpace(ctx,center,tw,16,angle);rect(-tw/2,-8,tw,16,3,')
source=once(source, '    const hits={runs:[],marks:[],bays:[]};',
    '    const hits={runs:[],marks:[],bays:[]};const registeredMarkers=[];\n    if(opts.flowFocus)partMarkerObstacles.set(ctx,[]);')
source=once(source, '    ctx.restore();return hits;',
    '    if(registeredMarkers.length)drawPartMarkers(ctx,registeredMarkers,w,h,rect,type);partMarkerObstacles.delete(ctx);ctx.restore();return hits;')
# Draw only dimensioned, explicitly requested control details; orange means unverified.
source=once(source, "if(r.plan){PlanDrawing.run(ctx,p,r,q,opts,scale);continue;}", """if(r.plan){PlanDrawing.run(ctx,p,r,q,opts,scale);
        if(opts.flowFocus){
          const focus=opts.flowFocus,bay=r.bays[focus.bi],y=bay?.ys?.[focus.li];
          if(r.id===focus.rid&&Number.isFinite(y)){
            const a=positions[focus.bi],e=positions[focus.bi+1],lower=bay.ys[focus.li-1]??r.plan.base;
            const outline=p.view==='plan'?[q(a,0,y),q(e,0,y),q(e,W,y),q(a,W,y)]:
              [q(a,0,y),q(e,0,y),q(e,0,lower),q(a,0,lower)];
            poly(outline,'rgba(7,103,158,.08)','#075b87',1.25);
          }
        }else r.bays.forEach((bay,bi)=>Object.entries(bay.parts||{}).forEach(([li,rule])=>{
          if(+li>=bay.ys.length||opts.layer!=null&&opts.layer!==+li)return;
          const y=bay.ys[+li],a=positions[bi],e=positions[bi+1],extras=rule.added.filter(x=>x.slot==='extra');
          for(const part of extras){
            if(part.consoleMm&&(!part.consoleDirection||['in','out'].includes(part.consoleDirection))){
              const out=part.consoleDirection==='out',start=out?0:W,end=start+(out?-1:1)*part.consoleMm/1000;
              line(q(a,start,y),q(a,end,y),'#bc7627',2);line(q(e,start,y),q(e,end,y),'#bc7627',2);
              line(q(a,end,y),q(e,end,y),'#bc7627',2);
            }
          }
        }));
        if(r.controlLevels&&p.view!=='plan'){
          ctx.save();ctx.setLineDash([5,4]);
          const control=(a,b)=>line(a,b,'#bc7627',2,opts.flowFocus?[1,4]:[]);
          for(const l of r.controlLevels){
            if(opts.layer!=null&&opts.layer!==l.index)continue;
            const y=l.elevation,cw=Number(String(l.consoleWidth||'').replace(',','.')),eh=Number(String(l.edgeHeight||'').replace(',','.'));
            if(l.console&&cw>0&&cw<=2){for(const x of positions)control(q(x,W,y),q(x,W+cw,y));control(q(0,W+cw,y),q(L,W+cw,y));}
            if(l.edge&&eh>0&&eh<=3){control(q(0,0,y+eh),q(L,0,y+eh));for(const x of positions)control(q(x,0,y),q(x,0,y+eh));}
            r.bays.forEach((bay,i)=>{const key=r.name.slice(-1)+(i+1);if(String(l.diagonal||'').split(';').map(x=>x.trim()).includes(key))control(q(positions[i],0,l.index?r.controlLevels[l.index-1].elevation:r.plan.base),q(positions[i+1],0,y));});
            PlanDrawing.tag(ctx,(l.role==='assembly'?'Montage':'Arbejde')+' '+M.m(y),q(L,W,y),{size:10,ink:'#925215'});
          }ctx.restore();
        }
        if(opts.flowFocus)drawRegisteredParts(r,q,positions,opts,p.view,line,registeredMarkers);
        continue;}""")
source=once(source, 'return {version:1,active:s.active,projects,drafts,prefs};','return {version:1,active:s.active,projects,drafts,prefs,...(s.quickPacked!=null?{quickPacked:checkedPacked(s.quickPacked)}:{}),...(s.quick!=null?{quick:checkedQuick(s.quick)}:{}),workflow:validFlow(s.workflow)};')
source=once(source, 'return {version:1, active:p.id, projects, prefs:', 'return {version:1, ...(quickPacked.length?{quickPacked:structuredClone(quickPacked)}:{}), ...(quickSide?{quick:structuredClone(quickSide)}:{}), workflow:structuredClone(flowDraft), active:p.id, projects, prefs:')
source=once(source, 'function loadCase(s) {','function loadCase(s) {\n    flowDraft=validFlow(s.workflow);quickSide=checkedQuick(s.quick);quickPacked=checkedPacked(s.quickPacked);')
source=once(source, '  const seed=null;',lookup+component('reconcile.js')+'\n'+component('quick-foundations.js')+'\n'+component('quick-case.js')+'\n'+component('engine.js')+'\n'+component('copy.js')+'\n  const seed=null;')
# Use the measured eave reference also for the facade outline, avoiding two roof traces.
source=once(source, 'const points=r.plan.profile.map', 'const points=(window.caseEngine?.flowOverlay?.()?.find(m=>m.id===r.id)?.profile||r.plan.profile).map')
source=once(source, 'for(const [x,h] of r.plan.profile){','for(const [x,h] of (opts.flowFocus?.gables?.find(m=>m.id===r.id)?.profile||r.plan.profile)){')
draw='    PlanDrawing.wallDetails(ctx,p,screen,opts,scale,w);'
source=once(source, draw,draw+'\n'+component('gable-drawing.js'))
source=once(source, 'const dots=visibleRuns(p).flatMap(r=>corners(p,r)).concat(PlanDrawing.bounds(p));', '''const dots=visibleRuns(p).flatMap(r=>corners(p,r)).concat(PlanDrawing.bounds(p));
    if(p.view!=='plan')for(const r of visibleRuns(p)){
      const m=window.caseEngine?.flowOverlay?.()?.find(g=>g.id===r.id);
      if(!m?.profile)continue;
      const add=(x,h,d)=>dots.push(project(p.view,r,x-r.plan.start,d,h,p.orbit,p.pitch));
      m.profile.forEach(([x,y])=>add(x,y+1,m.depth));
      for(const f of m.bays)if(!f.open&&[f.y,f.z].every(Number.isFinite)){add(f.x,f.y,0);add(f.end,f.z,0);}
    }''')
css='body.flow-view .top,body.flow-view .projecthead,body.flow-view .inspector,body.flow-view .metrics,body.flow-view .mobile-nav,body.flow-view .board-head,body.flow-view .board-foot,body.flow-view #workDock,body.flow-view #toolrack,body.flow-view #axis,body.flow-view #planLegend{display:none!important}body.flow-view main{padding:0!important;margin:0!important;max-width:none!important}body.flow-view .workspace{display:block!important}body.flow-view .board{display:block!important;position:fixed;inset:0;margin:0;border:0}body.flow-view #stage{height:100%!important;min-height:0!important}'
source=once(source, '</head>','<style>'+css+'</style></head>')
code=re.search(r'<script id="sketchCode">(.*?)</script>',source,re.S)[1]
digest=base64.b64encode(hashlib.sha256(code.encode()).digest()).decode()
policy = (f"default-src 'none'; script-src 'sha256-{digest}'; style-src 'unsafe-inline'; "
          "img-src data: blob:; form-action 'none'; base-uri 'none'")
source = once(source, '<head>', f'<head>\n<meta http-equiv="Content-Security-Policy" content="{policy}">')
ui = component('ui.js')
for key, name in [('GABLE', 'gable.js'), ('PACKING', 'packing.js'), ('BUILDING', 'building.js'), ('CASES', 'cases.js'), ('QUICK_HELP', 'quick-help.js'), ('QUICK_SKETCH', 'quick-sketch.js'), ('QUICK_SIDES', 'quick-sides.js'), ('QUICK_OVERVIEW', 'quick-overview.js'), ('QUICK_EDITOR', 'quick-editor.js'), ('QUICK_MATERIALS', 'quick-materials.js')]:
    ui = once(ui, '/* ' + key + ' */', component(name))
panel = lookup + 'const BOSTA_DOCUMENTS=' + inline(documents) + ';\n'
panel += '\n'.join(component(n) for n in ('bosta.js', 'placement.js', 'assembly.js', 'part-symbols.js', 'side-view.js'))
ui = once(ui, '/* BOSTA_PANEL */', panel)
ui = once(ui, "(()=>{'use strict';",
          "(async()=>{'use strict';if(window.shellReady && !await window.shellReady)return;")

html = (assets/'index.template.html').read_text(encoding='utf-8')
if profile.get('synthetic'):
    html = html.replace('<title>', '<title>SYNTETISK TEST · ').replace('class="brand">','class="brand">SYNTETISK TEST · ')
for key, value in {
    'SHELL': component('shell.js'), 'STYLE': component('style.css'),
    'ENGINE': base64.b64encode(source.encode()).decode(), 'UI': ui
}.items():
    html = once(html, '@@' + key + '@@', value)

worker = (assets/'sw.js').read_text(encoding='utf-8')
files = {name: (assets/name).read_bytes() for name in
         ('install.js', 'manifest.webmanifest', 'icon-192.png', 'icon-512.png')}
files['icon-512-maskable.png'] = files['icon-512.png']
# Hash the rendered application before stamping it to avoid a self-reference.
# Decimal digits keep the version readable by already installed workers.
def hashes(contents):
    return {name: hashlib.sha256(contents[name]).hexdigest() for name in sorted(contents)}

canonical = hashes({**files, 'index.html': html.encode(), 'sw.js': worker.encode()})
digest = hashlib.sha256(json.dumps(canonical, sort_keys=True).encode()).digest()
version = 'skitsebraet-flow-' + str(int.from_bytes(digest[:16], 'big'))
files['index.html'] = once(html, '@@VERSION@@', version).encode()
worker = once(worker, '@@VERSION@@', version)
files['sw.js'] = once(worker, '@@HASHES@@', json.dumps(hashes(files))).encode()
out.mkdir(parents=True, exist_ok=True)
for name, data in files.items():
    dest = out / name
    if dest.is_symlink():
        raise ValueError(f'Ugyldig fil i outputmappe: {dest}')
    dest.write_bytes(data)
