"""Building-first copy: complete mobile case, stale proposals, isolation and offline restore."""
import sys,tempfile,threading,functools,json
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
test_root=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(test_root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'+('' if len(sys.argv)>1 else 'app-flow/')
results=[]
def ok(s):results.append(s);print('PASS',s)
def fill(p,k,v):p.locator(f'[data-field="{k}"]').fill(v)
def click(p,s):p.locator(s).first.click()
def ready(p):p.wait_for_function('!document.body.inert && !!window.flowHost');expect(p.locator('#flowRoot')).to_be_visible()
def step(p,n):click(p,f'[data-step="{n}"]')
def saved(p):expect(p.locator('#draftMessage')).to_have_text('Gemt på enheden')
def state(p):return p.frames[1].evaluate('caseEngine.flowRead()')
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
 ctx=browser.new_context(viewport={'width':390,'height':844},has_touch=True)
 p=ctx.new_page();errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.goto(url);ready(p)
 expect(p.locator('#flowRoot h1')).to_have_text('Tilføj bygning')
 for k,v in {'name':'Sag A','length':'12','depth':'8','eave':'3,20','ridge':'5,20','overhang':'0'}.items():fill(p,k,v)
 expect(p.locator('#flowSlopes')).not_to_contain_text('°')
 p.locator('[data-field=centered]').check()
 expect(p.locator('#flowSlopes')).to_contain_text('26,565° / 26,565°')
 expect(p.locator('#flowSlopes')).to_contain_text('løb 4 / 4 m')
 step(p,1);click(p,'[data-action=generate]');assert state(p)['proposal'];saved(p)
 for v in ['plan','front','iso']:
  click(p,f'[data-view={v}]');expect(p.locator('#scaffoldDialog')).to_be_visible()
  assert p.frames[1].evaluate('caseEngine.active().view')==v
  expect(p.frames[1].locator('.board-head')).not_to_be_visible()
  expect(p.frames[1].locator('#drawing')).to_be_visible()
  click(p,'#backToDrawing')
 step(p,2);expect(p.locator('#flowRoot')).to_contain_text('Fag pr. længde');expect(p.locator('#flowRoot')).to_contain_text('Dæklag afventer')
 ok('12 × 8 m, 26.6°, proposal, three shared views and qualified packing')
 step(p,0);fill(p,'length','13');step(p,2);expect(p.locator('#flowRoot')).to_contain_text('afventer ny beregning')
 step(p,1);click(p,'[data-action=generate]');assert json.loads(state(p)['proposal']['building'])['sides'][0]['length']==13
 click(p,'#flowRoot summary');fill(p,'settings.jmin','15');fill(p,'settings.jmax','80');click(p,'[data-action=generate]');saved(p)
 assert all(not r.get('stack',{}).get('error') for r in p.frames[1].evaluate('caseEngine.active().runs'))
 click(p,'#flowRoot summary');p.locator('#profileName').fill('Testmateriel');click(p,'[data-action=saveProfile]');click(p,'[data-action=generate]');saved(p)
 ok('Edited dimension invalidates all results; recalculation and reusable profile')
 for width in [320,360,390,430]:
  p.set_viewport_size({'width':width,'height':844})
  for n in range(3):
   step(p,n);assert p.locator('#flowRoot').evaluate('(e)=>e.scrollWidth<=e.clientWidth'),(width,n)
 ok('No horizontal scrolling at 320, 360, 390 and 430 px')
 saved(p);expected=state(p)
 expect(p.locator('#offlineState')).to_have_text('Klar til offlinebrug')
 p.close();ctx.set_offline(True);p=ctx.new_page();p.goto(url);ready(p);assert state(p)==expected
 ok('Closed all tabs; first reopening offline retains the complete case')
 ctx.set_offline(False);click(p,'[data-action=new]');p.wait_for_url('**/?skitse=*');ready(p)
 for k,v in {'name':'Sag B','length':'10','depth':'6','eave':'3','ridge':'4','overhang':'0'}.items():fill(p,k,v)
 p.locator('[data-field=centered]').check()
 step(p,1);click(p,'[data-action=generate]');saved(p);b_url=p.url;b_data=state(p)
 p.goto(url);ready(p);assert state(p)==expected
 step(p,0);fill(p,'length','14');saved(p);p.goto(b_url);ready(p);assert state(p)==b_data
 ok('Two cases retain their own dimensions and proposal')
 step(p,0);p.locator('[data-field=centered]').uncheck();fill(p,'ridgePosition','2');expect(p.locator('#flowSlopes')).to_contain_text('26,565° / 14,036°')
 click(p,'button[data-side="2"]');fill(p,'sides.2.eave','2,5');expect(p.locator('#flowSlopes')).to_contain_text('20,556°');step(p,1);click(p,'[data-action=generate]');saved(p)
 ok('Offset ridge and unequal eaves produce separate roof angles')
 step(p,0);p.locator('[data-field=job]').select_option('other');step(p,1);click(p,'[data-action=generate]');assert p.locator('#flowError').inner_text()
 for i in range(4):fill(p,f'sides.{i}.manual','3; 3');fill(p,f'sides.{i}.target','3')
 click(p,'[data-action=generate]');assert not p.locator('#flowError').inner_text(),p.locator('#flowError').inner_text()
 ok('Special scaffolding requires explicit manual bays and deck heights')
 step(p,2)
 with p.expect_download() as download:click(p,'[data-action=export]')
 with tempfile.TemporaryDirectory() as tmp:
  path=Path(tmp)/'case.html';download.value.save_as(path)
  fresh=browser.new_context();fresh.set_offline(True);fp=fresh.new_page();fp.route('http://portable.test/',lambda route:route.fulfill(body=path.read_text(),content_type='text/html'))
  fp.goto('http://portable.test/');ready(fp);assert state(fp)['input']['name']=='Sag B';step(fp,2);expect(fp.locator('#flowRoot')).to_contain_text('Fag pr. længde');fresh.close()
 ok('Editable HTML opens in fresh offline browser without runtime dependencies')
 # Extend only after the complete rectangular case passed above.
 step(p,0);p.locator('[data-field=job]').select_option('roof');p.locator('[data-field=shape]').select_option('l')
 fill(p,'length','12');fill(p,'depth','8');fill(p,'notchWidth','4');fill(p,'notchDepth','3')
 for i in range(6):
  click(p,f'button[data-side="{i}"]');p.locator(f'[data-field="sides.{i}.kind"]').select_option('gable' if i in [2,5] else 'eave')
  if i in [2,5]:fill(p,f'sides.{i}.peakAt','2' if i==2 else '4')
 step(p,0);p.locator('[data-field=job]').select_option('roof');step(p,1);click(p,'[data-action=generate]')
 assert not p.locator('#flowError').inner_text(),p.locator('#flowError').inner_text();assert len(p.frames[1].evaluate('caseEngine.active().runs'))==6
 click(p,'#flowRoot summary');fill(p,'sides.0.ground','0,20');click(p,'[data-action=generate]');saved(p)
 assert p.frames[1].evaluate('caseEngine.active().runs.map(r=>r.plan.base)')==[.2,0,0,0,0,0]
 step(p,2);click(p,'#packGeometry > summary');expect(p.locator('#packGeometry')).to_contain_text('skotrender')
 expect(p.locator('#packGeometry [data-view=iso]')).to_be_visible()
 ok('L-house has six measured sides; explicit gable placement and individual terrain')
 click(p,'[data-view=iso]');canvas=p.frames[1].locator('#drawing');box=canvas.bounding_box();x=box['x']+box['width']/2;y=box['y']+box['height']/2
 before=p.frames[1].evaluate('caseEngine.active().orbit');p.mouse.move(x,y);p.mouse.down();p.mouse.move(x+50,y+30,steps=6);p.mouse.up()
 assert p.frames[1].evaluate('caseEngine.active().orbit')!=before
 client=ctx.new_cdp_session(p);before=p.frames[1].evaluate('caseEngine.active().orbit')
 client.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]})
 client.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x-40,'y':y+10}]})
 client.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
 assert p.frames[1].evaluate('caseEngine.active().orbit')!=before
 click(p,'#backToDrawing');step(p,0);fill(p,'length','15');click(p,'[data-action=undo]');expect(p.locator('[data-field=length]')).to_have_value('12');click(p,'[data-action=redo]');expect(p.locator('[data-field=length]')).to_have_value('15');saved(p)
 click(p,'[data-action=cases]');expect(p.locator('#flowRoot')).to_contain_text('Sag A');expect(p.locator('#flowRoot')).to_contain_text('Sag B');click(p,'[data-step="0"]')
 ok('Mouse and simulated touch orbit, undo/redo, and saved case list')
 # Undo a shape change while the sixth side is selected.
 step(p,0);p.locator('[data-field=shape]').select_option('rect');p.locator('[data-field=shape]').select_option('l');click(p,'button[data-side="5"]');click(p,'[data-action=undo]');expect(p.locator('[data-field=shape]')).to_have_value('rect')
 # Original native project is preserved when a building-first case is added.
 from phase4 import PLAN
 from phase2 import import_file
 click(p,'[data-action=cases]');expect(p.locator('#flowRoot h1')).to_have_text('Dine sager');click(p,'[data-action=files]')
 old={'version':2,'id':'legacy-flow-test','steps':[],'cursor':-1,'scaffold':{'version':1,'active':PLAN['id'],'projects':[PLAN],'drafts':[],'prefs':{}}}
 import_file(p,'legacy.json',json.dumps(old).encode());p.wait_for_url('**/?skitse=legacy-flow-test');ready(p)
 original=p.frames[1].evaluate('caseEngine.active().buildings')
 expect(p.locator('#flowRoot')).to_contain_text('eksisterende fagplan')
 for k,v in {'length':'12','depth':'8','eave':'3,20','ridge':'5,20','overhang':'0'}.items():fill(p,k,v)
 p.locator('[data-field=centered]').check()
 step(p,1);click(p,'[data-action=generate]');assert not p.locator('#flowError').inner_text(),p.locator('#flowError').inner_text()
 assert p.frames[1].evaluate('caseEngine.active().buildings')[:-1]==original
 ok('Legacy project imported and preserved when adding a new building')
 assert not errors,errors
 browser.close()
server.shutdown()
(ROOT/'tests/building-flow-results.json').write_text(json.dumps({'passed':results,'unverified':['Physical Samsung/Chrome','Physical print at 100%','Direct Android file opening']},ensure_ascii=False,indent=2)+'\n')
