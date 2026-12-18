"""Release checks through the mobile UI, persisted bay model and standalone offline HTML."""
from pathlib import Path
import functools,threading,tempfile,json,sys
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
APP=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT/'app-flow'
class Q(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
s=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=str(APP)));threading.Thread(target=s.serve_forever,daemon=True).start()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);c=b.new_context(viewport={'width':390,'height':844},has_touch=True);p=c.new_page();errs=[];p.on('pageerror',lambda e:errs.append(str(e)));url=f'http://127.0.0.1:{s.server_port}/';p.goto(url);p.wait_for_function('!document.body.inert')
 def step(n):p.locator(f'[data-step="{n}"]').first.click()
 def fill(k,v):p.locator(f'[data-field="{k}"]').fill(v)
 def no_error():assert not p.locator('#flowError').inner_text(),p.locator('#flowError').inner_text()
 def model():return p.frames[1].evaluate('caseEngine.active()')
 p.locator('[data-field=job]').select_option('other')
 for k,v in {'name':'Syv fag','length':'13','depth':'8','eave':'4,1','overhang':'0'}.items():fill(k,v)
 step(1)
 for i in [1,2,3]:p.locator(f'[data-field="selected.{i}"]').uncheck()
 # Updating step presents the selected special side's manual inputs.
 step(0);step(1)
 fill('sides.0.manual','3;2,5;2;1,5;1,25;1;0,7');fill('sides.0.target','4')
 p.locator('#flowLevelSettings > summary').tap();p.locator('[data-scenario=roof]').click();fill('bosta.sections','2;2');fill('bosta.target','4,1')
 p.locator('[data-action=generate]').click();no_error()
 assert model()['buildings'][0]['bosta']['target']==4.1
 r=model()['runs'][0];assert [x['length'] for x in r['bays']]==[3,2.5,2,1.5,1.25,1,.7];assert all(x['ys']==[2,4] for x in r['bays'])
 assert p.locator('[data-field="bosta.foot"]').count()==0
 assert p.locator('[data-scenario=height]').count()==0
 assert p.locator('#assemblyPart option').count()==99
 def add(pid,qty='1',console=''):
  p.locator('#assemblyPart').select_option(pid);p.locator('#assemblyQty').fill(qty);p.locator('#partOptions summary').tap();p.locator('#assemblyConsole').fill(console);p.locator('[data-assembly=add]').tap();no_error()
 # Chosen actual pieces, including frame, deck, guard, console, anchor, footboard and edge protection.
 for pid,qty,console in [('company-005','2',''),('company-010','1',''),('company-036','2',''),('company-045','2','350'),('company-075','1',''),('company-046','1',''),('company-051','1','')]:add(pid,qty,console)
 for i,label in [(0,'Diagonaler 203'),(1,'Diagonaler 200'),(2,'Gelænder 250')]:
  p.locator('#assemblyBay').select_option(str(i));p.locator('[data-assembly=brace]').tap();no_error();p.locator('[data-assembly=brace]').tap();no_error()
  rows=model()['runs'][0]['bays'][i]['parts']['0']['added'];assert sum(a['qty'] for a in rows if a['name']==label)==1
 assert any(a['name']=='Kipfingerkobling' for a in rows)
 p.locator('#assemblyBay').select_option('3');p.locator('[data-assembly=brace]').tap();expect(p.locator('#flowError')).to_contain_text('manuelt')
 # Narrow decks can be selected independently on different levels.
 p.locator('#assemblyBay').select_option('1');p.locator('#assemblyLevel').select_option('1');add('company-098','2')
 p.locator('#assemblyBay').select_option('0');p.locator('#assemblyLevel').select_option('1');add('company-099','2')
 p.locator('#assemblyBay').select_option('5');p.locator('#assemblyLevel').select_option('0');p.locator('#assemblyPart').select_option('custom');p.locator('#assemblyName').fill('Prøvevariant · dæk til 1 m');p.locator('#assemblyQty').fill('1');p.locator('#partOptions summary').tap();p.locator('#assemblySlot').select_option('deck');p.locator('[data-assembly=add]').tap();no_error();assert model()['runs'][0]['bays'][5]['parts']['0']['added'][0]['name']=='Prøvevariant · dæk til 1 m'
 # Invalid quantities must not change the saved model; removing a chosen piece updates packing.
 before_invalid=model()['runs'];p.locator('#assemblyQty').fill('0');p.locator('[data-assembly=add]').tap();expect(p.locator('#flowError')).to_contain_text('gyldigt antal');assert model()['runs']==before_invalid
 p.locator('[data-assembly=remove]').first.tap();no_error();assert not model()['runs'][0]['bays'][5]['parts']['0']['added']
 p.locator('#assemblyPart').select_option('custom');p.locator('#assemblyName').fill('Prøvevariant · dæk til 1 m');p.locator('#assemblyQty').fill('1');p.locator('#partOptions summary').tap();p.locator('#assemblySlot').select_option('deck');p.locator('[data-assembly=add]').tap();no_error()
 expected=model()['runs'];expect(p.locator('#draftMessage')).to_have_text('Gemt på enheden')
 # Rendering all three uses the same bay/level data.
 for v in ['plan','front','iso']:
  p.locator(f'[data-view={v}]').first.click();p.wait_for_timeout(150);assert model()['runs']==expected;p.screenshot(path='/tmp/skitsebraet-trial-'+v+'.png');p.locator('#backToDrawing').click()
 for w in [320,390]:
  p.set_viewport_size({'width':w,'height':844});assert p.locator('#flowRoot').evaluate('(e)=>e.scrollWidth<=e.clientWidth')
 step(2)
 for name in ['Diagonaler 203','Diagonaler 200','Gelænder 250','Kipfingerkobling','Rør anker alu','Konsol 35','Smalt ståldæk 2500 × 190 mm','Smalt ståldæk 3000 × 190 mm']:expect(p.locator('#manualPacking')).to_contain_text(name)
 packing=p.locator('#manualPacking').inner_text()
 expect(p.locator('#offlineState')).to_have_text('Klar til offlinebrug');expect(p.locator('#draftMessage')).to_have_text('Gemt på enheden')
 # A second independent case must not acquire parts from the first.
 first_url=p.url;p.locator('[data-action=new]').click();p.wait_for_url('**/?skitse=*');p.wait_for_function('!document.body.inert');fill('name','Urørt sag');expect(p.locator('#draftMessage')).to_have_text('Gemt på enheden');second_url=p.url
 p.goto(first_url);p.wait_for_function('!document.body.inert');assert model()['runs']==expected;step(2);assert p.locator('#manualPacking').inner_text()==packing
 with p.expect_download() as dl:p.locator('[data-action=export]').first.click()
 with tempfile.TemporaryDirectory() as tmp:
  path=Path(tmp)/'case.html';dl.value.save_as(path);f=b.new_context(viewport={'width':390,'height':844});f.set_offline(True);q=f.new_page();q.on('pageerror',lambda e:errs.append(str(e)));q.route('http://portable.test/',lambda r:r.fulfill(body=path.read_text(),content_type='text/html'));q.goto('http://portable.test/');q.wait_for_function('!document.body.inert');q.locator('[data-step="2"]').first.click();assert q.locator('#manualPacking').inner_text()==packing;assert q.frames[1].evaluate('caseEngine.active().runs')==expected;f.close()
 c.set_offline(True);p.close();p=c.new_page();p.on('pageerror',lambda e:errs.append(str(e)));p.goto(first_url);p.wait_for_function('!document.body.inert');assert model()['runs']==expected;step(2);assert p.locator('#manualPacking').inner_text()==packing
 p.goto(second_url);p.wait_for_function('!document.body.inert');expect(p.locator('[data-field=name]')).to_have_value('Urørt sag');assert not model()['runs']
 assert not errs,errs
 print('PASS seven bay lengths, 98 selectable catalogue parts, manual counts, company bracing, narrow decks, three views, 320/390px touch, two isolated cases, offline reopen and standalone offline HTML')
 b.close()
s.shutdown()
(ROOT/'tests/company-assembly-results.json').write_text(json.dumps({'status':'PASS','application':'skitsebraet-flow-12','sevenBayLengths':True,'catalogChoices':98,'companyBracing':True,'partsOnBayAndLevel':True,'manualPacking':True,'views':['Plan','Facade','3D'],'mobileWidths':[320,390],'simulatedTouch':True,'offlineReopen':True,'twoCasesIsolated':True,'offlineHtml':True,'directFileOpening':'unverified: managed Chromium blocks file URLs','physicalSamsung':'unverified'},indent=2)+'\n')
