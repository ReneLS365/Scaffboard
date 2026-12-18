"""Install in an isolated Chromium profile. Stop the server for both offline launches.
Then use the actual previous archive and interrupt the final resource during upgrade."""
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from zipfile import ZipFile
from playwright.sync_api import sync_playwright,expect
import os,json,sys,tempfile,threading,hashlib
root=Path(__file__).resolve().parents[1]
candidate=Path(sys.argv[1]).resolve()
old=root/'SkitseBraet-1.0-rc.1.zip'
assert hashlib.sha256(old.read_bytes()).hexdigest()=='5c4a47747d312cb4870af9b758cf3f8cb7deb2143a19364130eabf3663ffa47e'
checks=[];modes=[]
def ok(msg):
 checks.append(msg);print('PASS',msg,flush=True)
class Handler(SimpleHTTPRequestHandler):
 def __init__(self,request,address,server):
  super().__init__(request,address,server,directory=str(server.app))
 def log_message(self,*a):pass
 def do_GET(self):
  for header in ("If-Modified-Since","If-None-Match"):del self.headers[header]
  if self.server.interrupt and self.path=='/icon-512-maskable.png':
   self.server.failed.set();self.send_error(503);return
  super().do_GET()
 def end_headers(self):
  self.send_header('Cache-Control','no-store');super().end_headers()
def start(app,port=0):
 s=ThreadingHTTPServer(('127.0.0.1',port),Handler)
 s.app=app;s.failed=threading.Event();s.interrupt=False
 threading.Thread(target=s.serve_forever,daemon=True).start()
 return s,f'http://127.0.0.1:{s.server_port}/'
def ready(p,version,offline=False):
 p.wait_for_function('!document.body.inert && !!window.flowHost',timeout=60000)
 assert p.evaluate('!navigator.onLine')==offline
 assert p.locator('meta[name=skitsebraet-shell]').get_attribute('content')=='skitsebraet-flow-'+str(version)
 expect(p.locator('#offlineState')).to_have_text('Klar til offlinebrug',timeout=60000)
 assert p.evaluate('async () => (await caches.keys()).filter(k=>k.startsWith("skitsebraet-flow-"))')==['skitsebraet-flow-'+str(version)]
def snap(p):
 return p.frames[1].evaluate('''()=>{const a=caseEngine.active();return [a.id,caseEngine.flowRead().input,a.runs,a.buildings]}''')
def click(p,selector):p.locator(selector).first.click()
def saved(p):expect(p.locator('#draftMessage')).to_have_text('Gemt på enheden',timeout=20000)
def make(p):
 p.locator('[data-field=job]').select_option('facade')
 for key,val in dict(name='Offlineprøve',length=9,depth=6,eave=4,overhang=0).items():
  p.locator('[data-field='+key+']').first.fill(str(val))
 click(p,'[data-step="1"]');p.locator('[data-field=work]').first.fill('4')
 click(p,'[data-action=generate]');p.locator('#assemblyPart').select_option('company-075')
 p.locator('#assemblyQty').fill('2');click(p,'[data-assembly=add]');saved(p)
 assert snap(p)[2][0]['bays'][0]['parts']['0']['added'][0]['qty']==2
 click(p,'[data-assembly=edit]');p.locator('#assemblyQty').fill('6');click(p,'[data-assembly=add]')
 click(p,'[data-step="2"]');saved(p)
 expect(p.locator('#packTotal')).to_have_text('6 stk.')
 return snap(p)
def verify(p,model):
 assert model==snap(p)
 click(p,'[data-step="2"]')
 expect(p.locator('#packTotal')).to_have_text('6 stk.')
 expect(p.locator('[data-part-id=company-075] .part-total')).to_have_text('6')
def profile(offline):
 c=pw.chromium.launch_persistent_context(tmp+'/profile',executable_path='/usr/bin/chromium',
  args=['--no-sandbox'],offline=offline,env={**os.environ,'HOME':tmp,'XDG_DATA_HOME':tmp+'/data','XDG_CONFIG_HOME':tmp+'/config'})
 return c,c.browser.new_browser_cdp_session()
def launch_offline():
 c,cli=profile(True)
 cli.send('PWA.getOsAppState',{'manifestId':url})
 with c.expect_page(timeout=45000) as opened:cli.send('PWA.launch',{'manifestId':url})
 p=opened.value
 p.wait_for_url(url,timeout=45000);ready(p,14,True)
 modes.append(p.evaluate('matchMedia("(display-mode:standalone)").matches'))
 print('offline launch',p.url,'standalone media:',modes[-1])
 return c,p
with sync_playwright() as pw,tempfile.TemporaryDirectory() as tmp:
 if '--upgrade-only' not in sys.argv:
  s,url=start(candidate);c,cli=profile(False)
  p=c.pages[0];p.goto(url);ready(p,14)
  cli.send('PWA.install',{'manifestId':url,'installUrlOrBundleUrl':url})
  cli.send('PWA.getOsAppState',{'manifestId':url})
  ok('PWA.install and OS registration in isolated Chromium profile')
  s.shutdown();s.server_close();c.set_offline(True);c.close()
  c,p=launch_offline()
  model=make(p);c.close()
  ok('Full browser restart offline, local server stopped, create and edit 2 -> 6')
  c,p=launch_offline()
  verify(p,model);c.close()
  ok('Second offline PWA.launch after full restart, same draft ID, dimensions, buildings, placements and 6 parts')
 previous=Path(tmp)/'old'
 with ZipFile(old) as z:z.extractall(previous)
 s,url=start(previous)
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 c=browser.new_context()
 p=c.new_page();p.goto(url);ready(p,11)
 model=make(p);s.app=candidate;s.interrupt=True
 p.evaluate('window.done=false;void navigator.serviceWorker.getRegistration().then(r=>r.update()).finally(()=>window.done=true)')
 assert s.failed.wait(30), "Did not reach last icon"
 p.wait_for_function("async()=>{const r=await navigator.serviceWorker.getRegistration();return window.done&&!r.installing&&!r.waiting}",timeout=60000)
 port=s.server_port
 p.close();s.shutdown();s.server_close();c.set_offline(True)
 p=c.new_page();p.goto(url);ready(p,11,True);verify(p,model)
 ok('Interrupted 11 -> 14, final icon HTTP 503, first offline opening retained RC1 and its 6 parts')
 s,same=start(candidate,port);assert same==url
 c.set_offline(False)
 with p.expect_navigation(wait_until='load',timeout=60000):
  p.evaluate('void navigator.serviceWorker.getRegistration().then(r=>r.update())')
 ready(p,14);verify(p,model)
 p.close();s.shutdown();s.server_close()
 c.set_offline(True);p=c.new_page();p.goto(url);ready(p,14,True);verify(p,model)
 ok('Same address, completed RC1 -> RC, first offline opening retained draft ID, dimensions, buildings, placements and 6 parts')
 browser.close()
if len(checks)==5:
 (root/'tests/release-pwa-5b.json').write_text(json.dumps({'checks':checks,'standaloneMediaOffline':modes,'previousSha256':hashlib.sha256(old.read_bytes()).hexdigest()},indent=2)+'\n')
