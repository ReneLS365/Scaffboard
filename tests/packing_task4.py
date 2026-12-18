from runtime import CHROMIUM
import mobile as ui
from mobile import (HISTORY, act, add, cell, check, choose, download, eng, errors, expect, field, fill, generate, layout, loc, ok, ready, review, runs, saved, server, step, sync_playwright, tap, totals, url)
def standalone(content,want,expected,model):
 original=ui.p
 f=ui.browser.new_context(offline=True,has_touch=True,viewport={'width':320,'height':750})
 ui.p=f.new_page()
 ui.p.route('https://empty.test/',lambda r:r.fulfill(body='<!doctype html>',content_type='text/html'))
 ui.p.goto('https://empty.test/')
 blob=ui.p.evaluate("s=>URL.createObjectURL(new Blob([s],{type:'text/html;charset=utf-8'}))",content.decode())
 ui.p.goto(blob);ready(ui.p)
 assert eng('caseEngine.snapshot().projects')==model
 step(2)
 ui.p.evaluate("Object.defineProperty(navigator,'clipboard',{value:undefined,configurable:true})")
 assert check(want,'Hele sagen',pending=1,fallback=True)==expected
 step(1);add(76,1);step(2);totals({**want,76:want[76]+1})
 f.close();ui.p=original

