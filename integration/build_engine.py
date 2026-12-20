"""Embed the frozen StilladsSkitse engine and a case-scoped storage adapter in the standalone app."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
def engine_html():
    source = (ROOT / 'baseline/StilladsSkitse-v3.html').read_text(encoding='utf-8')
    def replace_once(old, new):
        nonlocal source
        if source.count(old) != 1:
            raise ValueError(f'Engine entry point changed: {old[:60]}')
        source = source.replace(old,new)
    # Rebrand only presentation strings, leaving the frozen engine and its keys intact.
    for old, new in (
        ('<title>StilladsSkitse – Tegnebord</title>', '<title>Scaffboard – Tegnebord</title>'),
        ('aria-label="StilladsSkitse, tegnebord"', 'aria-label="Scaffboard, tegnebord"'),
        ('<span>Stillads<span class="brand-light">Skitse</span></span>', '<span>Scaffboard</span>'),
        ('StilladsSkitse / ', 'Scaffboard / '),
        ("document.title=p.title+' · StilladsSkitse'", "document.title=p.title+' · Scaffboard'"),
        ("fillText('StilladsSkitse'", "fillText('Scaffboard'"),
        ("||'Stilladsskitse';", "||'Scaffboard';"),
        ("' - StilladsSkitse.html'", "' - Scaffboard.html'"),
        ('Til videre arbejde i StilladsSkitse', 'Til videre arbejde i Scaffboard'),
        ('Vælg en .skitse.json fra StilladsSkitse.', 'Vælg en fagplan i formatet .skitse.json.'),
        # The frozen source also embeds an escaped copy of its portable HTML shell.
        (r'\u003ctitle\u003eStilladsSkitse – Tegnebord', r'\u003ctitle\u003eScaffboard – Tegnebord'),
        (r'aria-label=\"StilladsSkitse, tegnebord\"', r'aria-label=\"Scaffboard, tegnebord\"'),
        (r'\u003cspan\u003eStillads\u003cspan class=\"brand-light\"\u003eSkitse\u003c/span\u003e\u003c/span\u003e',
         r'\u003cspan\u003eScaffboard\u003c/span\u003e'),
    ):
        replace_once(old, new)
    # The iframe's storage is a synchronous case-local facade for the native editor.
    # Persistence is owned by the host's revision-checked IndexedDB transaction.
    replace_once('<script id="sketchCode">', '<script id="sketchCode">\n' +
                 (ROOT / 'integration/engine_storage.js').read_text(encoding='utf-8'))
    replace_once("  const seed=getProject($('sketchSeed')?.textContent);",
                 (ROOT / 'integration/engine_bridge.js').read_text(encoding='utf-8')+"\n  const seed=null;")
    replace_once("}else boot();", "}else { p=M.makeProject('blank','Ny fagplan'); }")
    replace_once("case 'portable':portable();break;", "case 'portable':closeDialog();parent.scaffboard.exportCase();break;")
    replace_once("const loaded=planner.restore(JSON.parse(await file.text()))", "const loaded=validateCaseProject(JSON.parse(await file.text()))")
    replace_once("SketchRelease.watch({portable:true,busy:()=>!!document.querySelector('dialog[open]')||desk.busy()||!!interaction||!!draft||!stored});",
                 "document.getElementById('buildState').textContent='00b112105119';")
    replace_once("  function updateSave(){", "  function updateSave(){\n    if(parent.scaffboard?.status){$('saveState').textContent=parent.scaffboard.status();return;}")
    replace_once(
        "    return '<div class=\"sheet-lead\"><h3>Hele husets mål</h3>",
        """    const commonHeights = '<details class="bp-details"><summary>Fælles højder for huset</summary><p class="bp-help">Angiv en fælles tagfod og eventuelt en fælles kip. Du kan bagefter rette hver side enkeltvis.</p><div class="bp-grid"><label class="bp-field"><span>Tagfod på alle sider (m)</span><input id="commonEave" inputmode="decimal" value="'+esc(fmt(b.sides[0]?.h0))+'"></label><label class="bp-field"><span>Kip på gavlsider (m)</span><input id="commonRidge" inputmode="decimal" value="'+esc(fmt(b.sides.find(s=>s.kind==='gable')?.ridge))+'"></label></div>'+itemBtn('applyheights','Anvend højder','check')+'</details>';
    return commonHeights+'<div class="sheet-lead"><h3>Hele husets mål</h3>""")
    replace_once(
        "      case 'allmeasures':start(d.bid||currentBuilding()?.id,1);break;",
        """      case 'applyheights':{
        const eave=num(query('#commonEave').value), ridgeText=query('#commonRidge').value.trim();
        const ridge=ridgeText?num(ridgeText):null;
        if(!Number.isFinite(eave)||eave<0||eave>100||ridge!==null&&(!Number.isFinite(ridge)||ridge<eave||ridge>100)){
          toast('Angiv en gyldig tagfod og en kip, der ikke ligger under tagfoden.');break;
        }
        rememberDraft();
        for(const side of w.b.sides){
          side.h0=eave;side.h1=eave;
          if(side.kind==='gable'&&ridge!==null)side.ridge=ridge;
        }
        drawWizard();toast('Højderne er indsat. Kontrollér de enkelte sider.');break;
      }
      case 'allmeasures':start(d.bid||currentBuilding()?.id,1);break;""")
    replace_once(
        "    if(g.mode==='select'){\n      if(g.movingMark)",
        """    if(g.mode==='pan'&&!g.moved&&p.view==='plan'){
      const point=asWorld(at);
      let nearest=null;
      for(const building of p.buildings||[]){
        const vertices=BuildingPlan.vertices(building);
        building.sides.forEach((side,i)=>{
          if(!p.runs.some(run=>run.id===side.id))return;
          const a=vertices[i],b=vertices[i+1],dx=b[0]-a[0],dy=b[1]-a[1];
          const t=Math.max(0,Math.min(1,((point[0]-a[0])*dx+(point[1]-a[1])*dy)/(dx*dx+dy*dy)));
          const distance=Math.hypot(point[0]-a[0]-t*dx,point[1]-a[1]-t*dy)*camera.s;
          if(distance<=20&&(!nearest||distance<nearest.distance))nearest={id:side.id,bid:building.id,distance};
        });
      }
      if(nearest){planner.action('facade',nearest);return;}
    }
    if(g.mode==='select'){
      if(g.movingMark)""")
    replace_once(
        "        for(const f of surfaces)polygon(ctx,f.poly,f.hue,'#abb5a8',1);",
        """        for(const f of surfaces)polygon(ctx,f.poly,f.hue,'#abb5a8',1);
        // A rectangular gabled roof is defined by two opposite, matching gable profiles.
        // Other shapes or inconsistent measurements do not define roof planes.
        const sides=b.sides, gables=sides.map((s,i)=>s.kind==='gable'?i:-1).filter(i=>i>=0);
        if(b.shape==='rect'&&sides.length===4&&gables.length===2&&(gables[1]-gables[0])===2){
          const i=gables[0],j=gables[1],a=sides[i],c=sides[j],e=sides[(i+1)%4],f=sides[(j+1)%4];
          const near=(x,y)=>Math.abs(x-y)<.001;
          if(e.kind==='eave'&&f.kind==='eave'&&[a,c,e,f].every(s=>!s.points.length&&!s.overhang)&&
             near(a.ridge,c.ridge)&&near(a.peak+c.peak,100)&&
             near(a.h1,e.h0)&&near(e.h1,c.h0)&&near(c.h1,f.h0)&&near(f.h1,a.h0)){
            const ridge=(index,side)=>{
              const from=vs[index],to=vs[index+1],t=side.peak/100;
              return world(from[0]+(to[0]-from[0])*t,from[1]+(to[1]-from[1])*t,side.ridge);
            };
            const ra=ridge(i,a),rc=ridge(j,c);
            const roofs=[
              [world(...vs[i],a.h0),ra,rc,world(...vs[j+1],c.h1)],
              [ra,world(...vs[i+1],a.h1),world(...vs[j],c.h0),rc]
            ];
            for(const roof of roofs.sort((x,y)=>mid(x[0],x[2])[1]-mid(y[0],y[2])[1]))
              polygon(ctx,roof,'rgba(151,133,117,.66)','#877464',1);
          }
        }""")
    return source
