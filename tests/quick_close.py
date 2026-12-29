"""Closing Quick sketch must not interfere with subsequent navigation."""
import mobile as ui
from mobile import eng, expect, loc, ok, ready, saved, step, sync_playwright, tap, url
from quick_fixture import legacy_side
from runtime import CHROMIUM


def preview():
    tap('#qAdd')
    tap('[data-job=facade]')
    for key, value in [('Length','13'), ('Height','9'), ('Floors','5')]:
        loc('#quick'+key).fill(value)
    tap('#quickForm button.primary')
    expect(loc('#quickResult')).to_be_visible()


def cancel(next_button=None, touch_pack=False):
    # close() queues a later close event. Exercise both real taps and the
    # exact race: run the next action during the same click, after close().
    loc('#quickSketch').evaluate("""(dialog, next) => {
        window.closeDelivered = new Promise(resolve =>
            dialog.addEventListener('close', () => resolve(true), {once:true}));
        if (next) dialog.addEventListener('click', () => {
            if (dialog.open) throw Error('Expected cancel to close the dialog');
            document.querySelector(next).click();
        }, {once:true});
    }""", next_button)
    tap('#quickCancel')
    if touch_pack:
        step(2)
    assert ui.p.evaluate('window.closeDelivered')


def exercise(width):
    p=ui.p
    p.goto(url)
    ready(p)
    ui.fill(name='Lukketest')
    p.evaluate("""side=>flowHost.saveQuick(side, [
        {key:'deck:3000', label:'Heldæk 3 m', qty:7}
    ])""", legacy_side())
    saved()
    before=eng('caseEngine.snapshot()')
    assert before['quickPacked'][0]['qty']==7

    for _ in range(3):
        for same_click in (True,False):
            tap('#openQuickSketch')
            preview()
            if same_click:
                cancel('nav [data-step="2"]')
            else:
                cancel(touch_pack=True)
            expect(loc('nav [aria-pressed=true]')).to_have_text('3. Pakning')
            expect(loc('#packOverview')).to_be_visible()
            expect(loc('#quickSketch')).to_have_count(0)
            assert eng('caseEngine.snapshot()')==before
            step(0)
    assert not ui.errors, (width,ui.errors)
    ok(f'{width}px · 3 same-click transitions and 3 touch pairs, packing active, no dialog or errors, case unchanged')

    # Open a second dialog before the first close event arrives. Its controls
    # must be bound to the new dialog, including the side picker and preview.
    tap('#openQuickSketch')
    cancel('#openQuickSketch')
    expect(p.locator('#quickSketch')).to_have_count(1)
    preview()
    cancel()
    expect(loc('#quickSketch')).to_have_count(0)
    expect(loc('nav [aria-pressed=true]')).to_have_text('1. Bygning')
    assert eng('caseEngine.snapshot()')==before
    ok(f'{width}px · immediate reopening and normal preview cancellation')

    p.goto(url+'?vis=skitse')
    preview()
    previous=loc('#quickSketch').element_handle()
    cancel()
    expect(loc('#quickResume')).to_be_visible()
    current=loc('#quickSketch').element_handle()
    # A stale close must neither navigate nor replace the dedicated side menu.
    previous.evaluate("dialog=>dialog.dispatchEvent(new Event('close'))")
    expect(p.locator('#quickSketch')).to_have_count(1)
    assert current.evaluate('dialog=>dialog.isConnected && dialog.open')
    assert eng('caseEngine.snapshot()')==before
    tap('#quickCancel')
    expect(loc('#caseRows')).to_contain_text('Lukketest')
    expect(loc('#quickSketch')).to_have_count(0)
    assert not ui.errors,ui.errors
    ok(f'{width}px · dedicated preview back to sides, stale close ignored, then case list')


with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=CHROMIUM,args=['--no-sandbox'])
    for width in (320,360):
        ui.p=browser.new_page(has_touch=True,is_mobile=True,viewport={'width':width,'height':800})
        exercise(width)
        ui.p.close()
    browser.close()
