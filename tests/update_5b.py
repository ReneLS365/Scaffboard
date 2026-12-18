"""python tests/update_5b.py NEW_DIR 12 14 OLD_DIR (unpacked Termux packages)."""
from pathlib import Path
import io,hashlib
from PIL import Image
exec(Path(__file__).with_name('gable_upgrade.py').read_text().split('with tempfile.TemporaryDirectory() as tmp,')[0])
def photo(color):
 tap('[data-action=sketch]')
 data=io.BytesIO();Image.new('RGB',(140,90),color).save(data,'PNG')
 loc('#galleryFile').set_input_files(dict(name='test.png',mimeType='image/png',buffer=data.getvalue()))
 p.wait_for_function("!document.body.inert && !document.getElementById('photoControls').disabled")
 if loc('#photoDialog').is_visible():tap('#photoDialog [data-close]')
 saved();tap('#flowReturn')
def snapshot():
 saved()
 pics=p.evaluate("""async()=>{
 const out={}, req=r=>new Promise((resolve,reject)=>{r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error)})
 for(const {name} of await indexedDB.databases()){
 if(!name.startsWith('SkitseBraet-v4:'))continue;
 const db=await req(indexedDB.open(name)),get=()=>db.transaction('meta').objectStore('meta')
 for(const k of await req(get().getAllKeys()))if(k.startsWith('photo:')){
 const b=await req(get().get(k));out[name+k]=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',await b.arrayBuffer())))}
 db.close()}return out}""")
 return record(),pics
def check(v):
 version='skitsebraet-flow-'+str(v)
 p.wait_for_function('!!window.flowHost&&!document.body.inert')
 expect(loc('#offlineState')).to_have_text('Klar til offlinebrug',timeout=20000)
 p.wait_for_timeout(650)
 assert loc('meta[name=skitsebraet-shell]').get_attribute('content')==version
 actual=p.evaluate("""async()=>{const sw=navigator.serviceWorker;
 const name=await new Promise(r=>{sw.addEventListener('message',function listen(e){if(e.data.type==='skitsebraet-shell-version'){sw.removeEventListener('message',listen);r(e.data.version)}});sw.controller.postMessage({type:'skitsebraet-shell-version'})});
 const cache=await caches.open(name),out={};for(const k of await cache.keys())out[new URL(k.url).pathname.slice(1)||'index.html']=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',await(await cache.match(k)).arrayBuffer())));return [name,out]}""")
 assert actual[0]==version and len(actual[1])==6
 for name,h in actual[1].items():assert list(hashlib.sha256(((old if v==start else APP)/name).read_bytes()).digest())==h
def opening(where,v):
 global p,nav
 p=c.new_page();nav=[]
 p.on('framenavigated',lambda f:nav.append(f.url) if f==p.main_frame else None)
 p.goto(where);ready(p);check(v);assert nav==[where],nav
start=int(sys.argv[2]);end=int(sys.argv[3])
old=Path(sys.argv[4])
class Site(Quiet):
 def __init__(self,r,a,s):super().__init__(r,a,s,directory=str(s.app))
 def do_GET(self):
  del self.headers['If-Modified-Since']
  if self.path=='/icon-512-maskable.png':
   if self.server.fail:self.server.hit.set();self.send_error(503);return
   if self.server.hold:self.server.hit.set();self.server.resume.wait(35)
  super().do_GET()
def serve(app,port=0):
 s=ThreadingHTTPServer(('127.0.0.1',port),Site);s.app=app;s.fail=s.hold=False
 s.hit=threading.Event();s.resume=threading.Event()
 threading.Thread(target=s.serve_forever,daemon=True).start()
 return s