with sync_playwright() as pw:
 ui.browser=pw.chromium.launch(executable_path=CHROMIUM,args=['--no-sandbox'])
 c=ui.browser.new_context(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,permissions=['clipboard-write','clipboard-read'])
 ui.p=c.new_page();ui.p.goto(url);ready(ui.p);step(2)
 check({},'Hele sagen',legacy=False)
 expect(loc('#offlineState')).to_have_text('Klar til offlinebrug')
 step(0);field('job').select_option('facade');fill(name='Anden sag',length=8,depth=6,eave=4,overhang=0)
 step(1);fill(work=4);generate();add(76,123);step(2);saved()
 separate=check({76:123},'Hele sagen',legacy=False)
 other=ui.p.url;tap('[data-action=new]');ui.p.wait_for_url('**/?skitse=*');ui.p.wait_for_function('!document.body.inert && !!window.flowHost');main=ui.p.url
 ok('Empty case, actual Chromium clipboard and separate 123-piece case')
 field('job').select_option('other');fill(name='Torvet 10',length=8,depth=8,eave=4,overhang=0)
 step(1)
 for i in [2,3]:field('selected.'+str(i)).uncheck()
 fill(**{'sides.0.manual':'3;2,5','sides.1.manual':'3;2,5','sides.0.target':'4','sides.1.target':'4'})
 tap('#flowLevelSettings > summary');fill(**{'bosta.sections':'2;2','bosta.target':'4'})
 generate()
 for i,n in [(99,2),(16,3),(75,4)]:add(i,n)
 cell(2,2)
 for i,n in [(98,5),(25,6)]:add(i,n)
 a,b=[r['id'] for r in runs()]
 loc('#assemblyRun').select_option(b);cell(1,1);add(99,1);add(76,8)
 cell(2,2);add(75,2);saved()
 # Import another building, a legacy unplaced extra and a separate free run through
 # the same validated snapshot API that restores drawings. Use live UI rows as seed.
 eng("""()=>{
   const s=caseEngine.snapshot(),project=s.projects[0],annex=structuredClone(project.buildings[0]);
   project.title='Huse';annex.name='Anneks';annex.id=crypto.randomUUID();
   annex.sides.forEach(side=>{side.id=crypto.randomUUID();for(const f of side.manual||[])f.parts={};});
   const rule=structuredClone(project.buildings[0].sides[0].manual[0].parts[0]);
   rule.added=rule.added.filter(a=>a.catalogId==='company-075');rule.added[0].qty=10;
   annex.sides[0].manual[0].parts[0]=rule;
   project.buildings.push(annex);
   project.extras.push({id:'extra-old',name:'Ældre tillæg',spec:'Ikke placeret',qty:90});
   const free=SketchModel.makeProject('straight','Løst');
   free.runs[0].name='Frit fag';free.runs[0].bays[0].parts={0:{removed:{},added:[{...rule.added[0],qty:11}]}};
   s.projects.push(free);caseEngine.loadCase(caseEngine.validateCase(s));caseEngine.flowWrite(s.workflow);
 }""")
 saved();step(2)
 all_parts={99:3,16:3,75:27,98:5,25:6,76:8}
 original=check(all_parts,'Hele sagen')
 assert 'Mål ikke verificeret' in original
 assert [int(x) for x in ui.p.locator('#packScopes b').all_inner_texts()]==[52,20,11,10,0,11]
 assert loc('#packingLegacy li').text_content().endswith('90 × Ældre tillæg · Ikke placeret')
 tap('[data-part-id=company-075] summary')
 origin=ui.p.locator('[data-part-id=company-075] li').all_inner_texts()
 assert origin==['Plan 1 · Huse · Torvet 10 · Side A · fag 1 · niveau 1 · 4 stk.',
                 'Plan 1 · Huse · Torvet 10 · Side B · fag 2 · niveau 2 · 2 stk.',
                 'Plan 1 · Huse · Anneks · Side A · fag 1 · niveau 1 · 10 stk.',
                 'Uden facade · Plan 2 · Løst · Frit fag · fag 1 · niveau 1 · 11 stk.'],origin
 layout()
 for i,(name,want) in enumerate([('Torvet 10 · Side A',{99:2,16:3,75:4,98:5,25:6}),('Torvet 10 · Side B',{99:1,76:8,75:2}),('Anneks · Side A',{75:10}),('Anneks · Side B',{})],1):
  choose(i);check(want,'Plan 1 · Huse · '+name)
 choose(5);check({75:11},'Uden facadetilknytning')
 ok('Two buildings, two plans, four facade lists, four origins for ID 075, 11 unassigned included and 90 unplaced excluded')
 # Switch the native active building by selecting one of its facades.
 for i in [2,0]:
  step(1)
  eng("caseEngine.flowView('front',caseEngine.active().runs["+str(i)+"].id)")
  assert eng('caseEngine.active().selected')==runs()[i]['id']
  step(2);assert check(all_parts,'Hele sagen')==original
 for i in [1,0]:
  step(1);eng('caseEngine.add(caseEngine.snapshot().projects['+str(i)+'])')
  assert eng('caseEngine.active().title')==['Huse','Løst'][i]
  step(2);assert check(all_parts,'Hele sagen')==original
 ok('Active building and plan switched both ways, unchanged case and clipboard totals')
 step(1);loc('#assemblyRun').select_option(a);cell(2,2)
 tap('#assemblyPanel details > summary');act('deleteBay');step(2)
 removed={99:3,16:3,75:27,76:8}
 text=check(removed,'Hele sagen',pending=2)
 assert '5 × Smalt ståldæk 2500 × 190 mm · tidligere' in text and 'fag 2 (2,5 m) · niveau 2' in text
 choose(3);check({75:10},'Plan 1 · Huse · Anneks · Side A',pending=2)
 tap('[data-pack-review]');expect(loc('#assemblyReview')).to_be_in_viewport()
 loc('#assemblyRun').select_option(b);cell(2,2)
 item=next(x for x in review() if x['part']['catalogId']=='company-098')
 tap('[data-review="'+item['id']+'"][data-assembly=place]');step(2)
 restored={**removed,98:5}
 final=check(restored,'Hele sagen',pending=1)
 assert len(review())==1 and review()[0]['part']['catalogId']=='company-025'
 tap('[data-action=undo]');assert check(removed,'Hele sagen',pending=2)==text
 tap('[data-action=redo]');assert check(restored,'Hele sagen',pending=1)==final
 choose(2);check({99:1,76:8,75:2,98:5},'Plan 1 · Huse · Torvet 10 · Side B',pending=1)
 ok('Removed bay, 2 pending outside totals, moved 5 once, undo/redo and per-facade case-wide warning')
 saved();projects=eng('caseEngine.snapshot().projects')
 ui.p.close();c.set_offline(True);ui.p=c.new_page();ui.p.goto(main);ready(ui.p);step(2)
 assert check(restored,'Hele sagen',pending=1)==final
 assert eng('caseEngine.snapshot().projects')==projects
 ui.p.evaluate("""Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:()=>Promise.reject(new Error('blocked'))}})""")
 assert check(restored,'Hele sagen',pending=1,fallback=True)==final
 standalone(download(),restored,final,projects)
 ui.p.goto(other);ready(ui.p);step(2);assert check({76:123},'Hele sagen',legacy=False)==separate
 ui.p.goto(main);ready(ui.p);step(2);assert check(restored,'Hele sagen',pending=1)==final
 ok('Offline reopening, clipboard, blocked and unavailable fallback, isolated second case, editable standalone Blob')
 c.close()
 if HISTORY:
  c=ui.browser.new_context(service_workers='block',has_touch=True,viewport={'width':320,'height':780},permissions=['clipboard-write','clipboard-read'])
  ui.p=c.new_page();old=(HISTORY/'6/index.html').read_bytes()
  ui.p.route(url,lambda r:r.fulfill(body=old,content_type='text/html'));ui.p.goto(url);ready(ui.p)
  fill(length=12,depth=8,eave=4,overhang=0,ridge=6);step(1);tap('[data-scenario=roof]');generate();add(74,7);saved()
  ui.p.unroute(url);ui.p.reload();ready(ui.p);step(1);add(75,2);add(76,3)
  assert not ui.p.locator('#assemblyPart option[value=company-074]').count()
  step(2);legacy=check({74:7,75:2,76:3},'Hele sagen',legacy=False)
  assert '7 × Bøjleanker (udgået)' in legacy
  ok('Legacy registered anchor ID preserved as retired and separate from both pipe anchors')
 assert not errors,errors
 ui.browser.close()
server.shutdown()
