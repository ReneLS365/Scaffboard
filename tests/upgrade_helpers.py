import mobile as ui
from mobile import (APP, Path, Quiet, ThreadingHTTPServer, expect, loc, ready, record, saved, server, sys, tap, threading)
import io,hashlib
from PIL import Image
server.shutdown();server.server_close()
def photo(color):
 tap('[data-action=sketch]')
 data=io.BytesIO();Image.new('RGB',(140,90),color).save(data,'PNG')
 loc('#galleryFile').set_input_files(dict(name='test.png',mimeType='image/png',buffer=data.getvalue()))
 ui.p.wait_for_function("!document.body.inert && !document.getElementById('photoControls').disabled")
 if loc('#photoDialog').is_visible():tap('#photoDialog [data-close]')
 saved();tap('#flowReturn')
def snapshot():
 saved()
 pics=ui.p.evaluate("""async()=>{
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
 ui.p.wait_for_function('!!window.flowHost&&!document.body.inert')
 expect(loc('#offlineState')).to_have_text('Klar til offlinebrug',timeout=20000)
 ui.p.wait_for_timeout(650)
 assert loc('meta[name=skitsebraet-shell]').get_attribute('content')==version
 actual=ui.p.evaluate("""async()=>{const sw=navigator.serviceWorker;
 const name=await new Promise(r=>{sw.addEventListener('message',function listen(e){if(e.data.type==='skitsebraet-shell-version'){sw.removeEventListener('message',listen);r(e.data.version)}});sw.controller.postMessage({type:'skitsebraet-shell-version'})});
 const cache=await caches.open(name),out={};for(const k of await cache.keys())out[new URL(k.url).pathname.slice(1)||'index.html']=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',await(await cache.match(k)).arrayBuffer())));return [name,out]}""")
 assert actual[0]==version and len(actual[1])==6
 for name,h in actual[1].items():assert list(hashlib.sha256(((old if v==start else APP)/name).read_bytes()).digest())==h
def opening(where,v):
 ui.p=ui.c.new_page();ui.nav=[]
 ui.p.on('framenavigated',lambda f:ui.nav.append(f.url) if f==ui.p.main_frame else None)
 ui.p.goto(where);ready(ui.p);check(v);assert ui.nav==[where],ui.nav
start=int(sys.argv[2]);end=int(sys.argv[3])
old=Path(sys.argv[4])
class Site(Quiet):
 def __init__(self,r,a,s):super().__init__(r,a,s,directory=str(s.app))
 def do_GET(self):
  del self.headers['If-Modified-Since']
  if self.path=='/icon-512-maskable.png':
   if self.server.truncate:
    self.send_response(200)
    self.send_header('Content-type','image/png')
    self.send_header('Content-Length',str((self.server.app/'icon-512-maskable.png').stat().st_size))
    self.end_headers()
    self.wfile.write(b'\x89PNG')
    self.close_connection=True
    self.server.hit.set()
    return
   if self.server.wrong_icon:
    self.path='/icon-192.png'  # Valid PNG and HTTP 200, but from the wrong asset.
    self.server.hit.set()
   if self.server.fail:self.server.hit.set();self.send_error(503);return
   if self.server.hold:self.server.hit.set();self.server.resume.wait(35)
  super().do_GET()
def serve(app,port=0):
 s=ThreadingHTTPServer(('127.0.0.1',port),Site);s.app=app;s.truncate=s.wrong_icon=s.fail=s.hold=False
 s.hit=threading.Event();s.resume=threading.Event()
 threading.Thread(target=s.serve_forever,daemon=True).start()
 return s