with sync_playwright() as pw:
 server=serve(APP);url=f'http://127.0.0.1:{server.server_port}/'
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 c=b.new_context()
 opening(url,end);p.close();opening(url,end);p.close()
 b.close();server.shutdown();server.server_close()
 ok('candidate first installation and same version each loaded once')
 server=serve(old);port=server.server_port;url=f'http://127.0.0.1:{port}/';print(url)
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 c=b.new_context(has_touch=True,is_mobile=True,viewport={'width':390,'height':820})
 opening(url,start);p.close();opening(url,start);ok('one navigation per first/same opening')
 field('job').select_option('facade');fill(name='Anden',length=8,depth=6,eave=4,overhang=0)
 step(1);fill(work=4);generate();add(76,11);photo('blue');qty({76:11});other=snapshot()[0]
 tap('[data-action=new]');p.wait_for_url('**/?skitse=*');p.wait_for_function('!document.body.inert && !!window.flowHost')
 main=p.url;fill(name='Gavle',length=12,depth=8,eave=4,overhang=0,ridge='7,5',ridgePosition=3)
 step(1);tap('#flowLevelSettings > summary');fill(**{'bosta.sections':'2;2','bosta.target':'4'})
 generate();loc('#assemblyRun').select_option(index=1);cell(1,1);add(75,3);cell(1,2);add(76,4)
 tap('#flowLevelSettings > summary');fill(**{'bosta.sections':'2;1,5','bosta.target':'3,5'})
 generate();photo('red');qty({75:3});before,pics=snapshot()
 assert len(pics)==2 and len(set(map(tuple,pics.values())))==2 and len(review())==1
 print('photos',*[bytes(x).hex() for x in pics.values()])
 server.app=APP;server.fail=True
 # Reopening the icon while the server is only partly available must not run a mixed build.
 original=p; p=c.new_page();p.goto(url);assert server.hit.wait(30)
 check(start);qty({76:11});assert snapshot()==(other,pics)
 p.close();p=original;ok("same-origin navigation retained previous complete build")
 p.wait_for_function("async()=>!(await navigator.serviceWorker.getRegistration()).installing")
 p.close();server.shutdown();server.server_close();c.set_offline(True)
 for where,want,counts in [(main,before,{75:3}),(url,other,{76:11})]:
  opening(where,start);qty(counts);assert snapshot()==(want,pics);p.close()
 ok('503 last icon, offline checks both cases and all six cache digests')
 opening(main,start);step(1)
 server=serve(APP,port);server.hold=True;c.set_offline(False)
 icon=c.new_page();opens=[]
 icon.on('framenavigated',lambda f:opens.append(f.url) if f==icon.main_frame else None)
 icon.goto(url);assert server.hit.wait(30)
 p.evaluate("""async()=>{const db=await new Promise(r=>{let q=indexedDB.open('SkitseBraet-v4:seed:'+new URL(location.href).searchParams.get('skitse'));q.onsuccess=()=>r(q.result)})
 const store=db.transaction('meta','readwrite').objectStore('meta'); window.holdSave=true;
 function loop(){if(window.holdSave)store.get('draft').onsuccess=loop;else db.close()}loop()}""")
 add(75,2);expected=record()
 assert not p.evaluate('skitsebraetCanReload()')
 server.resume.set()
 p.wait_for_function("v=>caches.keys().then(keys=>keys.includes(v)&&keys.length===1)",arg='skitsebraet-flow-'+str(end),timeout=30000)
 p.wait_for_timeout(900);assert nav==[main] and p.evaluate('holdSave')
 with p.expect_navigation(timeout=30000):p.evaluate('window.holdSave=false')
 check(end);qty({75:5});assert snapshot()==(expected,pics) and nav==[main,main],nav
 original=p;p=icon;check(end);qty({76:11});assert snapshot()==(other,pics)
 assert opens==[url,url],opens
 p.close();p=original
 ok('delayed IDB edit 3+2, one reload, data retained')
 p.close();server.shutdown();server.server_close();c.set_offline(True)
 for where,want,counts in [(main,expected,{75:5}),(url,other,{76:11})]:
  opening(where,end);qty(counts);assert snapshot()==(want,pics);p.close()
 assert not errors,errors
 ok('both offline after update, two pictures, 5 and 11, 4 pending')
 b.close()
