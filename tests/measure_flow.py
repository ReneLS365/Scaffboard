from runtime import CHROMIUM
from pathlib import Path
import functools,threading,sys
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
APP=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'app-flow'
class Q(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
s=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=str(APP)));threading.Thread(target=s.serve_forever,daemon=True).start()
if __name__ == '__main__':
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=CHROMIUM,args=['--no-sandbox']);c=b.new_context(viewport={'width':390,'height':844},has_touch=True);p=c.new_page();errors=[];p.on('pageerror',lambda e:errors.append(str(e)));url=f'http://127.0.0.1:{s.server_port}/';p.goto(url);p.wait_for_function('!document.body.inert')
  def fill(k,v):p.locator(f'[data-field="{k}"]').fill(v)
  def click(sel):p.locator(sel).first.click()
  def step(n):click(f'[data-step="{n}"]')
  p.locator('[data-field=job]').select_option('facade')
  for k,v in {'length':'12','depth':'8','eave':'5,10','overhang':'0,3'}.items():fill(k,v)
  assert p.locator('[data-field=ridge]').count()==0
  handle=p.locator('[data-corner="2"]');handle.scroll_into_view_if_needed();box=handle.bounding_box();x=box['x']+8;y=box['y']+8
  cd=c.new_cdp_session(p);cd.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]});cd.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x+15,'y':y+10}]})
  assert p.locator('[data-field=length]').input_value()!='12'
  assert '12 m' not in p.locator('#measurePlan').text_content()
  cd.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});click('[data-action=undo]');expect(p.locator('[data-field=length]')).to_have_value('12');expect(p.locator('[data-field=depth]')).to_have_value('8');click('[data-action=redo]')
  step(1);fill('work','5');click('[data-action=generate]');assert not p.locator('#flowError').inner_text(),p.locator('#flowError').inner_text()
  for v in ['plan','front','iso']:
   click(f'[data-view={v}]');assert p.frames[1].evaluate('caseEngine.active().view')==v;click('#backToDrawing')
  step(2);expect(p.locator('#flowRoot')).to_contain_text('Fag pr. længde');step(0);fill('length','14');step(2);expect(p.locator('#flowRoot')).to_contain_text('afventer ny beregning')
  expect(p.locator('#draftMessage')).to_have_text('Gemt på enheden');expect(p.locator('#offlineState')).to_have_text('Klar til offlinebrug');p.close();c.set_offline(True);p=c.new_page();p.goto(url);p.wait_for_function('!document.body.inert');expect(p.locator('[data-field=length]')).to_have_value('14')
  assert p.locator('#flowRoot').evaluate('(e)=>e.scrollWidth<=e.clientWidth');assert not errors,errors
  print('PASS mobile corner drag, live dimensions, atomic undo, facade without ridge, shared views, stale packing, offline reopen')
  b.close()
 s.shutdown()
