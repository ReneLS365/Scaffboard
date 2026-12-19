"""One case and one active location through the mobile scaffold previews."""
import base64
import os
from pathlib import Path
from runtime import CHROMIUM
import mobile as ui
from mobile import (act, add, cell, download, eng, errors, expect, field, fill, generate,
                    layout, loc, ok, ready, runs, saved, step, sync_playwright, tap, totals, url)

TOTALS = {30: 1, 45: 1, 99: 2, 75: 5}
BASELINE = os.getenv('SKITSE_BASELINE') == '1'

def capture(name):
    if shots := os.getenv('SKITSE_SHOTS'):
        ui.p.screenshot(path=str(Path(shots)/f'{name}.png'))

def capture_export():
    # Render the same fixture with the report options for comparison with main.
    for name in ['plan','front','iso']:
        png = eng("""(() => {
            const p=caseEngine.active(), canvas=document.createElement('canvas');
            p.view='"""+name+"""';
            canvas.width=750;canvas.height=580;
            SketchDrawing.render(canvas.getContext('2d'),750,580,p,
                SketchDrawing.fit(p,750,580,{export:true}),
                {grid:true,dims:true,labels:true,scale:true});
            return canvas.toDataURL();
        })()""")
        (Path(os.environ['SKITSE_SHOTS'])/f'export-{name}.png').write_bytes(base64.b64decode(png.split(',')[1]))

def register(pid=None, edit=None, **values):
    if edit is not None:
        tap(f'[data-assembly=edit][data-index="{edit}"]')
    else:
        loc('#assemblyPart').select_option(f'company-{pid:03d}')
        loc('#assemblyQty').fill('1')
    tap('#partOptions summary')
    for key, value in values.items():
        control = loc('#'+key)
        if key in ['deckSeat','consoleDirection']:
            control.select_option(value)
        else:
            control.fill(str(value))
    act('add')
    saved()

def side(text):
    tap('[data-view=side]')
    expect(loc('#wallDistance')).to_have_text(text)

def back():
    tap('#backToDrawing')
    ui.p.wait_for_function("!document.body.classList.contains('flow-preview')")

def snapshot():
    return eng('caseEngine.snapshot()')

def preview_history():
    # The focused native frame receives desktop shortcuts even on a touch device.
    def shortcut(key):
        tap('[data-view=plan]')
        current = eng('caseEngine.active()')
        loc('#scaffoldFrame').focus()
        ui.p.keyboard.press(key)
        assert eng('caseEngine.active()') == current, key
        back()

    before = runs()
    shortcut('Control+z')
    tap('[data-action=undo]')
    assert len(runs()[0]['bays'][1]['parts']['1']['added']) == 2
    shortcut('Control+y')
    tap('[data-action=redo]')
    assert runs() == before
    ok('preview shortcuts left the actual undo and redo steps intact')

