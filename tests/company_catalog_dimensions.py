"""Catalog-only changes: provenance, identifiers, old-case isolation, search and offline HTML."""
import functools,json,subprocess,tempfile,threading
from pathlib import Path
import sys
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
old=json.loads(subprocess.check_output(['git','show','e90a8f7:evidence/bosta70/company-catalog.json'],cwd=ROOT))
data=json.loads((ROOT/'evidence/bosta70/company-catalog.json').read_text());items=data['items'];byname={i['label']:i for i in items}
assert len(items)==99 and len({i['id'] for i in items})==99
for previous in old['items']:
 current=next(i for i in items if i['id']==previous['id']);assert current['label']==previous['label'];assert previous['label'] in current['aliases']
for i in items:
 assert not i['automaticCounting'] and i['manufacturerArticleNumber'] is None
 assert i['dimensionReview']['status']=='reviewed'
 for level in ['designation','physical','effective']:
  assert set(i['dimensions'][level])=={'height','length','width'}
  for axis,m in i['dimensions'][level].items():
   assert m['valueMm'] is None or type(m['valueMm']) is int
   assert m['status'] in ['firmaoplysning','målt på delen','producentdokumenteret','uafklaret']
   assert m['sourceId'] in data['measurementSources']
   if m['status']=='producentdokumenteret':assert m['documentPage'] and m['manufacturerArticleNumber']
   if level=='effective':assert m['valueMm'] is None
r=byname['Ramme 80/70'];assert r['dimensions']['physical']['height']['valueMm']==800;assert r['insertionLength']['valueMm'] is None
for i in items:
 if i['label'].startswith('Ramme '):
  assert i['dimensions']['physical']['width']['valueMm']==800
  assert i['dimensions']['designation']['length']['valueMm'] is None
 elif '/70' in i['label']:assert i['dimensions']['physical']['width']['valueMm'] is None
 if '/35' in i['label']:
  assert 'Halvdæk' in i['displayName'];assert i['dimensions']['physical']['width']['valueMm'] is None
 if i['label'].startswith('Diagonaler'):
  assert all(m['valueMm'] is None for group in i['dimensions'].values() for m in group.values())
for n in [2500,3000]:
 i=byname[f'Smalt ståldæk {n} × 190 mm'];assert i['dimensions']['physical']['width']['valueMm']==190;assert i['dimensions']['physical']['length']['valueMm']==n
