from time import monotonic
from runtime import CHROMIUM
import mobile as ui
from mobile import (APP, add, cell, errors, field, fill, generate, loc, ok, qty, record, review, step, sync_playwright, tap)
from upgrade_helpers import (check, end, old, opening, photo, serve, snapshot, start)
with sync_playwright() as pw:
 server=serve(APP);url=f'http://127.0.0.1:{server.server_port}/'
 b=pw.chromium.launch(executable_path=CHROMIUM,args=['--no-sandbox'])
 ui.c=b.new_context()
 opening(url,end);ui.p.close();opening(url,end);ui.p.close()
 b.close();server.shutdown();server.server_close()
 ok('candidate first installation and same version each loaded once')
 server=serve(old);port=server.server_port;url=f'http://127.0.0.1:{port}/';print(url)
 b=pw.chromium.launch(executable_path=CHROMIUM,args=['--no-sandbox'])
 ui.c=b.new_context(has_touch=True,is_mobile=True,viewport={'width':390,'height':820})
 opening(url,start);ui.p.close();opening(url,start);ok('one navigation per first/same opening')
 field('job').select_option('facade');fill(name='Anden',length=8,depth=6,eave=4,overhang=0)
 step(1);fill(work=4);generate();add(76,11);photo('blue');qty({76:11});other=snapshot()[0]
 tap('[data-action=new]');ui.p.wait_for_url('**/?skitse=*');ui.p.wait_for_function('!document.body.inert && !!window.flowHost')
 main=ui.p.url;fill(name='Gavle',length=12,depth=8,eave=4,overhang=0,ridge='7,5',ridgePosition=3)
 step(1);tap('#flowLevelSettings > summary');fill(**{'bosta.sections':'2;2','bosta.target':'4'})
 generate();loc('#assemblyRun').select_option(index=1);cell(1,1);add(75,3);cell(1,2);add(76,4)
 tap('#flowLevelSettings > summary');fill(**{'bosta.sections':'2;1,5','bosta.target':'3,5'})
 generate();photo('red');qty({75:3});before,pics=snapshot()
 assert len(pics)==2 and len(set(map(tuple,pics.values())))==2 and len(review())==1
 print('photos',*[bytes(x).hex() for x in pics.values()])
 ui.p.evaluate("""async()=>{
  for (const key of ['other-app','skitsebraet-flow-999']){
   const cache=await caches.open(key);
   await cache.put('./',new Response('unrelated'));
  }
 }""")
 # Exercise an interrupted response between content builds, and a 503 from legacy builds.
 content_update='const expected = ' in (old/'sw.js').read_text()
 server.app=APP;server.truncate=content_update;server.fail=not content_update
 # Reopening the icon while the server is only partly available must not run a mixed build.
 original=ui.p; ui.p=ui.c.new_page();ui.p.goto(url);assert server.hit.wait(30)
 check(start);qty({76:11});assert snapshot()==(other,pics)
 ui.p.close();ui.p=original;ok("same-origin navigation retained previous complete build")
 ui.p.wait_for_function("async()=>!(await navigator.serviceWorker.getRegistration()).installing")
 ui.p.close();server.shutdown();server.server_close();ui.c.set_offline(True)
 for where,want,counts in [(main,before,{75:3}),(url,other,{76:11})]:
  opening(where,start);qty(counts);assert snapshot()==(want,pics);ui.p.close()
 ok(('truncated' if content_update else '503')+' last icon, offline checks both cases and all six cache digests')
 opening(main,start);step(1)
 server=serve(APP,port);server.wrong_icon=True;ui.c.set_offline(False)
 if not content_update:  # Older installers do not listen for the online event.
  ui.p.evaluate('navigator.serviceWorker.getRegistration().then(r=>r.update()).catch(()=>{})')
 assert server.hit.wait(30)
 ui.p.wait_for_function('async()=>!(await navigator.serviceWorker.getRegistration()).installing')
 check(start)
 assert not ui.p.evaluate('v=>caches.has(v)', 'skitsebraet-flow-'+str(end))
 assert snapshot()==(before,pics)
 ok('wrong PNG with HTTP 200 rejected before creating the new cache')
 server.hit.clear();server.wrong_icon=False;server.hold=True
 icon=ui.c.new_page();opens=[]
 icon.on('framenavigated',lambda f:opens.append(f.url) if f==icon.main_frame else None)
 icon.goto(url);assert server.hit.wait(30)
 ui.p.evaluate("""async()=>{const db=await new Promise(r=>{let q=indexedDB.open('SkitseBraet-v4:seed:'+new URL(location.href).searchParams.get('skitse'));q.onsuccess=()=>r(q.result)})
 const store=db.transaction('meta','readwrite').objectStore('meta'); window.holdSave=true;
 function loop(){if(window.holdSave)store.get('draft').onsuccess=loop;else db.close()}loop()}""")
 add(75,2);expected=record()
 assert not ui.p.evaluate('skitsebraetCanReload()')
 server.resume.set()
 deadline=monotonic()+30
 while True:
  keys=ui.p.evaluate('caches.keys()')
  if 'skitsebraet-flow-'+str(end) in keys and 'skitsebraet-flow-'+str(start) not in keys:break
  assert monotonic()<deadline,keys
  ui.p.wait_for_timeout(100)
 for key in ['other-app','skitsebraet-flow-999']:
  assert ui.p.evaluate("async key=>(await caches.match('./',{cacheName:key}))?.text()",key)=='unrelated'
 ok('only previous app cache removed')
 ui.p.wait_for_timeout(900);assert ui.nav==[main] and ui.p.evaluate('holdSave')
 with ui.p.expect_navigation(timeout=30000):ui.p.evaluate('window.holdSave=false')
 check(end);qty({75:5});assert snapshot()==(expected,pics) and ui.nav==[main,main],ui.nav
 original=ui.p;ui.p=icon;check(end);qty({76:11});assert snapshot()==(other,pics)
 assert opens==[url,url],opens
 ui.p.close();ui.p=original
 ok('delayed IDB edit 3+2, one reload, data retained')
 ui.p.close();server.shutdown();server.server_close();ui.c.set_offline(True)
 for where,want,counts in [(main,expected,{75:5}),(url,other,{76:11})]:
  opening(where,end);qty(counts);assert snapshot()==(want,pics);ui.p.close()
 assert not errors,errors
 ok('both offline after update, two pictures, 5 and 11, 4 pending')
 b.close()
