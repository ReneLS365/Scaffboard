from runtime import CHROMIUM
import mobile as ui
from mobile import (Path, act, add, cell, check, choose, eng, errors, field, fill, generate, json, loc, ok, ready, review, runs, saved, server, state, step, sync_playwright, sys, tap, totals, url)
import hashlib
out=Path(sys.argv[2]).resolve();out.mkdir(exist_ok=True)
def capture(page,path):
 with page.expect_download() as dl:page.locator('[data-action=export]').first.click()
 dl.value.save_as(path)
 content=path.read_text()
 assert 'id="skitseData"' in content and '<script data-pwa' not in content and 'src="./install.js' not in content
 return hashlib.sha256(path.read_bytes()).hexdigest()
def compare(page,counts):
 f=page.frames[1]
 assert f.evaluate('caseEngine.flowRead().input')==saved_state['input']
 assert f.evaluate('caseEngine.active().buildings[0].flowReview')==pending
 assert f.evaluate('caseEngine.active().runs')==placements
 page.locator('[data-step="2"]').first.click()
 totals(counts)
 assert page.locator('#assemblyReview li').count()==1
def open_export(kind,path):
 factory=getattr(pw,kind)
 # A completely new browser process and context per generation.
 b=factory.launch(**({'executable_path':CHROMIUM,'args':['--no-sandbox']} if kind=='chromium' else {}))
 c=b.new_context(offline=True,viewport={'width':390,'height':844})
 ui.p=c.new_page();net=[]
 if kind=='chromium':
  ui.p.route('https://empty.test/',lambda r:r.fulfill(body='<!doctype html>',content_type='text/html'))
  ui.p.goto('https://empty.test/')
  address=ui.p.evaluate("s=>URL.createObjectURL(new Blob([s],{type:'text/html;charset=utf-8'}))",path.read_text())
 else:address=path.as_uri()
 ui.p.on('request',lambda r:net.append(r.url) if r.url.startswith(('http:','https:')) else None)
 ui.p.goto(address,timeout=60000);ready(ui.p);ui.p.set_default_timeout(30000)
 assert ui.p.evaluate('!navigator.onLine') and not net,net
 return b
