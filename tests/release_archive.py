"""Read back the distributed ZIP and import a real backup on a new local origin."""
from pathlib import Path
import tempfile,json,hashlib,sys,subprocess,threading,functools
from zipfile import ZipFile
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright,expect
root=Path(__file__).resolve().parents[1]
archive=root/'SkitseBraet-1.0-rc.1.zip'
export=Path(sys.argv[1]).resolve()
saved,runs,review=json.loads((export/'model.json').read_text())
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pw:
 path=Path(tmp)
 with ZipFile(archive) as z:
  assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
  z.extractall(path)
 hashes=json.loads((path/'SHA256SUMS.json').read_text())
 report=json.loads((path/'testresultater/release-rc1.json').read_text())
 assert len(hashes)==7 and hashes==report['runtimeSha256']
 for name,expected in hashes.items():
  data=(path/name).read_bytes()
  assert data==subprocess.check_output(['git','show',report['commit']+':app-flow/'+name],cwd=root)
  assert hashlib.sha256(data).hexdigest()==expected
 assert hashlib.sha256((path/'Printkontrol-A4.pdf').read_bytes()).hexdigest()==json.loads((path/'testresultater/release-pdf.json').read_text())['printCheckSha256']
 assert hashlib.sha256((export/'case.html').read_bytes()).hexdigest()==json.loads((path/'testresultater/release-journey.json').read_text())['files']['case.html']
 print('PASS archive CRC, 7 app files against tested SHA-256 and commit, print PDF and HTML hashes')
 server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=tmp))
 threading.Thread(target=server.serve_forever,daemon=True).start()
 url=f'http://127.0.0.1:{server.server_port}/'
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 c=b.new_context(has_touch=True,is_mobile=True,viewport={'width':360,'height':800})
 p=c.new_page();p.goto(url);p.wait_for_function('!document.body.inert && !!window.flowHost')
 expect(p.locator('#offlineState')).to_have_text('Klar til offlinebrug',timeout=30000)
 p.locator('[data-action=cases]').tap();p.locator('[data-action=files]').tap()
 with p.expect_file_chooser() as fc:p.locator('#importSketch').tap()
 fc.value.set_files(export/'case.html')
 p.wait_for_url('**/?skitse=*');address=p.url
 def check(p):
  p.wait_for_function('!document.body.inert && !!window.flowHost')
  f=p.frames[1]
  assert f.evaluate('caseEngine.flowRead().input')==saved['input']
  assert f.evaluate('caseEngine.active().runs')==runs
  assert f.evaluate('caseEngine.active().buildings[0].flowReview')==review
  p.locator('[data-step="2"]').first.tap()
  expect(p.locator('#packTotal')).to_have_text('16 stk.')
  assert p.locator('#assemblyReview li').count()==1
 check(p)
 server.shutdown();server.server_close();p.close();c.set_offline(True)
 p=c.new_page();p.goto(address);check(p)
 print('PASS 360 px Chromium touch backup import from case.html and offline reopening with server stopped, exact geometry, placements, review and 16 parts')
 b.close()
print('SHA256',hashlib.sha256(archive.read_bytes()).hexdigest(),archive.name)
