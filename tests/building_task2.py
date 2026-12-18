"""Acceptance checks on an unpacked PWA, including old workflow HTML in an offline Blob."""
import functools,json,sys,tempfile,threading,subprocess
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
APP=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'app-flow'
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(APP)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
results=[];errors=[]
def ok(label):results.append(label);print('PASS',label,flush=True)
def ready(p):
 p.wait_for_function('!document.body.inert && !!window.flowHost')
 expect(p.locator('#flowRoot')).to_be_visible()
def field(k):return p.locator(f'[data-field="{k}"]')
def fill(**values):
 for k,v in values.items():field(k).fill(str(v))
def step(i):p.locator(f'[data-step="{i}"]').first.tap()
def engine(js):return p.frames[1].evaluate(js)
def data():return engine('caseEngine.flowRead()')
def building():return engine('caseEngine.active().buildings[0]')
def generate():
 p.locator('[data-action=generate]').tap()
 assert not p.locator('#flowError').inner_text(),p.locator('#flowError').inner_text()
 assert p.locator('#assemblyPanel').count()
def check_views(want,ids=None):
 orig=building();actual=[s['length'] for s in orig['sides']]
 assert actual==want,(actual,want)
 assert [s['id'] for s in orig['sides']]==[r['id'] for r in engine('caseEngine.active().runs')]
 if ids:assert [s['id'] for s in orig['sides']]==ids
 for v in ['plan','front','iso']:
  p.locator(f'[data-view="{v}"]').first.tap()
  assert engine('caseEngine.active().view')==v
  assert building()==orig
  assert [r['plan']['wallLength'] for r in engine('caseEngine.active().runs')]==want
  p.locator('#backToDrawing').tap()
def lengths():return [float(t.split()[1].replace(',','.')) for t in p.locator('#measurePlan [data-side]').all_text_contents()]
def gesture(i,dx,dy,invalid=False,mouse=False):
 handle=p.locator(f'[data-corner="{i}"]');p.locator('#measurePlan').evaluate("e=>e.scrollIntoView({block:'center'})")
 box=handle.bounding_box();x=box['x']+box['width']/2;y=box['y']+box['height']/2
 before=lengths();prior=data()
 if mouse:
  p.mouse.move(x,y);p.mouse.down();p.mouse.move(x+dx,y+dy,steps=4)
 else:
  cd.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]})
  cd.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x+dx,'y':y+dy}]})
 if invalid:
  expect(p.locator('#planError')).to_contain_text('Ikke gemt')
  assert lengths()==before
 else:
  live=lengths()
  assert live[i]!=before[i] and live[i-1]!=before[i-1],(i,live,before)
  w=float(field('length').input_value().replace(',','.'));h=float(field('depth').input_value().replace(',','.'))
  if len(live)==6:
   a=float(field('notchWidth').input_value().replace(',','.'));b=float(field('notchDepth').input_value().replace(',','.'))
   assert live==[w,round(h-b,2),a,b,round(w-a,2),h],live
  else:assert live==[w,h,w,h]
 assert data()==prior
 if mouse:p.mouse.up()
 else:cd.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
 if invalid:assert data()==prior
 else:assert lengths()==live
def export_bytes(page):
 with page.expect_download() as dl:page.locator('[data-action=export]').first.click()
 return dl.value.path().read_bytes()