with sync_playwright() as pw:
 if '--resume' not in sys.argv:
  ui.browser=pw.chromium.launch(executable_path=CHROMIUM,args=['--no-sandbox'])
  c=ui.browser.new_context(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,permissions=['clipboard-write','clipboard-read'])
  ui.p=c.new_page();ui.p.goto(url);ready(ui.p);ui.p.set_default_timeout(30000)
  field('job').select_option('facade');fill(name='Separat',length=8,depth=6,eave=4,overhang=0)
  step(1);fill(work=4);generate();add(76,123);step(2);saved();totals({76:123});other=ui.p.url
  tap('[data-action=new]');ui.p.wait_for_url('**/?skitse=*');ui.p.wait_for_function('!document.body.inert && !!window.flowHost');main=ui.p.url
  field('job').select_option('other');fill(name='Prøvehus',length=9,depth=6,eave=4,overhang=0)
  loc('#measurePlan').evaluate("e=>e.scrollIntoView({block:'center'})")
  rect=loc('[data-corner="2"]').bounding_box();cd=c.new_cdp_session(ui.p)
  for event,delta in [('touchStart',0),('touchMove',16),('touchEnd',None)]:
   points=[] if delta is None else [dict(x=rect['x']+rect['width']/2+delta,y=rect['y']+rect['height']/2+delta)]
   cd.send('Input.dispatchTouchEvent',dict(type=event,touchPoints=points))
  assert field('length').input_value()!='9' and field('depth').input_value()!='6'
  step(1)
  for i in [2,3]:field('selected.'+str(i)).uncheck()
  fill(**{'sides.0.manual':'3;3;3','sides.1.manual':'3;3','sides.0.target':'4','sides.1.target':'4'})
  tap('#flowLevelSettings > summary');fill(**{'bosta.sections':'2;2','bosta.target':'4'})
  generate();add(99,2);add(75,3)
  a,b=[r['id'] for r in runs()]
  # Seed a second building through validated case import, reusing native field geometry.
  eng("""()=>{
    const s=caseEngine.snapshot(),project=s.projects[0],annex=structuredClone(project.buildings[0]);
    annex.name='Anneks';annex.id=crypto.randomUUID();
    annex.sides.forEach(side=>{side.id=crypto.randomUUID();for(const f of side.manual||[])f.parts={};});
    const rule=structuredClone(project.buildings[0].sides[0].manual[0].parts[0]);
    rule.added=[{...rule.added[1],catalogId:'company-076',name:'Rør anker stål',qty:4}];
    annex.sides[0].manual[0].parts[0]=rule;
    project.buildings.push(annex);
    caseEngine.loadCase(caseEngine.validateCase(s));caseEngine.flowWrite(s.workflow);
  }""")
  saved();step(2);check({99:2,75:3,76:4},'Hele sagen',legacy=False)
  step(1);act('copy')
  for i in [0,1]:tap(f'[data-copy-index="{i}"]')
  cell(2,2,True);loc('#copyRun').select_option(b);cell(1,1,True);act('confirmCopy')
  step(2);check({99:6,75:9,76:4},'Hele sagen',legacy=False)
  before=runs()
  step(1);cell(2,2);tap('#assemblyPanel details > summary');act('deleteBay')
  assert runs()[0]['bays'][0]==before[0]['bays'][0] and runs()[1:]==before[1:]
  step(2);check({99:4,75:6,76:4},'Hele sagen',pending=2,legacy=False)
  tap('[data-pack-review]');loc('#assemblyRun').select_option(b);cell(2,2)
  item=next(x for x in review() if x['part']['catalogId']=='company-099')
  tap('[data-review="'+item['id']+'"][data-assembly=place]');step(2)
  check({99:6,75:6,76:4},'Hele sagen',pending=1,legacy=False)
  for i,(name,counts) in enumerate([('Prøvehus · Side A',{99:2,75:3}),('Prøvehus · Side B',{99:4,75:3}),('Anneks · Side A',{76:4}),('Anneks · Side B',{})],1):
   choose(i);check(counts,name,pending=1,legacy=False)
  saved();placements=runs();pending=review();saved_state=state()
  assert len(pending)==1 and pending[0]['part']['qty']==3
  ui.p.goto(other);ui.p.wait_for_function('!document.body.inert');step(2);totals({76:123})
  ui.p.goto(main);ui.p.wait_for_function('!document.body.inert');compare(ui.p,{99:6,75:6,76:4})
  capture(ui.p,out/'case.html')
  (out/'model.json').write_text(json.dumps([saved_state,placements,pending]))
  ui.browser.close()
  ok('Touch, separate case 123, two buildings, whole case 9 -> 19 -> 14 -> 16, facades 5 + 7 + 4 + 0, pending 3, clipboard')
 server.shutdown();server.server_close()
 print('Server stopped',flush=True)
 for kind in (['chromium','firefox'] if '--firefox' in sys.argv else ['chromium']):
  saved_state,placements,pending=json.loads((out/'model.json').read_text())
  b=open_export(kind,out/'case.html')
  compare(ui.p,{99:6,75:6,76:4})
  loc('[data-step="1"]').click();loc('[data-assembly=edit]').click()
  loc('#assemblyQty').fill('4');loc('[data-assembly=add]').click()
  updated=runs();placements[0]['bays'][0]['parts']['0']['added'][0]['qty']=4
  assert updated==placements
  compare(ui.p,{99:8,75:6,76:4})
  second=capture(ui.p,out/(kind+'-v2.html'));b.close()
  assert second!=hashlib.sha256((out/'case.html').read_bytes()).hexdigest()
  b=open_export(kind,out/(kind+'-v2.html'));compare(ui.p,{99:8,75:6,76:4});b.close()
  ok(kind+' offline re-export 16 -> 18, exact dimensions, placements and pending')
 assert not errors,errors
