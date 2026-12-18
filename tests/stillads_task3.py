from runtime import CHROMIUM
import mobile as ui
from mobile import (HISTORY, act, active, add, cell, download, eng, errors, expect, field, fill, generate, layout, loc, manual, ok, ready, review, runs, saved, server, state, step, sync_playwright, tap, totals, url)
def offline_html(content,want,model,pending,counts):
 original=ui.p
 f=ui.browser.new_context(offline=True,has_touch=True,viewport={'width':320,'height':750})
 ui.p=f.new_page()
 ui.p.route('https://empty.test/',lambda r:r.fulfill(body='<!doctype html>',content_type='text/html'))
 ui.p.goto('https://empty.test/')
 blob=ui.p.evaluate("s=>URL.createObjectURL(new Blob([s],{type:'text/html;charset=utf-8'}))",content.decode())
 ui.p.goto(blob);ready(ui.p)
 assert state()==want and runs()==model and review()==pending
 step(2);totals(counts);step(1)
 add(76,1);step(2);totals({**counts,76:counts.get(76,0)+1})
 f.close();ui.p=original
with sync_playwright() as pw:
 ui.browser=pw.chromium.launch(executable_path=CHROMIUM,args=['--no-sandbox'])
 c=ui.browser.new_context(viewport={'width':320,'height':780},is_mobile=True,has_touch=True)
 ui.p=c.new_page();ui.p.goto(url);ready(ui.p)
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
 step(2);totals(final);saved();model=runs();want=state();original=ui.p.url
 expect(loc('#offlineState')).to_have_text('Klar til offlinebrug')
 tap('[data-action=new]');ui.p.wait_for_url('**/?skitse=*');ready(ui.p);other=ui.p.url
 field('job').select_option('facade');fill(length=8,depth=6,eave=4,overhang=0)
 step(1);fill(work=4);generate();tap('[data-role=assembly]');add(75,22)
 step(2);totals({75:22});saved();second=state()
 ui.p.close();c.set_offline(True);ui.p=c.new_page();ui.p.goto(original);ready(ui.p)
 assert state()==want and runs()==model and review()==pending
 step(2);totals(final);offline_html(download(),want,model,pending,final)
 ui.p.goto(other);ready(ui.p);assert state()==second;step(1);active('A',1,1,'Montageniveau');step(2);totals({75:22})
 ok('Changed length, removed copied bay, four unresolved rows retained exactly once, two isolated offline cases and editable downloaded Blob')
 c.close()
 if HISTORY:
  # Create a genuine retired-anchor case from the last version that could register one.
  c=ui.browser.new_context(service_workers='block',has_touch=True,viewport={'width':320,'height':780})
  ui.p=c.new_page();old=(HISTORY/'6/index.html').read_bytes()
  ui.p.route(url,lambda r:r.fulfill(body=old,content_type='text/html'));ui.p.goto(url);ready(ui.p)
  fill(length=12,depth=8,eave=4,overhang=0,ridge=6);step(1);tap('[data-scenario=roof]');generate();add(74,7);saved()
  ui.p.unroute(url);ui.p.reload();ready(ui.p);step(1);add(75,2);act('copy')
  expect(loc('[data-copy-index="0"]')).to_be_disabled()
  tap('[data-copy-index="1"]');cell(2,2,True);act('confirmCopy')
  assert eng("""()=>{const rid=caseEngine.active().runs[0].id;return caseEngine.flowCopy({rid,bi:0,li:0},[0],[{rid,bi:1,li:0}])[0].changes[0].skip}""")=='Udgået'
  step(2);totals({74:7,75:4});expect(loc('#manualPacking')).to_contain_text('Bøjleanker (udgået)')
  offline_html(download(),state(),runs(),review(),{74:7,75:4})
  ok('Legacy 7 retired anchors preserved, blocked from copying in UI and engine, exact totals in standalone HTML')
  c.close()
  # Migrate actual task-2 rows and exercise the narrow-screen pagers at the same time.
  c=ui.browser.new_context(service_workers='block',has_touch=True,viewport={'width':320,'height':780})
  ui.p=c.new_page();prior=(HISTORY/'8/index.html').read_bytes()
  ui.p.route(url,lambda r:r.fulfill(body=prior,content_type='text/html'));ui.p.goto(url);ready(ui.p)
  field('job').select_option('other');fill(length=14,depth=8,eave=10,overhang=0);step(1)
  for i in [1,2,3]:field('selected.'+str(i)).uncheck()
  fill(**{'sides.0.manual':'3;2,5;2;1,5;1,25;3','sides.0.target':'10','bosta.sections':'2;2;2;2;2','bosta.target':'10'})
  generate()
  deck_counts={16:1,17:2,18:3,19:4,20:5,24:6,25:7,26:8,98:9,99:10}
  for i,ids in enumerate([[16,24,99],[17,25,98],[18,26],[19],[20]]):
   loc('#assemblyBay').select_option(str(i))
   for pid in ids:add(pid,deck_counts[pid])
  step(2);totals(deck_counts);saved();prior_state=state();prior_runs=runs()
  ui.p.unroute(url);ui.p.reload();ready(ui.p)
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
  ok('flow-8 case unchanged, all eight /35 and both narrow decks counted separately, copied to bay 6 level 5 and reopened HTML')
 assert not errors,errors
 ui.browser.close()
server.shutdown()
