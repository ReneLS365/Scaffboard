exec(open(__file__.replace('bosta_control.py','measure_flow.py')).read().split('with sync_playwright()')[0])
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);c=b.new_context(viewport={'width':390,'height':844});p=c.new_page();errs=[];p.on('pageerror',lambda e:errs.append(str(e)));p.goto(f'http://127.0.0.1:{s.server_port}/');p.wait_for_function('!document.body.inert')
 for k,v in {'length':'12','depth':'8','eave':'5,10','ridge':'7','overhang':'0'}.items():p.locator(f'[data-field="{k}"]').fill(v)
 p.locator('[data-field=centered]').check()
 p.locator('[data-step="1"]').first.click();expect(p.locator('#companyCatalog')).to_contain_text('Ramme 80/70');expect(p.locator('#companyCatalog')).to_contain_text('Gulvplade 250/35');p.locator('#flowLevelSettings > summary').click();p.locator('[data-scenario=roof]').click();p.locator('[data-field="bosta.sections"]').fill('0,66;2;2');p.locator('[data-field="bosta.target"]').fill('5');p.locator('[data-action=generate]').click();assert not p.locator('#flowError').inner_text(),p.locator('#flowError').inner_text()
 rr=p.frames[1].evaluate('caseEngine.active().runs');assert all(r['bays'][0]['ys']==[.66,2.66,4.66] for r in rr)
 assert p.frames[1].evaluate('caseEngine.active().buildings[0].bosta.source') is None
 assert p.frames[1].evaluate('SketchModel.bom(caseEngine.active()).length')==0
 # A document reference or the company catalog cannot turn a control case into approved assembly.
 assert p.frames[1].evaluate('''() => {const copy=caseEngine.snapshot();copy.projects[0].buildings[0].bosta.source={id:'bosta70-de-2024-09',approved:true};try{caseEngine.validateCase(copy);return false;}catch{return true;}}''')
 p.locator('#flowLevelSettings > summary').click();p.locator('#companyCatalog > summary').click()
 assert p.locator('#companyCatalog li[data-catalog-id]').count()==99
 for summary in p.locator('#companyCatalogResults > details > summary').all():summary.click()
 for width in [320,390]:
  p.set_viewport_size({'width':width,'height':844});assert p.locator('#flowRoot').evaluate('(e)=>e.scrollWidth<=e.clientWidth')
 p.locator('#companyCatalog > summary').click()
 expect(p.locator('#flowRoot')).to_contain_text('AuV 2046 DE 2024-09-16')
 assert all(r['controlLevels'][0]['role']=='assembly' and r['rails'] for r in rr)
 for v in ['front','iso']:
  p.locator(f'[data-view={v}]').first.click();p.locator('#backToDrawing').click()
 p.locator('[data-step="2"]').first.click();expect(p.locator('#flowRoot')).to_contain_text('afvigelse -0,34 m');expect(p.locator('#flowRoot')).to_contain_text('Til faglig afklaring')
 with p.expect_download() as dl:p.locator('[data-action=export]').first.click()
 import tempfile
 with tempfile.TemporaryDirectory() as tmp:
  path=Path(tmp)/'case.html';dl.value.save_as(path);f=b.new_context();f.set_offline(True);q=f.new_page();q.route('http://portable.test/',lambda r:r.fulfill(body=path.read_text(),content_type='text/html'));q.goto('http://portable.test/');q.wait_for_function('!document.body.inert');q.locator('[data-step="1"]').first.click();expect(q.locator('#companyCatalog')).to_contain_text('Ramme 80/70');assert q.frames[1].evaluate('caseEngine.active().runs[0].bays[0].ys')==[.66,2.66,4.66];f.close()
 assert not errs,errs
 print('PASS explicit Bosta control chain, three levels, unchanged assembly guards, -0.34m discrepancy, zero unverified BOM quantities, forged source rejected, 99 company entries, mobile layout and offline HTML')
 b.close()
s.shutdown()
