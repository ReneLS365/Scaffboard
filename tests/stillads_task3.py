"""Task 3. Exercise the mobile editor, native model and actual offline download."""
from pathlib import Path
import functools, threading, json, sys, subprocess, re
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
APP=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'app-flow'
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a): pass
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(APP)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
checks=[]; errors=[]
def ok(s):
 print('PASS',s,flush=True);checks.append(s)
def ready(p):
 p.set_default_timeout(6000)
 p.set_default_navigation_timeout(30000)
 p.wait_for_function('!document.body.inert && !!window.flowHost')
 p.on('pageerror',lambda e: errors.append(str(e)))
 p.on('dialog',lambda d:d.accept())
def loc(s):return p.locator(s).first
def tap(s):loc(s).tap()
def act(name):
 tap('[data-assembly="'+name+'"]')
 assert not loc('#flowError').inner_text(),loc('#flowError').inner_text()
def step(n):tap(f'[data-step="{n}"]')
def field(k):return loc(f'[data-field="{k}"]')
def fill(**values):
 for k,v in values.items():field(k).fill(str(v))
def eng(s):return p.frames[1].evaluate(s)
def state():return eng('caseEngine.flowRead()')
def runs():return eng('caseEngine.active().runs')
def review():return eng('caseEngine.active().buildings[0].flowReview||[]')
def manual():return [[b.get('parts') for b in r['bays']] for r in runs()]
def add(i,n):
 loc('#assemblyPart').select_option(f'company-{i:03d}');loc('#assemblyQty').fill(str(n));act('add')
def cell(b,l,copy=False):
 action='target' if copy else 'cell'
 tap(f'[data-assembly={action}][data-bay="{b-1}"][data-level="{l-1}"]')
def active(side,b,l,role):
 expect(loc('.assembly-context')).to_contain_text('Side '+side+' · fag '+str(b)+' ·')
 expect(loc('.assembly-context')).to_contain_text('Niveau '+str(l)+' ·')
 expect(loc('.assembly-context')).to_contain_text(role)
 expect(loc('.bay-grid [aria-pressed=true]')).to_have_attribute('aria-label',re.compile(f'Side {side}, fag {b}, niveau {l}, {role}'))
 assert loc('#assemblyBay').input_value()==str(b-1) and loc('#assemblyLevel').input_value()==str(l-1)
def generate():
 tap('[data-action=generate]');assert not loc('#flowError').inner_text(),loc('#flowError').inner_text()
 expect(loc('#assemblyPanel')).to_be_visible()
def totals(want):
 got={int(r.get_attribute('data-part-id').split('-')[1]):int(r.locator('.part-total').inner_text()) for r in p.locator('#manualPacking tbody tr').all()}
 assert got==want,(got,want)
def layout():
 assert loc('#flowRoot').evaluate('e=>e.scrollWidth<=e.clientWidth')
 small=loc('#flowRoot').evaluate("""e=>[...e.querySelectorAll('button,select,input,summary')].filter(x=>x.getClientRects().length).filter(x=>{const r=(x.type==='checkbox'?x.closest('label'):x).getBoundingClientRect();return r.width<44||r.height<44}).map(x=>x.outerHTML.slice(0,100))""")
 assert not small,small
def saved():expect(loc('#draftMessage')).to_have_text('Gemt på enheden')
def download():
 with p.expect_download() as dl:tap('[data-action=export]')
 return dl.value.path().read_bytes()