def check_views(width):
    ui.p.set_viewport_size(dict(width=width,height=780))
    layout()
    saved()
    before=snapshot()
    original=eng('caseEngine.active()')
    tap('[data-view=plan]')
    for index,name in enumerate(['plan','front','side','iso','side','plan']):
        tap('[data-flow-view='+name+']')
        expect(loc('#viewLocation')).to_have_text('Side A · fag 2 · niveau 2')
        expect(loc('[data-flow-view='+name+']')).to_have_attribute('aria-pressed','true')
        assert loc('#scaffoldDialog').evaluate('e=>e.scrollWidth<=e.clientWidth')
        assert eng('caseEngine.active().selected')==original['runs'][0]['id']
        if name=='side':
            expect(loc('#wallDistance')).to_have_text('100 mm')
            expect(loc('[data-seat=in]')).to_be_visible()
            assert loc('#sideElevation').evaluate('e=>e.scrollWidth<=e.clientWidth')
            if not BASELINE:
                for key,label in [('diagonal','Diagonal · 1 stk.'),('consoleIn','Konsol ind · 1 stk.'),
                                  ('anchor','Røranker · 2 stk.')]:
                    expect(loc(f'[data-part={key}]')).to_have_text(label)
                    expect(loc(f'[data-part={key}] .part-icon path')).to_be_visible()
                expect(loc('.end-registrations')).to_contain_text('præcise placering er ikke registreret')
                assert not loc('.end-sheet > svg [data-part=anchor]').count()
                assert loc('[data-seat=in]').bounding_box()['y'] < loc('.end-registrations').bounding_box()['y']
        else:
            assert eng('caseEngine.active().view')==name
            if not BASELINE:
                ui.p.frames[1].wait_for_function("""() => {
                    const c=document.querySelector('#drawing'), g=c.getContext('2d');
                    const pixels=g.getImageData(0,0,c.width,c.height).data;
                    const expected=new Set([0x006450,0x824611,0x72316e]);
                    for(let i=0;i<pixels.length&&expected.size;i+=4)
                      expected.delete(pixels[i]*65536+pixels[i+1]*256+pixels[i+2]);
                    return !expected.size;
                }""")
        if name=='iso':
            canvas=loc('#scaffoldFrame').bounding_box()
            px=canvas['width']/2; py=canvas['y']+canvas['height']/2
            ui.p.mouse.move(px,py);ui.p.mouse.down();ui.p.mouse.move(px+65,py+20,steps=6);ui.p.mouse.up()
            assert eng('caseEngine.active().orbit')!=325
        ui.p.wait_for_timeout(240)
        assert snapshot()==before
        if index < 4:
            capture(f'{width}-{name}')
        if not BASELINE and name=='side' and index==2:
            grayscale=ui.p.add_style_tag(content='#scaffoldDialog{filter:grayscale(1)}')
            capture(f'{width}-side-gray')
            grayscale.evaluate('e=>e.remove()')
    back()
    assert eng('caseEngine.active()')==original and snapshot()==before
    step(2);totals(TOTALS);step(1)
    ok(f'{width}px touch, same selection through plan/front/end/free 3D, unchanged saved project and totals')

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=CHROMIUM,args=['--no-sandbox'])
    context=browser.new_context(has_touch=True,is_mobile=True,viewport={'width':360,'height':780},device_scale_factor=2)
    ui.p=context.new_page();ui.p.goto(url);ready(ui.p)
    field('job').select_option('facade');fill(name='Prøve',length=12,depth=8,eave=4,overhang=0)
    step(1);fill(work=4)
    tap('details:has([data-field="settings.gap"]) > summary')
    fill(**{'settings.gap':'0,45'})
    tap('#flowLevelSettings > summary');fill(**{'bosta.sections':'2;2','bosta.target':'4'})
    generate();cell(1,1);add(75,3);cell(2,2)
    register(45,assemblyConsole=350,consoleDirection='in')
    side('Mangler mål');expect(loc('#sideElevation')).to_contain_text('Ind mod mur')
    assert not ui.p.locator('[data-seat]').count()
    back()
    register(99,deckSeat='frame',deckInset=0,deckWidth=190)
    side('450 mm');expect(loc('#sideElevation')).to_contain_text('Intet konsoldæk')
    assert not ui.p.locator('[data-seat=in]').count()
    back()
    register(99,deckSeat='in',deckInset=0,deckWidth=190)
    preview_history()
    add(30,1);add(75,2)
    if os.getenv('SKITSE_SHOTS'):
        capture_export()
    check_views(360);check_views(320)
    original=snapshot()
    step(2);content=download();step(1)
    register(edit=2,wallShift=100)
    side('Kontakt · 0 mm');back()
    register(edit=2,wallShift=150)
    side('Overlap · 50 mm');back()
    register(edit=2,wallShift=-50)
    side('150 mm');back()
    register(edit=2,deckInset='')
    side('Mangler mål');back()
    register(edit=2,deckInset=0)
    register(edit=0,consoleDirection='')
    side('Mangler mål');back()
    register(edit=0,consoleDirection='out')
    register(edit=2,deckSeat='out',deckInset=0,wallShift=0)
    side('450 mm');expect(loc('[data-support=out]')).to_be_visible()
    expect(loc('#sideElevation')).to_contain_text('Ud fra mur');back()
    ok('no implicit deck, inward/outward, nearest edge, offset, contact, overlap, missing measurement')
    tap('#assemblyPanel details > summary');act('deleteBay')
    expect(loc('#assemblyPanel')).to_contain_text('findes ikke længere')
    assert not ui.p.locator('.bay-grid [aria-pressed=true]').count()
    tap('[data-view=plan]');expect(loc('#scaffoldDialog')).not_to_be_visible()
    cell(1,1);step(2);totals({75:3})
    ok('deleted bay did not select its neighbour')
    offline=browser.new_context(offline=True,has_touch=True,viewport={'width':320,'height':780})
    ui.p=offline.new_page()
    ui.p.route('https://empty.test/',lambda r:r.fulfill(body='<!doctype html>',content_type='text/html'))
    ui.p.goto('https://empty.test/')
    ui.p.goto(ui.p.evaluate("s=>URL.createObjectURL(new Blob([s],{type:'text/html;charset=utf-8'}))",content.decode()))
    ready(ui.p);step(1);cell(2,2)
    assert runs()==original['projects'][0]['runs']
    side('100 mm');back()
    register(edit=2,deckInset=20)
    side('120 mm');back()
    step(2);totals(TOTALS)
    assert not errors,errors
    ok('standalone offline HTML reopened, edited and counted')
    step(1)
    tap('#flowLevelSettings > summary')
    fill(**{'bosta.sections':'2;1;2','bosta.target':'5'})
    generate()
    expect(loc('#assemblyPanel')).to_contain_text('findes ikke længere')
    assert not ui.p.locator('.bay-grid [aria-pressed=true]').count()
    ok('old elevation missing after regeneration, no neighbour selected')
    browser.close()
