"""Upgrade an actual 939297c Termux case with two gables and a pending choice."""
from pathlib import Path
import tempfile
from zipfile import ZipFile
exec(Path(__file__).with_name('stillads_task3.py').read_text().split('with sync_playwright() as pw:')[0])
server.shutdown();server.server_close()
def record():
 return [eng('caseEngine.active().id'),state(),runs(),review()]
def loaded(version):
 ready(p);p.set_default_timeout(30000)
 expect(loc('#offlineState')).to_have_text('Klar til offlinebrug',timeout=45000)
 assert loc('meta[name=skitsebraet-shell]').get_attribute('content')=='skitsebraet-flow-'+str(version)
def qty(counts):
 step(2);totals(counts);saved()
with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pw:
 old=ROOT/'SkitseBraet-Termux.zip'
 assert old.read_bytes()==subprocess.check_output(['git','show','939297c:SkitseBraet-Termux.zip'],cwd=ROOT)
 with ZipFile(old) as z:z.extractall(tmp)
 class Site(Quiet):
  def __init__(self,req,addr,s):
   super().__init__(req,addr,s,directory=str(s.app))
  def do_GET(self):
   del self.headers['If-Modified-Since']
   super().do_GET()
 server=ThreadingHTTPServer(('127.0.0.1',0),Site);server.app=tmp
 threading.Thread(target=server.serve_forever,daemon=True).start()
 url=f'http://127.0.0.1:{server.server_port}/'
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 c=b.new_context(has_touch=True,is_mobile=True,viewport={'width':390,'height':820})
 p=c.new_page();p.goto(url);loaded(11)
 field('job').select_option('facade');fill(name='Anden',length=8,depth=6,eave=4,overhang=0)
 step(1);fill(work=4);generate();add(76,11);qty({76:11});other=record()
 tap('[data-action=new]');p.wait_for_url('**/?skitse=*');p.wait_for_function('!document.body.inert && !!window.flowHost')
 main=p.url;fill(name='Gavle',length=12,depth=8,eave=4,overhang=0,ridge='7,5',ridgePosition=3)
 step(1);tap('#flowLevelSettings > summary');fill(**{'bosta.sections':'2;2','bosta.target':'4'})
 generate();loc('#assemblyRun').select_option(index=1);cell(1,1);add(75,3);cell(1,2);add(76,4)
 tap('#flowLevelSettings > summary');fill(**{'bosta.sections':'2;1,5','bosta.target':'3,5'})
 generate();qty({75:3});before=record()
 assert len(review())==1 and review()[0]['part']['qty']==4
 assert [r['plan']['profile'][1] for r in runs() if r['plan']['kind']=='gable']==[[3,7.5],[5,7.5]]
 ok('939297c two cases with 11 separate, 3 placed, 4 pending once and two offset roof profiles')
 server.app=APP
 with p.expect_navigation(timeout=60000):
  p.evaluate('void navigator.serviceWorker.getRegistration().then(r=>r.update())')
 p.wait_for_function('!document.body.inert && !!window.flowHost')
 expect(loc('#offlineState')).to_have_text('Klar til offlinebrug',timeout=45000)
 assert record()==before and p.url==main
 p.close();server.shutdown();server.server_close();c.set_offline(True)
 p=c.new_page();p.goto(main);loaded(14);assert record()==before;qty({75:3})
 ok('Same origin upgrade, no storage reset, first offline opening retains complete 939297c case')
 step(1)
 for i in [1,3]:
  loc('#assemblyRun').select_option(index=i)
  assert not loc('#gableOn').is_checked();tap('#gableOn')
  loc('[data-gable=left][data-index="0"]').fill(str(i+5))
 qty({75:3});after=record()
 assert after[2:]==before[2:] and len(after[1]['gables'])==2
 p.close();p=c.new_page();p.goto(url);loaded(14);assert record()==other;qty({76:11})
 p.close();p=c.new_page();p.goto(main);loaded(14);assert record()==after;qty({75:3})
 assert not errors,errors
 ok('Offline 5A edits of B and D preserved after switching cases, totals 3 and 11, 4 pending once')
 b.close()