def offline_html(content,want,model,pending,counts):
 global p
 original=p
 f=browser.new_context(offline=True,has_touch=True,viewport={'width':320,'height':750})
 p=f.new_page()
 p.route('https://empty.test/',lambda r:r.fulfill(body='<!doctype html>',content_type='text/html'))
 p.goto('https://empty.test/')
 blob=p.evaluate("s=>URL.createObjectURL(new Blob([s],{type:'text/html;charset=utf-8'}))",content.decode())
 p.goto(blob);ready(p)
 assert state()==want and runs()==model and review()==pending
 step(2);totals(counts);step(1)
 add(76,1);step(2);totals({**counts,76:counts.get(76,0)+1})
 f.close();p=original
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 c=browser.new_context(viewport={'width':320,'height':780},is_mobile=True,has_touch=True)
 p=c.new_page();p.goto(url);ready(p)
 field('job').select_option('other');fill(name='To facader',length=12,depth=9,eave='4,1',overhang=0)
 step(1);layout()
 for i in [2,3]:field('selected.'+str(i)).uncheck()
 fill(**{'sides.0.manual':'3;3;2,5;3','sides.1.manual':'3;3;2,5','sides.0.target':'4','sides.1.target':'4'})
 tap('#flowLevelSettings > summary');fill(**{'bosta.sections':'2;2','bosta.target':'4'})
 generate();layout()
 rr=runs();a,b=(x['id'] for x in rr)
 assert not any(rule['added'] for side in manual() for bay in side for rule in bay.values())
 tap('[data-role=assembly]');active('A',1,1,'Montageniveau')
 for pid,qty in [(99,2),(16,3),(24,1),(75,4),(31,1),(45,2),(51,1)]:add(pid,qty)
 cell(3,2);active('A',3,2,'Arbejdsniveau')
 for pid,qty in [(98,5),(17,6),(25,7),(76,8)]:add(pid,qty)
 cell(1,1);active('A',1,1,'Montageniveau')
 before=runs()
 start={99:2,16:3,24:1,75:4,31:1,45:2,51:1,98:5,17:6,25:7,76:8}
 step(2);totals(start);layout();step(1)
 ok('320 px touch, two levels, manual parts, no implicit selections, 11 hand-counted variants')
 act('copy');layout();expect(loc('[data-assembly=confirmCopy]')).to_be_disabled()
 for i in [0,1,3,4]:tap(f'[data-copy-index="{i}"]')
 for bi,li in [(2,2),(3,1),(3,2)]:cell(bi,li,True)
 loc('#copyRun').select_option(b);cell(2,1,True);layout()
 text=loc('#copyPreview').inner_text()
 for s in ['Side B · fag 2 · niveau 1','allerede dele','3000 mm','afstivning','Kompatibilitet er uafklaret']:assert s in text,text
 assert 'Konsol 35' not in text and 'Kanthæk' not in text
 assert runs()==before
 act('confirmCopy');after=runs();assert before!=after
 copied={**start,99:6,16:9,75:16,31:3}
 step(2);totals(copied);step(1)
 tap('[data-action=undo]');assert runs()==before,loc('#flowError').inner_text()
 step(2);totals(start);step(1);tap('[data-action=redo]');assert runs()==after,loc('#flowError').inner_text()
 step(2);totals(copied);step(1)
 ok('Multi-target preview, occupied skipped, incompatible deck and brace skipped, anchors copied manually, one undo and redo')
 loc('#assemblyRun').select_option(b);cell(2,1);active('B',2,1,'Montageniveau')
 for v in ['front','plan','iso']:
  tap('[data-view='+v+']')
  expect(loc('#viewLocation')).to_have_text('Side B · fag 2 · niveau 1')
  assert eng('caseEngine.active().selected')==b
  tap('#backToDrawing');active('B',2,1,'Montageniveau')
 tap('[data-view=front]');loc('#flowFacade').select_option(a);tap('#backToDrawing');active('A',1,1,'Montageniveau')
 loc('#assemblyRun').select_option(b);cell(2,1);act('jump');act('jump')
 tap('[aria-label="Ret Rør anker alu"]');loc('#assemblyQty').fill('1');act('add')
 tap('[aria-label="Fjern Diagonaler 203"]')
 assert runs()[0]==after[0]
 edited={**copied,75:13,31:2};step(2);totals(edited);step(1)
 active('B',2,1,'Montageniveau')
 choices=manual()
 for role in ['work','assembly']:
  tap('[data-role='+role+']');assert manual()==choices and not review()
  assert all(r['controlLevels'][0]['role']==role for r in runs())
 for job in ['roof','facade','other']:
  step(0);field('job').select_option(job)
  if job=='roof':fill(ridge=6);field('centered').check()
  step(1)
  if job=='facade':fill(work=4)
  generate();assert manual()==choices and not review(),(job,review())
  step(2);totals(edited)
 ok('Independent edit and removal, active placement in Plan/Facade/3D, unchanged parts across roles and all three jobs')
 step(0);fill(length=13);step(1);generate();assert manual()==choices
 loc('#assemblyRun').select_option(a);cell(2,2);tap('#assemblyPanel details > summary');act('deleteBay')
 pending=review()
 assert len(pending)==4 and all(x['from']['bay']==2 and x['from']['level']==2 for x in pending)
 assert len({x['id'] for x in pending})==4
 final={**edited,99:4,16:6,75:9,31:1}
 generate();generate();assert review()==pending
 step(2);totals(final);saved();model=runs();want=state();original=p.url
 expect(loc('#offlineState')).to_have_text('Klar til offlinebrug')
 tap('[data-action=new]');p.wait_for_url('**/?skitse=*');ready(p);other=p.url
 field('job').select_option('facade');fill(length=8,depth=6,eave=4,overhang=0)
 step(1);fill(work=4);generate();tap('[data-role=assembly]');add(75,22)
 step(2);totals({75:22});saved();second=state()
 p.close();c.set_offline(True);p=c.new_page();p.goto(original);ready(p)
 assert state()==want and runs()==model and review()==pending
 step(2);totals(final);offline_html(download(),want,model,pending,final)
 p.goto(other);ready(p);assert state()==second;step(1);active('A',1,1,'Montageniveau');step(2);totals({75:22})
 ok('Changed length, removed copied bay, four unresolved rows retained exactly once, two isolated offline cases and editable downloaded Blob')
 c.close()
 # Create a genuine retired-anchor case from the last version that could register one.
 c=browser.new_context(service_workers='block',has_touch=True,viewport={'width':320,'height':780})
 p=c.new_page();old=subprocess.check_output(['git','show','d5ceda4:app-flow/index.html'],cwd=ROOT)
 p.route(url,lambda r:r.fulfill(body=old,content_type='text/html'));p.goto(url);ready(p)
 fill(length=12,depth=8,eave=4,overhang=0,ridge=6);step(1);tap('[data-scenario=roof]');generate();add(74,7);saved()
 p.unroute(url);p.reload();ready(p);step(1);add(75,2);act('copy')
 expect(loc('[data-copy-index="0"]')).to_be_disabled()
 tap('[data-copy-index="1"]');cell(2,2,True);act('confirmCopy')
 assert eng("""()=>{const rid=caseEngine.active().runs[0].id;return caseEngine.flowCopy({rid,bi:0,li:0},[0],[{rid,bi:1,li:0}])[0].changes[0].skip}""")=='Udgået'
 step(2);totals({74:7,75:4});expect(loc('#manualPacking')).to_contain_text('Bøjleanker (udgået)')
 offline_html(download(),state(),runs(),review(),{74:7,75:4})
 ok('Legacy 7 retired anchors preserved, blocked from copying in UI and engine, exact totals in standalone HTML')
 c.close()
 # Migrate actual task-2 rows and exercise the narrow-screen pagers at the same time.
 c=browser.new_context(service_workers='block',has_touch=True,viewport={'width':320,'height':780})
 p=c.new_page();prior=subprocess.check_output(['git','show','c7e9b6a:app-flow/index.html'],cwd=ROOT)
 p.route(url,lambda r:r.fulfill(body=prior,content_type='text/html'));p.goto(url);ready(p)
 field('job').select_option('other');fill(length=14,depth=8,eave=10,overhang=0);step(1)
 for i in [1,2,3]:field('selected.'+str(i)).uncheck()
 fill(**{'sides.0.manual':'3;2,5;2;1,5;1,25;3','sides.0.target':'10','bosta.sections':'2;2;2;2;2','bosta.target':'10'})
 generate()
 deck_counts={16:1,17:2,18:3,19:4,20:5,24:6,25:7,26:8,98:9,99:10}
 for i,ids in enumerate([[16,24,99],[17,25,98],[18,26],[19],[20]]):
  loc('#assemblyBay').select_option(str(i))
  for pid in ids:add(pid,deck_counts[pid])
 step(2);totals(deck_counts);saved();prior_state=state();prior_runs=runs()
 p.unroute(url);p.reload();ready(p)
 assert state()==prior_state and runs()==prior_runs
 step(2);totals(deck_counts);step(1);layout()
 act('copy');tap('[data-copy-index="2"]')
 tap('[data-assembly=copyPage][data-axis=Fag][data-at="4"]')
 tap('[data-assembly=copyPage][data-axis=Niveau][data-at="4"]')
 cell(6,5,True);layout();act('confirmCopy')
 tap('[data-assembly=page][data-axis=Fag][data-at="4"]')
 tap('[data-assembly=page][data-axis=Niveau][data-at="4"]')
 cell(6,5);active('A',6,5,'Arbejdsniveau')
 step(2);deck_counts[99]=20;totals(deck_counts)
 offline_html(download(),state(),runs(),review(),deck_counts)
 ok('c7e9b6a case unchanged, all eight /35 and both narrow decks counted separately, copied to bay 6 level 5 and reopened HTML')
 assert not errors,errors
 browser.close()
server.shutdown()
(ROOT/'tests/stillads-task3-results.json').write_text(json.dumps(dict(passed=checks,start=start,copied=copied,edited=edited,afterRemoval=final,deckVariants=deck_counts,errors=errors),indent=2,ensure_ascii=False)+'\n')
