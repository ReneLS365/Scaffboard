from runtime import CHROMIUM
import mobile as ui
from mobile import (add, download, eng, errors, expect, fill, generate, loc, ok, ready, runs, saved, server, state, step, sync_playwright, tap, totals, url)
def top(i,value,key='left'):loc(f'[data-gable={key}][data-index="{i}"]').fill(str(value))
def select(i):loc('#assemblyRun').select_option(index=i)
def restore():
 step(1);select(1);assert loc('#gableOn').is_checked()
 expect(loc('#gableReport')).to_contain_text('Ingen dækning i skitsen')
 select(3);assert loc('#gableOn').is_checked()
 assert state()==before and runs()==model
 step(2);totals({75:3})
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=CHROMIUM,args=['--no-sandbox'])
 c=b.new_context(has_touch=True,is_mobile=True,viewport={'width':320,'height':800})
 ui.p=c.new_page();ui.p.goto(url);ready(ui.p);ui.p.set_default_timeout(20000)
 fill(length=12,depth=8,eave=4,overhang=0,ridgePosition=3)
 step(1);expect(loc('#flowResults')).to_contain_text('Kan ikke kontrolleres')
 step(0);fill(ridge='7,5');step(1);tap('#flowLevelSettings > summary');fill(**{'bosta.sections':'2;2','bosta.target':'4'})
 generate();select(1);add(75,3);model=runs()
 tap('#gableOn');print(loc('#gableReport').inner_text())
 expect(loc('#gableReport')).to_contain_text('8,50')
 expect(loc('#gableReport')).to_contain_text('Mangler mål')
 for i in range(len(model[1]['bays'])):top(i,9)
 top(0,4);loc('[data-gable=open][data-index="1"]').check()
 expect(loc('#gableReport')).to_contain_text('Under mållinje')
 expect(loc('#gableReport')).to_contain_text('Ingen dækning i skitsen')
 assert loc('#flowRoot').evaluate('e=>e.scrollWidth<=e.clientWidth')
 select(3);assert not loc('#gableOn').is_checked();tap('#gableOn')
 for i in range(len(model[3]['bays'])):top(i,9)
 assert runs()==model
 ok('Independent gables, missing ridge, top, opening, low section, unchanged native model')
 for view in ['front','iso']:
  tap('#gablePanel [data-view='+view+']');ui.p.wait_for_timeout(500)
  models=eng('caseEngine.flowOverlay()')
  assert [m['profile'][1] for m in models]==[[3,7.5],[5,7.5]],models
  assert any(t['status']=='gap' and t['bay']==1 for t in models[0]['spans'])
  assert eng("""()=>[...document.querySelectorAll('canvas')].some(c=>{if(!c.width||!c.height)return false;const ctx=c.getContext('2d');if(!ctx)return false;const d=ctx.getImageData(0,0,c.width,c.height).data;return d.some((x,i)=>i%4===0&&x===19&&d[i+1]===86&&d[i+2]===178)})"""),errors
  if view=='front':base=models
  else:assert base==models

  tap('#backToDrawing')
 ok('Facade and 3D canvas strokes, identical models, mirrored ridge at 3 and 5 m')
 step(2);totals({75:3});before=state();saved();content=download()
 ui.p.close();c.set_offline(True);ui.p=c.new_page();ui.p.goto(url);ready(ui.p);restore()
 server.shutdown();server.server_close()
 f=b.new_context(offline=True,has_touch=True);ui.p=f.new_page()
 ui.p.route('https://empty.test/',lambda r:r.fulfill(body='<!doctype html>',content_type='text/html'))
 ui.p.goto('https://empty.test/')
 blob=ui.p.evaluate("s=>URL.createObjectURL(new Blob([s],{type:'text/html;charset=utf-8'}))",content.decode())
 ui.p.goto(blob);ready(ui.p);restore();assert not errors,errors
 ok('Offline reopening and editable HTML with both profiles, 3 anchors and unchanged bays')
 b.close()