def offline_html(content,want,edit=True):
 # Start from an empty origin, load only the actual downloaded file bytes via Blob.
 fresh=browser.new_context(offline=True,viewport={'width':360,'height':750})
 q=fresh.new_page();q.on('pageerror',lambda e:errors.append(str(e)))
 q.route('https://empty.test/',lambda r:r.fulfill(body='<!doctype html>',content_type='text/html'))
 q.goto('https://empty.test/')
 blob=q.evaluate("s=>URL.createObjectURL(new Blob([s],{type:'text/html;charset=utf-8'}))",content.decode())
 q.goto(blob);ready(q)
 assert q.frames[1].evaluate('caseEngine.flowRead()')==want
 if edit:
  q.locator('[data-field=length]').fill('14')
  assert q.frames[1].evaluate('caseEngine.flowRead().input.length')=='14'
 fresh.close()
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 c=browser.new_context(viewport={'width':360,'height':800},has_touch=True,is_mobile=True)
 p=c.new_page();p.set_default_timeout(10000);p.on('pageerror',lambda e:errors.append(str(e)))
 p.goto(url);ready(p);cd=c.new_cdp_session(p)
 fill(length=12,depth=8,eave='3,20',ridge='5,20',overhang='0,45')
 slopes=p.locator('#flowSlopes')
 assert not field('centered').is_checked()
 expect(slopes).not_to_contain_text('°');expect(slopes).to_contain_text('kip')
 fill(ridgePosition=4);expect(slopes).not_to_contain_text('°');expect(slopes).to_contain_text('løb')
 field('runReference').select_option('wall')
 expect(slopes).to_contain_text('26,565° / 26,565°');expect(slopes).to_contain_text('Stigning 2 / 2 m · løb 4 / 4 m')
 assert lengths()==[12,8,12,8] and p.locator('#roofOutline').count()==1
 field('runReference').select_option('edge');expect(slopes).to_contain_text('løb 4,45 / 4,45 m')
 field('runReference').select_option('wall');fill(ridge='');expect(slopes).not_to_contain_text('°')
 fill(ridge='5,20');p.locator('#buildingOptions summary').click();field('settings.base').fill('0,50')
 step(1);generate();b=building()
 assert b['sides'][1]['h0']==3.7 and b['sides'][1]['ridge']==5.7 and b['sides'][1]['overhang']==.45
 ok('Explicit ridge, rise 2 m, run 4 m, 26.565°, separate overhang and shared datum. Ambiguity suppresses slope')
 step(0);field('job').select_option('facade');assert field('ridge').count()==0
 before=data();field('length').fill('-2')
 expect(p.locator('#flowMissing')).to_contain_text('0,20');assert data()==before
 field('length').fill('12')
 p.locator('#planSnap').select_option('0.1')
 gesture(2,18,14);want=lengths();assert all(round(v*10)==v*10 for v in want)
 step(1);expect(field('work')).to_be_visible();fill(work=4);generate()
 ids=[s['id'] for s in building()['sides']]
 assert all(s['ridge'] is None for s in building()['sides'])
 check_views(want);step(2);expect(p.locator('#manualPacking')).to_be_visible()
 ok('Touch rectangle, 10 cm snap, first tap to scaffold, facade without ridge, same walls in all three views and packing')
 step(0);gesture(0,14,12,mouse=True);want=lengths()
 p.locator('[data-plan=in]').tap()
 def camera():return p.locator('#measurePlan').evaluate('e=>[e.dataset.origin,e.dataset.scale,e.getScreenCTM().a]')
 cam=camera();field('length').focus()
 for height in [470,800]:
  p.set_viewport_size({'width':360,'height':height});p.wait_for_timeout(160)
  assert camera()==cam,(camera(),cam)
 p.locator('[data-plan=fit]').tap();step(1);generate();check_views(want,ids)
 ok('Mouse drag, stable side IDs, plan zoom and keyboard height simulation 800 → 470 → 800')
 step(0);field('shape').select_option('l');fill(length=12,depth=8,notchWidth=4,notchDepth=3)
 assert lengths()==[12,5,4,3,8,8]
 before=data();fill(notchWidth=12);assert data()==before;expect(p.locator('#flowMissing')).to_contain_text('Indhakket')
 fill(notchWidth=4);gesture(3,78,0,invalid=True,mouse=True)
 for i in [0,1,2,4,5,3]:
  prev=lengths();gesture(i,11,11)
  if i!=3:
   p.locator('[data-action=undo]').tap();assert lengths()==prev,(i,lengths(),prev,p.locator('[data-action=redo]').is_enabled())
 want=lengths();step(1);expect(field('work')).to_be_visible();generate();check_views(want)
 ids=[s['id'] for s in building()['sides']]
 step(0);gesture(3,-12,-12);want=lengths();step(1);generate();check_views(want,ids)
 ok('All six L corners, live wall labels, one-step undo, invalid notch input and drag rejected, retained IDs in all views')
 step(0)
 for width in [320,360,390,430]:
  p.set_viewport_size({'width':width,'height':800});assert p.locator('#flowRoot').evaluate('e=>e.scrollWidth<=e.clientWidth')
 p.locator('#measurePlan').evaluate("e=>e.scrollIntoView({block:'center'})");p.screenshot(path='/tmp/bygg-L.png')
 expected=data();expect(p.locator('#draftMessage')).to_have_text('Gemt på enheden');expect(p.locator('#offlineState')).to_have_text('Klar til offlinebrug')
 p.close();c.set_offline(True);p=c.new_page();p.on('pageerror',lambda e:errors.append(str(e)));p.goto(url);ready(p)
 assert data()==expected and lengths()==want
 offline_html(export_bytes(p),expected)
 ok('320–430 px, offline reopening and editable offline Blob with identical L geometry, workflow and proposal')
 c.close()
 # Refit an automatically sized run after changing the actual wall length.
 c=browser.new_context(viewport={'width':390,'height':844},has_touch=True)
 p=c.new_page();p.on('pageerror',lambda e:errors.append(str(e)));p.goto(url);ready(p)
 field('job').select_option('facade');fill(length=12,depth=8,eave=4,overhang=0)
 step(1);fill(work=4)
 for i in [1,2,3]:field('selected.'+str(i)).uncheck()
 p.locator('#flowLevelSettings > summary').tap();p.locator('[data-scenario=roof]').tap();generate()
 r=engine('caseEngine.active().runs[0]')
 assert len(r['bays'])>=4
 for bi,qty in [(0,2),(len(r['bays'])-1,5)]:
  p.locator('#assemblyBay').select_option(str(bi));p.locator('#assemblyPart').select_option('company-075')
  p.locator('#assemblyQty').fill(str(qty));p.locator('[data-assembly=add]').tap()
 for w in [6,6]:
  step(0);fill(length=w);step(1);generate()
  updated=engine('caseEngine.active().runs[0]')
  assert updated['id']==r['id'] and updated['bays'][0]['parts']['0']['added'][0]['qty']==2
  review=building()['flowReview']
  assert len(review)==1 and review[0]['part']['qty']==5 and review[0]['from']['bay']==len(r['bays'])
  step(2);expect(p.locator('[data-part-id=company-075] .part-total')).to_have_text('2')
 offline_html(export_bytes(p),data())
 ok('Wall shortened 12 to 6 m, 2 retained, 5 pending once after two calculations, offline export includes both')
 c.close()
 # Create a genuine version 7 draft, including a manual part. Compare the old export and upgraded case.
 c=browser.new_context(service_workers='block');p=c.new_page();p.on('pageerror',lambda e:errors.append(str(e)))
 v7=subprocess.check_output(['git','show','ec9e639:app-flow/index.html'],cwd=ROOT)
 p.route(url,lambda r:r.fulfill(body=v7,content_type='text/html'));p.goto(url);ready(p)
 fill(length=12,depth=8,eave=4,ridge=6,overhang='0,3')
 p.locator('[data-step="1"]').first.click();p.locator('[data-scenario=roof]').click();p.locator('[data-action=generate]').click()
 p.locator('#assemblyPart').select_option('company-099');p.locator('#assemblyQty').fill('3');p.locator('[data-assembly=add]').click()
 expect(p.locator('#draftMessage')).to_have_text('Gemt på enheden');prior=data();priorModel=engine('caseEngine.active()')
 assert priorModel['runs'][0]['bays'][0]['parts']['0']['added'][0]['qty']==3
 offline_html(export_bytes(p),prior)
 p.unroute(url);p.reload();ready(p);assert prior==data() and engine('caseEngine.active()')==priorModel
 p.locator('[data-step="2"]').first.click();expect(p.locator('[data-part-id=company-099] .part-total')).to_have_text('3')
 offline_html(export_bytes(p),prior)
 assert not errors,errors
 ok('ec9e639 draft and old editable HTML, matching dimensions, three decks, full engine and workflow preserved on upgrade and re-export')
 browser.close()
server.shutdown()
(ROOT/'tests/building-task2-results.json').write_text(json.dumps({'passed':results,'unverified':['physical Samsung keyboard and Chrome','direct Android file opening','physical print at 100%']},indent=2,ensure_ascii=False)+'\n')