print('PASS all 99 entries reviewed; 97 IDs preserved; mm and provenance; no inferred mounting/deck/diagonal dimensions')
runtime=tempfile.TemporaryDirectory();runtime_path=Path(runtime.name)
for filename in ['index.html','install.js','sw.js','manifest.webmanifest','icon-192.png','icon-512.png','icon-512-maskable.png']:
 (runtime_path/filename).write_bytes(subprocess.check_output(['git','show','e90a8f7:app-flow/'+filename],cwd=ROOT))
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=runtime.name));threading.Thread(target=server.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{server.server_port}/'
oldhtml=subprocess.check_output(['git','show','e90a8f7:app-flow/index.html'],cwd=ROOT).decode()
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);ctx=browser.new_context(viewport={'width':390,'height':844},has_touch=True);p=ctx.new_page();errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
 p.goto(url);p.wait_for_function('!document.body.inert');expect(p.locator('#offlineState')).to_have_text('Klar til offlinebrug',timeout=30000);p.close();p=ctx.new_page();p.on('pageerror',lambda e:errors.append(str(e)));p.goto(url);p.wait_for_function('!document.body.inert')
 for k,v in {'length':'12','depth':'8','eave':'5,10','ridge':'7','overhang':'0'}.items():p.locator(f'[data-field="{k}"]').fill(v)
 p.locator('[data-step="1"]').first.click();p.locator('[data-scenario=height]').click();p.locator('[data-action=generate]').click();expect(p.locator('#draftMessage')).to_have_text('Gemt på enheden')
 # Include an actual old drawing in the case, not just its scaffold model.
 p.locator('[data-action=sketch]').click()
 p.mouse.move(130,300);p.mouse.down();p.mouse.move(230,420,steps=8);p.mouse.up()
 drawing_read="""async()=>{const name=(await indexedDB.databases()).find(d=>d.name.startsWith('SkitseBraet-v4:')).name;const db=await new Promise((ok,fail)=>{const r=indexedDB.open(name);r.onsuccess=()=>ok(r.result);r.onerror=()=>fail(r.error)});const result=await new Promise((ok,fail)=>{const tx=db.transaction(['meta','steps']);const steps=tx.objectStore('steps').getAll();const meta=tx.objectStore('meta').get('draft');tx.oncomplete=()=>ok({steps:steps.result,cursor:meta.result?.cursor});tx.onabort=()=>fail(tx.error)});db.close();return result;}"""
 p.wait_for_function('async()=>('+drawing_read+')().then(d=>d.steps.length>0)')
 p.locator('#flowReturn').click()
 def case(page):
  value=page.frames[1].evaluate('({plan:caseEngine.active(),workflow:caseEngine.flowRead(),parts:SketchModel.bom(caseEngine.active())})')
  value['drawing']=page.evaluate(drawing_read);return value
 before=case(p)
 for file in (Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'app-flow').iterdir():
  if file.is_file():(runtime_path/file.name).write_bytes(file.read_bytes())
 p.reload();p.wait_for_function('!document.body.inert');assert case(p)==before
 def catalog(page):
  page.locator('[data-step="1"]').first.click();page.locator('#flowLevelSettings > summary').click();page.locator('#companyCatalog > summary').click();return page.locator('#companyCatalogSearch')
 search=catalog(p)
 def search_checks(page,search):
  search.fill('Ramme 80/70');row=page.locator('[data-catalog-id="'+r['id']+'"]');expect(row).to_contain_text('800 mm');expect(row).to_contain_text('uden indstik');expect(row).to_contain_text('Effektive montagemål');expect(row).to_contain_text('Mål ikke bekræftet')
  search.fill('/70');assert page.locator('[data-catalog-id]').count()==14
  search.fill('halvdæk');assert page.locator('[data-catalog-id]').count()==8;expect(page.locator('#companyCatalogResults')).to_contain_text('gulvplade');expect(page.locator('#companyCatalogResults')).to_contain_text('ståldæk')
  search.fill('Gulvplade 250/35');assert page.locator('[data-catalog-id]').count()==1
  search.fill('190');assert page.locator('[data-catalog-id]').count()==2
  expect(page.locator('#companyCatalogResults')).to_contain_text('2.500 mm');expect(page.locator('#companyCatalogResults')).to_contain_text('3.000 mm')
  search.fill('Diagonaler 203');expect(page.locator('#companyCatalogResults')).not_to_contain_text('2.030 mm')
  for width in [320,390]:
   page.set_viewport_size({'width':width,'height':844});search.fill('/70');assert page.locator('#flowRoot').evaluate('(e)=>e.scrollWidth<=e.clientWidth')
  assert case(page)==before
 search_checks(p,search)
 print('PASS mobile search: original labels, /70, half-decks and 190 mm variants; old case/model/BOM unchanged')
 with p.expect_download() as dl:p.locator('[data-action=export]').first.click()
 with tempfile.TemporaryDirectory() as tmp:
  path=Path(tmp)/'case.html';dl.value.save_as(path);fresh=browser.new_context(viewport={'width':390,'height':844},has_touch=True);fresh.set_offline(True);q=fresh.new_page();q.on('pageerror',lambda e:errors.append(str(e)));q.route('http://portable.test/',lambda r:r.fulfill(body=path.read_text(),content_type='text/html'));q.goto('http://portable.test/');q.wait_for_function('!document.body.inert');search_checks(q,catalog(q));fresh.close()
 print('PASS standalone HTML in fresh offline browser retains catalog, measurements and original case')
 expect(p.locator('#offlineState')).to_have_text('Klar til offlinebrug',timeout=30000);p.close();ctx.set_offline(True);p=ctx.new_page();p.goto(url);p.wait_for_function('!document.body.inert');assert case(p)==before;search_checks(p,catalog(p));assert not errors,errors
 print('PASS old case reopens offline unchanged; no browser script errors')
 browser.close()
server.shutdown();runtime.cleanup()
(ROOT/'tests/company-catalog-results.json').write_text(json.dumps({'status':'PASS','entries':99,'preservedIds':97,'tests':['dimension provenance and conservative unknowns','mobile search and layout','old drawing, case and BOM unchanged','standalone offline HTML','offline reopening'],'unverified':['Physical Samsung','Physical manufacturer match']},ensure_ascii=False,indent=2)+'\n')
