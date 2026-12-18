"""Full mobile journey, reconciliation and discontinued anchors on the extracted runtime."""
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright,expect
import tempfile,threading,functools,subprocess,shutil,json,sys
ROOT=Path(__file__).resolve().parents[1];APP=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT/'app-flow'
FILES=['index.html','install.js','sw.js','manifest.webmanifest','icon-192.png','icon-512.png','icon-512-maskable.png']
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pw:
 dest=Path(tmp)
 for n in FILES:(dest/n).write_bytes(subprocess.check_output(['git','show','d5ceda4:app-flow/'+n],cwd=ROOT))
 server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=tmp));threading.Thread(target=server.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{server.server_port}/'
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);ctx=browser.new_context(viewport={'width':390,'height':844},has_touch=True);p=ctx.new_page();errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:d.accept())
 def ready():p.wait_for_function('!document.body.inert && !!window.flowHost')
 def step(n):p.locator(f'[data-step="{n}"]').first.tap()
 def fill(k,v):p.locator(f'[data-field="{k}"]').fill(v)
 def model():return p.frames[1].evaluate('caseEngine.active()')
 def saved():expect(p.locator('#draftMessage')).to_have_text('Gemt på enheden')
 def clean():assert not p.locator('#flowError').inner_text(),p.locator('#flowError').inner_text()
 def add(pid,qty):
  p.locator('#assemblyPart').select_option(pid);p.locator('#assemblyQty').fill(str(qty));p.locator('[data-assembly=add]').tap();clean()
 def check_anchors(page):
  anchors=['Rør anker alu','Rør anker stål']
  options=page.locator('#assemblyPart option').all_text_contents()
  assert [name for name in options if 'anker' in name.lower() and name!='Planker M']==anchors
  page.locator('#assemblySearch').fill('anker')
  matches=page.locator('#assemblyPart option').all_text_contents()
  assert matches==anchors,matches
  page.locator('#assemblySearch').fill('')
 def totals(page=None):
  if page is None:page=p
  return {r.get_attribute('data-part-id'):int(r.locator('.part-total').inner_text()) for r in page.locator('#manualPacking tbody tr').all()}
 def check_html(path,want,want_pending):
  fresh=browser.new_context(viewport={'width':390,'height':844});fresh.set_offline(True);q=fresh.new_page();q.on('pageerror',lambda e:errors.append(str(e)));q.route('http://portable.test/',lambda r:r.fulfill(body=path.read_text(),content_type='text/html'));q.goto('http://portable.test/');q.wait_for_function('!document.body.inert');q.locator('[data-step="2"]').first.click();assert totals(q)==want;assert q.frames[1].evaluate('caseEngine.active().buildings[0].flowReview||[]')==want_pending
  assert q.frames[1].evaluate('caseEngine.active().runs')==model()['runs']
  if 'company-074' in want:expect(q.locator('#manualPacking')).to_contain_text('Bøjleanker (udgået)')
  q.locator('[data-step="1"]').first.click();check_anchors(q)
  q.locator('#assemblyPart').select_option('company-076');q.locator('#assemblyQty').fill('1')
  q.locator('[data-assembly=add]').click();q.locator('[data-step="2"]').first.click()
  assert totals(q)=={**want,'company-076':want.get('company-076',0)+1}
  if 'company-074' in want:
   q.locator('[data-step="1"]').first.click()
   for label,valid in [('Bøjleanker',False),('Andet anker',False),('Planker 3 m',True)]:
    q.locator('#assemblyPart').select_option('custom');q.locator('#assemblyName').fill(label)
    q.locator('[data-assembly=add]').click()
    assert (not q.locator('#flowError').inner_text())==valid,label
  fresh.close()
 p.goto(url);ready();expect(p.locator('#offlineState')).to_have_text('Klar til offlinebrug',timeout=30000);p.reload();ready()
 for k,v in {'name':'Gammel ankersag','length':'12','depth':'8','eave':'4,1','ridge':'6','overhang':'0'}.items():fill(k,v)
 step(1);p.locator('[data-scenario=roof]').tap();p.locator('[data-action=generate]').tap();clean();add('company-074',4);saved();old=model();oldurl=p.url
 for n in FILES:shutil.copyfile(APP/n,dest/n)
 p.reload();ready();step(2);expect(p.locator('#manualPacking')).to_contain_text('Bøjleanker (udgået)');assert totals()['company-074']==4;assert model()==old
 step(1);check_anchors(p);assert p.locator('#assemblyPart option[value="company-074"]').count()==0
 # Even a direct bridge call cannot add a retired anchor to an old case.
 assert p.frames[1].evaluate("""()=>{const r=caseEngine.active().runs[0],rows=structuredClone(r.bays[0].parts[0].added);rows.push({catalogId:'company-074',qty:1,slot:'extra'});try{caseEngine.flowSetAssembly(r.id,0,0,rows);return false;}catch{return true;}}""")
 add('company-075',2);saved();old=model();step(2);assert totals()=={'company-074':4,'company-075':2};oldtot=totals()
 # A new document can be served before the new worker has activated.
 p.wait_for_function("""async()=>{const r=await navigator.serviceWorker.getRegistration();
  return !r.installing && !r.waiting && r.active?.state==='activated' && r.active===navigator.serviceWorker.controller &&
    (await caches.keys()).includes('skitsebraet-flow-12')}""")
 expect(p.locator('#offlineState')).to_have_text('Klar til offlinebrug',timeout=30000)
 print('PASS old anchor retained, labelled discontinued, new registrations blocked; pipe anchor allowed in old case',flush=True)
 p.locator('[data-action=new]').tap();p.wait_for_url('**/?skitse=*');ready();newurl=p.url;assert newurl!=oldurl
 p.locator('[data-field=job]').select_option('other')
 for k,v in {'name':'Mobil prøvesag','length':'12','depth':'8','eave':'4,1','overhang':'0'}.items():fill(k,v)
 handle=p.locator('[data-corner="2"]');handle.scroll_into_view_if_needed();box=handle.bounding_box();x=box['x']+8;y=box['y']+8;cd=ctx.new_cdp_session(p)
 cd.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]});cd.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x+15,'y':y+10}]});assert p.locator('[data-field=length]').input_value()!='12';cd.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
 step(1);expect(p.locator('[data-field=\"selected.1\"]')).to_be_visible()
 for i in [1,2,3]:p.locator(f'[data-field="selected.{i}"]').uncheck()
 fill('sides.0.manual','3;2,5;2');fill('sides.0.target','4');p.locator('#flowLevelSettings > summary').tap();p.locator('[data-scenario=roof]').tap();p.locator('[data-action=generate]').tap();clean()
 check_anchors(p)
 expect(p.locator('.assembly-context')).to_contain_text('fag 1 · 3 m')
 # Hand-counted expected totals: narrow 190 mm decks and /35 halves remain distinct.
 for pid,q in [('company-099',2),('company-016',3),('company-075',4)]:add(pid,q)
 p.locator('#assemblyBay').select_option('1');p.locator('#assemblyLevel').select_option('1')
 expect(p.locator('.assembly-context')).to_contain_text('Niveau 2')
 for pid,q in [('company-098',5),('company-017',6),('company-025',7),('company-076',8)]:add(pid,q)
 # Fix an incorrect anchor quantity directly without removing/re-adding the component.
 p.locator('[aria-label="Ret Rør anker stål"]').tap();p.locator('#assemblyQty').fill('9');p.locator('[data-assembly=add]').tap();clean()
 expected={'company-099':2,'company-016':3,'company-075':4,'company-098':5,'company-017':6,'company-025':7,'company-076':9}
 step(2);assert totals()==expected,(totals(),expected)
 print('PASS full touch journey, two bays and levels, inline correction, seven hand-counted variants',flush=True)
 counted=expected.copy()
 with p.expect_download() as dl:p.locator('[data-action=export]').first.tap()
 complete=dest/'complete.html';dl.value.save_as(complete);check_html(complete,expected,[])
 # A building-only dimension change must preserve unaffected manual bays.
 step(0);fill('depth','9');step(1);p.locator('[data-action=generate]').tap();clean();assert not model()['buildings'][0].get('flowReview');step(2);assert totals()==expected
 # Length change: move only affected bay choices to persisted review, keeping the others.
 step(1);p.locator('#assemblyBay').select_option('0');p.locator('#assemblyLevel').select_option('0');p.locator('#assemblyPanel details > summary').first.tap();p.locator('#assemblyLength').select_option('2.5');p.locator('[data-assembly=resize]').tap();clean()
 pending=model()['buildings'][0]['flowReview'];assert len(pending)==3;assert {x['part']['catalogId'] for x in pending}=={'company-099','company-016','company-075'}
 step(2);assert totals()=={k:v for k,v in expected.items() if k not in ['company-099','company-016','company-075']};expect(p.locator('#assemblyReview')).to_contain_text('ikke medregnet')
 before_close=model()['runs']
 assert all(x['from']==dict(side='Side A',bay=1,length=3,level=1,elevation=2) and x['part']['qty']==expected[x['part']['catalogId']] for x in pending)
 assert {a['catalogId']:a['qty'] for a in before_close[0]['bays'][1]['parts']['1']['added']}==totals()
 # Review survives closing and reopening offline before a decision is made.
 saved();expect(p.locator('#offlineState')).to_have_text('Klar til offlinebrug',timeout=30000);p.close();ctx.set_offline(True);p=ctx.new_page();p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:d.accept());p.goto(newurl);ready();assert model()['buildings'][0].get('flowReview')==pending,(p.url,model()['buildings'][0]['name'],model()['buildings'][0].get('flowReview'));assert model()['runs']==before_close
 # Export unresolved items too; these cannot disappear outside the online app.
 step(2)
 with p.expect_download() as dl:p.locator('[data-action=export]').first.tap()
 unresolved=dest/'unresolved.html';dl.value.save_as(unresolved)
 check_html(unresolved,totals(p),pending)
 step(1)
 # Explicitly keep two affected parts on the selected changed bay, explicitly discard one.
 for x in pending:
  action='discard' if x['part']['catalogId']=='company-016' else 'place'
  p.locator(f'[data-review="{x["id"]}"][data-assembly="{action}"]').tap();clean()
 expected.pop('company-016');step(2);assert totals(p)==expected
 # Removing the first bay must keep the next bay's two-level choices despite its new index.
 step(1);p.locator('#assemblyBay').select_option('0');p.locator('#assemblyPanel details > summary').first.tap();p.locator('[data-assembly=deleteBay]').tap();clean()
 pending=model()['buildings'][0]['flowReview'];assert len(pending)==2;step(2);assert totals(p)=={k:v for k,v in expected.items() if k not in ['company-099','company-075']}
 step(1)
 # The old second bay is now first; retained items must exist exactly once on level 2.
 assert len(model()['runs'][0]['bays'][0]['parts']['1']['added'])==4
 for x in pending:p.locator(f'[data-review="{x["id"]}"][data-assembly="discard"]').tap()
 clean();step(2);expected.pop('company-099');expected.pop('company-075');assert totals(p)==expected
 print('PASS dimension change, changed length, bay removal, persisted review, explicit placement/removal and no double counting',flush=True)
 # Recalculating twice must not duplicate retained rules.
 step(1);p.locator('[data-action=generate]').tap();clean();p.locator('[data-action=generate]').tap();clean();step(2);assert totals(p)==expected
 for w in [320,390,430]:
  p.set_viewport_size({'width':w,'height':844});assert p.locator('#flowRoot').evaluate('(e)=>e.scrollWidth<=e.clientWidth')
 step(1);p.set_viewport_size({'width':390,'height':844});p.locator('#assemblyPanel').scroll_into_view_if_needed();p.screenshot(path='/tmp/mobile-choices.png');step(2)
 with p.expect_download() as dl:p.locator('[data-action=export]').first.tap()
 exported=dest/'final.html';dl.value.save_as(exported);check_html(exported,expected,[]);saved();newmodel=model()
 p.goto(oldurl);ready();assert model()==old;step(2);assert totals(p)==oldtot
 with p.expect_download() as dl:p.locator('[data-action=export]').first.tap()
 legacy=dest/'legacy.html';dl.value.save_as(legacy);check_html(legacy,oldtot,[])
 p.goto(newurl);ready();assert model()==newmodel;step(2);assert totals(p)==expected
 assert not errors,errors
 print('PASS mobile widths, two isolated cases, offline reopening and matching portable HTML totals',flush=True)
 browser.close();server.shutdown()
(ROOT/'tests/mobile-choices-results.json').write_text(json.dumps({'status':'PASS','application':'skitsebraet-flow-12','handCount':counted,'oldAnchors':oldtot,'exportChecks':['complete runs including placements','unresolved list including quantities and origin','edited HTML offline','legacy ID and label'],'base':'d5ceda4','checks':['realistic touch journey and corner drag','two bays and two levels','inline correction','hand-counted distinct 190mm and /35 variants','both pipe anchors','old discontinued anchor retained; new blocked','dimension/length/removal reconciliation','persisted unresolved choices and explicit decisions','repeated recalculation without duplication','two cases isolated','offline reopen','resolved and unresolved HTML export'],'mobileWidths':[320,390,430],'physicalSamsung':'unverified','directAndroidHtml':'unverified','physicalPrint100Percent':'unverified'},indent=2)+'\n')
