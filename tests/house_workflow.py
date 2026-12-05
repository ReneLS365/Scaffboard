"""Exercise house heights, facade selection and the 3D camera in the integrated editor."""
from functools import partial
from threading import Thread
from playwright.sync_api import sync_playwright, expect
from baseline import ROOT, LocalHandler, ThreadingHTTPServer, click, open_board
from phase4 import PLAN
import json

server = ThreadingHTTPServer(('127.0.0.1', 0), partial(LocalHandler, directory=str(ROOT)))
Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path='/usr/bin/chromium')
    context = browser.new_context(viewport={'width': 1200, 'height': 900}, service_workers='block', reduced_motion='reduce')
    page = context.new_page()
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    open_board(page, f'http://127.0.0.1:{server.server_port}/app/')
    click(page, '#caseButton')
    page.locator('#casePlanFile').set_input_files({'name':'house.json', 'mimeType':'application/json', 'buffer':json.dumps(PLAN).encode()})
    page.wait_for_function("document.querySelector('#scaffoldFrame').contentWindow.caseEngine.snapshot()?.projects.length===1")
    click(page, '#caseScaffold')
    editor = page.frames[1]
    click(editor, '[data-act="quickHouse"]')
    click(editor, 'summary:has-text("Fælles højder for huset")')
    editor.locator('#commonEave').fill('3,45')
    editor.locator('#commonRidge').fill('5,80')
    click(editor, '[data-pcmd="applyheights"]')
    for i in range(len(PLAN['buildings'][0]['sides'])):
        assert editor.locator(f'[data-allside="{i}"][data-k="h0"]').input_value() == '3,45'
        assert editor.locator(f'[data-allside="{i}"][data-k="h1"]').input_value() == '3,45'
    click(editor, '[data-pcmd="wsave"]')
    data = editor.evaluate('caseEngine.active()')
    for side in data['buildings'][0]['sides']:
        assert side['h0'] == side['h1'] == 3.45
        if side['kind'] == 'gable': assert side['ridge'] == 5.8
    click(editor, '[data-view="plan"]')
    point = editor.evaluate("""() => {
      const p=caseEngine.active(), b=p.buildings[0], v=BuildingPlan.vertices(b), s=b.sides.findIndex(x=>x.on);
      const box=document.querySelector('#drawing').getBoundingClientRect();
      const camera=SketchDrawing.fit(p,box.width,box.height);
      const pos=SketchDrawing.toScreen(camera,box.width,box.height,[(v[s][0]+v[s+1][0])/2,(v[s][1]+v[s+1][1])/2]);
      return {x:box.x+pos[0],y:box.y+pos[1],id:b.sides[s].id};
    }""")
    # Frame coordinates are relative to its viewport, while mouse coordinates are page-relative.
    rect=page.locator('#scaffoldFrame').bounding_box()
    page.mouse.click(rect['x']+point['x'],rect['y']+point['y'])
    expect(editor.locator('[data-view="front"]')).to_have_attribute('aria-pressed', 'true')
    assert editor.evaluate('caseEngine.active().selected') == point['id']
    click(editor, '[data-view="iso"]')
    roof = editor.evaluate("""() => {
      const p=caseEngine.active(), b=BuildingPlan.create('Parcelhus');
      p.buildings=[b]; p.runs=[]; p.view='iso';
      const canvas=document.createElement('canvas');canvas.width=800;canvas.height=600;
      const ctx=canvas.getContext('2d'), fill=ctx.fill.bind(ctx);let planes=0;
      ctx.fill=function(...args){if(this.fillStyle==='rgba(151, 133, 117, 0.66)')planes++;return fill(...args)};
      SketchDrawing.render(ctx,800,600,p,SketchDrawing.fit(p,800,600));
      const valid=planes;planes=0;b.sides[1].ridge+=1;
      SketchDrawing.render(ctx,800,600,p,SketchDrawing.fit(p,800,600));
      return {valid, invalid:planes};
    }""")
    assert roof == {'valid': 2, 'invalid': 0}, roof
    assert editor.evaluate("caseEngine.active().view") == 'iso'
    click(editor, '[data-work="camera"]')
    click(editor, '[data-work="cam-free"]')
    before = editor.evaluate('caseEngine.active().orbit')
    canvas = editor.locator('#drawing').bounding_box()
    page.mouse.move(canvas['x'] + canvas['width'] / 2, canvas['y'] + canvas['height'] / 2)
    page.mouse.down()
    page.mouse.move(canvas['x'] + canvas['width'] / 2 + 80, canvas['y'] + canvas['height'] / 2 + 30, steps=6)
    page.mouse.up()
    assert editor.evaluate('caseEngine.active().orbit') != before
    click(page, '#backToDrawing')
    expect(page.locator('#draftMessage')).to_have_text('Gemt på enheden')
    page.reload()
    expect(page.locator('body')).not_to_have_attribute('inert','')
    click(page, '#caseButton'); click(page, '#caseScaffold')
    restored=page.frames[1].evaluate('caseEngine.active()')
    assert restored['buildings'][0]['sides'] == data['buildings'][0]['sides']
    assert not errors, errors
    print('PASS husmål, fælles højder, facadevalg, 3D og genåbning')
    fresh = browser.new_context(viewport={'width': 1200, 'height': 900}, service_workers='block', reduced_motion='reduce')
    page = fresh.new_page()
    open_board(page, f'http://127.0.0.1:{server.server_port}/app/')
    click(page, '#caseButton'); click(page, '#caseScaffold')
    editor = page.frames[1]
    click(editor, '[data-act="quickHouse"]')
    editor.locator('[data-dimfield="w"]').fill('12,30')
    editor.locator('[data-dimfield="d"]').fill('8,40')
    click(editor, '[data-pcmd="wnext"]')
    assert editor.locator('[data-allside="0"][data-k="length"]').input_value() == '12,3'
    assert editor.locator('[data-allside="1"][data-k="length"]').input_value() == '8,4'
    click(editor, 'summary:has-text("Fælles højder for huset")')
    editor.locator('#commonEave').fill('3,20')
    editor.locator('#commonRidge').fill('5,60')
    click(editor, '[data-pcmd="applyheights"]')
    click(editor, '[data-pcmd="wnext"]')
    click(editor, '[data-pcmd="wsave"]')
    house=editor.evaluate('caseEngine.active().buildings[0]')
    assert [s['length'] for s in house['sides']] == [12.3,8.4,12.3,8.4]
    assert all(s['h0']==s['h1']==3.2 for s in house['sides'])
    assert [s['ridge'] for s in house['sides'] if s['kind']=='gable'] == [5.6,5.6]
    print('PASS nyt parcelhus med eksakte mål og to gavle')
    fresh.close()
    browser.close()
server.shutdown()
