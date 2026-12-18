"""Run base then verify with arguments MODE TEMP_DIR NEW_DIR OLD_DIR."""
from pathlib import Path
import sys
D=Path(sys.argv[2]).resolve()
mode=sys.argv[1]
sys.argv=['test',sys.argv[3],'14','15',sys.argv[4]]
exec(Path(__file__).with_name('update_5b.py').read_text().split('with sync_playwright() as pw:')[0])
def lists():
 step(2)
 results=[]
 for tab in p.locator('[data-pack-scope]').all():
  tab.tap();tap('[data-pack-copy]');expect(loc('#packFeedback')).to_have_text('Pakkelisten er kopieret.')
  results.append(p.evaluate('navigator.clipboard.readText()'))
 loc('[data-pack-scope]').tap()
 return results
with sync_playwright() as pw:
 server=serve(old if mode=='base' else APP,0 if mode=='base' else int((D/'port').read_text()))
 url=f'http://127.0.0.1:{server.server_port}/'
 c=pw.chromium.launch_persistent_context(str(D/'profile'),executable_path='/usr/bin/chromium',args=['--no-sandbox'],has_touch=True,is_mobile=True,viewport={'width':390,'height':820},permissions=['clipboard-write','clipboard-read'])
 if mode=='base':
  opening(url,14)
  field('job').select_option('facade');fill(name='Test C1',length=12,depth=8,eave=4,overhang=0)
  step(1);fill(work=4);tap('#flowLevelSettings > summary');fill(**{'bosta.sections':'2;2','bosta.target':'4'})
  generate();cell(1,1);add(75,3);add(76,2);cell(2,2);add(76,4);cell(3,1);add(75,7);tap('#assemblyPanel details > summary');act('deleteBay')
  loc('#assemblyRun').select_option(index=1);cell(1,2);add(75,6)
  photo('green');qty({75:9,76:6});assert len(review())==1
  data=snapshot();assert len(data[1])==1
  texts=lists();assert '15 stk.' in texts[0] and '9 stk.' in texts[1] and '6 stk.' in texts[2]
  (D/'port').write_text(str(server.server_port));(D/'base.json').write_text(json.dumps([data,texts]));(D/'base.html').write_bytes(download())
  print('PASS baseline',len(texts),len(review()),len(data[1]))
 else:
  base,texts=json.loads((D/'base.json').read_text())
  p=c.new_page();p.on('pageerror',lambda e:print('PAGE',e))
  p.goto(url)
  expect(loc('meta[name=skitsebraet-shell]')).to_have_attribute('content','skitsebraet-flow-15',timeout=40000)
  p.wait_for_function("!!window.flowHost&&!document.body.inert && document.querySelector('[name=skitsebraet-shell]').content==='skitsebraet-flow-15'",timeout=60000)
  ready(p);check(15);qty({75:9,76:6})
  assert list(snapshot())==base
  assert lists()==texts
  print('PASS same address including 5 texts')
  p.close();server.shutdown();server.server_close();c.set_offline(True)
  opening(url,15);qty({75:9,76:6});assert list(snapshot())==base and lists()==texts
  print('PASS offline')
  (D/'upgraded.html').write_bytes(download())
  step(1);loc('#assemblyRun').select_option(index=0);cell(1,1)
  oldrows=runs()[0]['bays'][0]['parts']['0']['added']
  assert all('profileRevision' not in row for row in oldrows)
  act('edit');loc('#assemblyQty').fill('4');act('add');saved()
  rows=runs()[0]['bays'][0]['parts']['0']['added']
  assert rows[0]['profileRevision'].startswith('sha256:') and rows[1:]==oldrows[1:]
  assert snapshot()[1]==base[1] and review()==base[0][-1]
  qty({75:10,76:6})
  print('PASS edit only one row, photo and pending unchanged')
 c.close()
 if mode=='verify':
  browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  for filename in ['base.html','upgraded.html']:
   content=(D/filename).read_bytes()
   expected=base[0]
   for edit in [True,False]:
    context=browser.new_context(offline=True,has_touch=True,viewport={'width':390,'height':820})
    p=context.new_page()
    p.route('https://empty.test/',lambda r:r.fulfill(body='<!doctype html>',content_type='text/html'))
    p.goto('https://empty.test/')
    p.goto(p.evaluate("s=>URL.createObjectURL(new Blob([s],{type:'text/html;charset=utf-8'}))",content.decode()))
    ready(p);qty({75:9 if edit else 10,76:6})
    assert record()==expected
    assert list(snapshot()[1].values())==list(base[1].values())
    if edit:
     step(1);loc('#assemblyRun').select_option(index=0);cell(1,1)
     act('edit');loc('#assemblyQty').fill('4');act('add');qty({75:10,76:6})
     expected=record();content=download()
    context.close()
   print('PASS offline HTML edit and re-export',filename)
  assert not errors,errors
  browser.close()
