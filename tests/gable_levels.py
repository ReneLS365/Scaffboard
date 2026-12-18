"""Confirm edge reference, shared vertical datum and separation from manual parts."""
from pathlib import Path
exec(Path(__file__).with_name('stillads_task3.py').read_text().split('with sync_playwright() as pw:')[0])
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 c=b.new_context(has_touch=True,is_mobile=True,viewport={'width':390,'height':820})
 p=c.new_page();p.goto(url);ready(p);p.set_default_timeout(20000)
 fill(length=12,depth=8,eave=4,overhang='0,25',ridge='8,25')
 field('centered').check()
 step(1);tap('#flowLevelSettings > summary');fill(**{'bosta.sections':'2;2','bosta.target':'4'})
 generate();loc('#assemblyRun').select_option(index=1);tap('#gableOn')
 expect(loc('#gableReport')).to_contain_text('mangler målepunkt')
 step(0);field('runReference').select_option('edge');step(1)
 generate();loc('#assemblyRun').select_option(index=1)
 for i in range(len(runs()[1]['bays'])):loc(f'[data-gable=left][data-index="{i}"]').fill('10')
 expect(loc('#gableReport')).to_contain_text('9,25')
 tap('#gablePanel [data-view=front]')
 g=eng('caseEngine.flowOverlay()[0]')
 assert g['profile']==[[-.25,4],[4,8.25],[8.25,4]],g
 assert all(t['status']=='ok' for t in g['spans'] if t.get('bay')!=None)
 tap('#backToDrawing')
 ok('Unknown reference blocked, 250 mm eaves each side, 8.25 m ridge and 9.25 m target')
 cell(1,1);add(75,2);cell(1,2);add(76,4);step(2);totals({75:2,76:4})
 step(1)
 for n in range(2):
  tap('#flowLevelSettings > summary');fill(**{'bosta.sections':'2;1,5','bosta.target':'3,5'})
  generate();step(2);totals({75:2})
  assert len(review())==1 and review()[0]['part']['qty']==4
  step(1)
 assert not errors,errors
 ok('Change level 2 twice, level 1 kept 2 parts, 4 pending once')
 b.close()
server.shutdown()
