"""Case-wide packing regression. Reuse the task 3 mobile UI and server helpers."""
from pathlib import Path
exec(Path(__file__).with_name('stillads_task3.py').read_text().split('with sync_playwright() as pw:')[0])

def choose(index):
 p.locator('[data-pack-scope]').nth(index).tap()
def copy_list(fallback=False):
 tap('[data-pack-copy]')
 if fallback:
  field=loc('#packFallback');expect(field).to_be_visible()
  assert field.evaluate('e=>e.selectionStart===0 && e.selectionEnd===e.value.length')
  return field.input_value()
 expect(loc('#packFeedback')).to_have_text('Pakkelisten er kopieret.')
 return p.evaluate('navigator.clipboard.readText()')
def check(want,scope,*,pending=0,fallback=False,legacy=True):
 totals(want);layout()
 expect(loc('#manualPacking h2')).to_have_text(scope)
 if want:expect(loc('#packTotal')).to_have_text(str(sum(want.values()))+' stk.')
 else:expect(loc('#manualPacking')).to_contain_text('Ingen dele valgt')
 text=copy_list(fallback)
 lines=text.splitlines()
 assert lines[:2]==['Pakkeliste · '+loc('#packOverview h1').inner_text(),scope],text
 if want:assert lines[2]=='I alt '+str(sum(want.values()))+' stk.',text
 else:assert lines[2]=='Ingen dele valgt'
 shown=[row.locator('.part-total').inner_text()+' × '+row.locator('.pack-name').inner_text()+' · '+row.locator('small').first.inner_text() for row in p.locator('#manualPacking tbody tr').all()]
 assert lines[4:4+len(shown)]==shown,(text,shown)
 assert len([l for l in text.split('Til afklaring')[0].split('Ældre tillæg')[0].splitlines() if ' × ' in l])==len(want)
 assert ('Til afklaring · ikke med i totalen' in text)==bool(pending)
 if pending:
  assert 'Gælder hele sagen · '+str(pending)+' valg' in text
  assert p.locator('#assemblyReview li').count()==pending
 if legacy:assert '90 × Ældre tillæg' in text.split('Ældre tillæg uden placering')[1]
 return text

def standalone(content,want,expected,model):
 global p
 original=p
 f=browser.new_context(offline=True,has_touch=True,viewport={'width':320,'height':750})
 p=f.new_page()
 p.route('https://empty.test/',lambda r:r.fulfill(body='<!doctype html>',content_type='text/html'))
 p.goto('https://empty.test/')
 blob=p.evaluate("s=>URL.createObjectURL(new Blob([s],{type:'text/html;charset=utf-8'}))",content.decode())
 p.goto(blob);ready(p)
 assert eng('caseEngine.snapshot().projects')==model
 step(2)
 p.evaluate("Object.defineProperty(navigator,'clipboard',{value:undefined,configurable:true})")
 assert check(want,'Hele sagen',pending=1,fallback=True)==expected
 step(1);add(76,1);step(2);totals({**want,76:want[76]+1})
 f.close();p=original

with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 c=browser.new_context(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,permissions=['clipboard-write','clipboard-read'])
 p=c.new_page();p.goto(url);ready(p);step(2)
 check({},'Hele sagen',legacy=False)
 expect(loc('#offlineState')).to_have_text('Klar til offlinebrug')
 step(0);field('job').select_option('facade');fill(name='Anden sag',length=8,depth=6,eave=4,overhang=0)
 step(1);fill(work=4);generate();add(76,123);step(2);saved()
 separate=check({76:123},'Hele sagen',legacy=False)
 other=p.url;tap('[data-action=new]');p.wait_for_url('**/?skitse=*');p.wait_for_function('!document.body.inert && !!window.flowHost');main=p.url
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
 assert [int(x) for x in p.locator('#packScopes b').all_inner_texts()]==[52,20,11,10,0,11]
 assert loc('#packingLegacy li').text_content().endswith('90 × Ældre tillæg · Ikke placeret')
 tap('[data-part-id=company-075] summary')
 origin=p.locator('[data-part-id=company-075] li').all_inner_texts()
 assert origin==['Plan 1 · Huse · Torvet 10 · Side A · fag 1 · niveau 1 · 4 stk.',
                 'Plan 1 · Huse · Torvet 10 · Side B · fag 2 · niveau 2 · 2 stk.',
                 'Plan 1 · Huse · Anneks · Side A · fag 1 · niveau 1 · 10 stk.',
                 'Uden facade · Plan 2 · Løst · Frit fag · fag 1 · niveau 1 · 11 stk.'],origin
 layout();p.screenshot(path='/tmp/pack4.png')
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
 p.close();c.set_offline(True);p=c.new_page();p.goto(main);ready(p);step(2)
 assert check(restored,'Hele sagen',pending=1)==final
 assert eng('caseEngine.snapshot().projects')==projects
 p.evaluate("""Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:()=>Promise.reject(new Error('blocked'))}})""")
 assert check(restored,'Hele sagen',pending=1,fallback=True)==final
 standalone(download(),restored,final,projects)
 p.goto(other);ready(p);step(2);assert check({76:123},'Hele sagen',legacy=False)==separate
 p.goto(main);ready(p);step(2);assert check(restored,'Hele sagen',pending=1)==final
 ok('Offline reopening, clipboard, blocked and unavailable fallback, isolated second case, editable standalone Blob')
 c.close()
 c=browser.new_context(service_workers='block',has_touch=True,viewport={'width':320,'height':780},permissions=['clipboard-write','clipboard-read'])
 p=c.new_page();old=subprocess.check_output(['git','show','d5ceda4:app-flow/index.html'],cwd=ROOT)
 p.route(url,lambda r:r.fulfill(body=old,content_type='text/html'));p.goto(url);ready(p)
 fill(length=12,depth=8,eave=4,overhang=0,ridge=6);step(1);tap('[data-scenario=roof]');generate();add(74,7);saved()
 p.unroute(url);p.reload();ready(p);step(1);add(75,2);add(76,3)
 assert not p.locator('#assemblyPart option[value=company-074]').count()
 step(2);legacy=check({74:7,75:2,76:3},'Hele sagen',legacy=False)
 assert '7 × Bøjleanker (udgået)' in legacy
 ok('Legacy registered anchor ID preserved as retired and separate from both pipe anchors')
 assert not errors,errors
 browser.close()
server.shutdown()
(ROOT/'tests/packing-task4-results.json').write_text(json.dumps(dict(passed=checks,whole=all_parts,afterRemoval=removed,afterPlacement=restored,otherCase={76:123},origins075=origin,errors=errors),indent=2,ensure_ascii=False)+'\n')
