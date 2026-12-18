"""Atomic old-shell -> building-first upgrade, and interrupted install rollback."""
from pathlib import Path
import tempfile,threading,functools,shutil,sys
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
APP=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'app-flow'
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pw:
 dest=Path(tmp)
 server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=tmp));threading.Thread(target=server.serve_forever,daemon=True).start()
 url=f'http://127.0.0.1:{server.server_port}/'
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for interrupt,initial in [(False,'app'),(True,'app'),(False,'app-flow')]:
  print('CHECK upgrade',initial,'interrupted:',interrupt,flush=True)
  for f in (APP if initial=='app-flow' else ROOT/initial).iterdir():
   if f.is_file():shutil.copyfile(f,dest/f.name)
  ctx=browser.new_context();p=ctx.new_page();p.goto(url);p.wait_for_function('!document.body.inert')
  expect(p.locator('#offlineState')).to_have_text('Klar til offlinebrug',timeout=30000)
  # Wait for the original app's own initial reload before editing the case.
  if initial=='app':
   p.wait_for_function("performance.getEntriesByType('navigation')[0].type==='reload'")
  p.wait_for_function('!document.body.inert && !!document.querySelector("#scaffoldFrame").contentWindow.caseEngine')
  # The old app's own engine writes a persistent test case.
  p.frames[1].evaluate('caseEngine.create()');expect(p.locator('#draftMessage')).to_have_text('Gemt på enheden')
  old=p.frames[1].evaluate('caseEngine.active().id')
  for f in APP.iterdir():
   if f.is_file():shutil.copyfile(f,dest/f.name)
  expected_version='skitsebraet-flow-13' if initial=='app-flow' else 'skitsebraet-flow-12'
  if initial=='app-flow':
   for name in ['index.html','sw.js']:
    target=dest/name;target.write_text(target.read_text().replace('skitsebraet-flow-12',expected_version))
  if interrupt:
   (dest/'icon-512-maskable.png').write_text('Interrupted download')
   p.evaluate('window.updateFinished=false;void navigator.serviceWorker.getRegistration().then(r=>r.update()).then(()=>{window.updateFinished=true},()=>{window.updateFinished=true})')
   p.wait_for_function("async()=>{const r=await navigator.serviceWorker.getRegistration();return window.updateFinished && !r.installing;}")
  else:
   if initial=='app-flow':
    with p.expect_navigation(wait_until='load'):
     p.evaluate('void navigator.serviceWorker.getRegistration().then(r=>r.update()).catch(()=>{})')
   else:p.reload()
   p.wait_for_function('!document.body.inert');expect(p.locator('#flowRoot h1')).to_have_text('Tilføj bygning')
   p.evaluate('void navigator.serviceWorker.getRegistration().then(r=>r.update()).catch(()=>{})')
   p.wait_for_function("async (version)=>{const r=await navigator.serviceWorker.getRegistration();if(r.installing||r.waiting||r.active?.state!=='activated'||navigator.serviceWorker.controller!==r.active)return false;return (await caches.keys()).includes(version);}",arg=expected_version)
   expect(p.locator('#offlineState')).to_have_text('Klar til offlinebrug',timeout=30000)
  p.close();ctx.set_offline(True);p=ctx.new_page();p.goto(url);p.wait_for_function('!document.body.inert')
  assert p.frames[1].evaluate('caseEngine.active().id')==old
  if interrupt:
   assert p.locator('#flowRoot').count()==0
   print('PASS Interrupted upgrade retains old offline shell and saved case')
  else:
   expect(p.locator('#flowRoot')).to_be_visible()
   print('PASS '+('Flow-to-flow automatic update and first offline opening' if initial=='app-flow' else 'First offline opening after activation shows new shell with saved case'))
  ctx.close()
 browser.close();server.shutdown()

(ROOT/'tests/flow-upgrade-results.json').write_text('{\"firstOfflineOpening\": \"PASS\", \"interruptedInstall\": \"PASS\", \"flowAutomaticUpdate\": \"PASS\"}\n')
