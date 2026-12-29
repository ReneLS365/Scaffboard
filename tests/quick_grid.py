"""Creation, locked levels and direct touch editing in the fitted grid."""
import os
from pathlib import Path

import mobile as ui
from mobile import eng, expect, field, layout, loc, ok, ready, saved, sync_playwright, tap, url
from runtime import CHROMIUM


def capture(label):
    layout()
    for selector in ('#quickSketch','#qDock','#qLevels'):
        if loc(selector).count():
            assert loc(selector).evaluate('e=>e.scrollWidth<=e.clientWidth'),selector
    if folder := os.getenv('SKITSE_SHOTS'):
        ui.p.screenshot(path=str(Path(folder)/f'after-{width}-{label}.png'))


def start(job,length,top,floors):
    expect(loc('#quickLength')).to_be_hidden()
    expect(ui.p.locator('#qPurpose button')).to_have_text(['Tagudskiftning','Omfugning'])
    capture('purpose')
    tap(f'[data-job={job}]')
    for key,value in [('Length',length),('Height',top),('Floors',floors)]:
        loc('#quick'+key).fill(str(value))
    tap('#quickForm button.primary')
    tap('#quickChoose')
    fields=ui.p.locator('[data-level-id]')
    expect(fields).to_have_count(floors)
    roles=fields.evaluate_all('els=>els.map(e=>e.value)')
    assert roles==(['work']*floors if job=='facade' else ['assembly']*(floors-1)+['work'])
    capture('levels'+str(length))


def fit(n,levels):
    expect(ui.p.locator('#qBoard [data-row]')).to_have_count(n*levels)
    assert loc('#qBoard').evaluate("""b=>{
        const r=b.getBoundingClientRect();
        return r.top>=0 && r.bottom<=innerHeight && b.scrollWidth===b.clientWidth &&
            b.scrollHeight===b.clientHeight && [...b.querySelectorAll('button')].every(e=>{
                const c=e.getBoundingClientRect();
                return c.width>0 && c.height>0 && c.left>=r.left-.1 && c.top>=r.top-.1 &&
                    c.bottom<=r.bottom+.1 && c.right<=r.right+.1;
            });
    }""")
    expect(loc('#qMinus')).to_be_disabled()


def interrupted():
    tap('#qMulti')
    tap('[data-row="1"][data-col="4"]')
    cdp=ui.p.context.new_cdp_session(ui.p)
    for event,col in [('touchStart',0),('touchMove',3)]:
        r=loc(f'[data-row="0"][data-col="{col}"]').bounding_box()
        point=dict(x=r['x']+r['width']/2,y=r['y']+r['height']/2)
        cdp.send('Input.dispatchTouchEvent',dict(type=event,touchPoints=[point]))
    expect(loc('[data-batch=brace]')).to_have_text('Tilføj diagonal · 5 felter')
    capture('multi')
    cdp.send('Input.dispatchTouchEvent',dict(type='touchCancel',touchPoints=[]))
    cdp.detach()
    expect(loc('#qCount')).to_have_text('1 valgt')
    expect(loc('[data-row="1"][data-col="4"]')).to_have_attribute('aria-pressed','true')
    tap('#qMulti')


def roles():
    tap('[data-role="0"]')
    expect(loc('[data-role="0"]')).to_have_text('A1')
    expect(loc('#qUndo')).to_be_disabled()
    for apply in [False,True]:
        tap('#qPoint summary')
        tap('#qEditLevels')
        for i in [0,2]:
            ui.p.locator('[data-level-id]').nth(i).select_option('assembly')
        expect(loc('#qRoleChanges')).to_have_text('Ændres · 1,00 m, 5,00 m')
        tap('#qLock' if apply else '#qCancelLevels')
        if apply:
            expect(ui.p.locator('[data-role]')).to_have_text(['A9','A7','M5','A3','M1'])
            tap('#qUndo')
        expect(loc('#qUndo')).to_be_disabled()
        expect(ui.p.locator('[data-role]')).to_have_text(['A9','A7','A5','A3','A1'])
    tap('#qExtras summary')
    loc('#qAnchors').fill('7')
    loc('#qAnchors').blur()
    tap('[data-role="1"]')
    tap('[data-role="0"]')
    expect(ui.p.locator('#qAnchors')).to_have_count(1)
    expect(loc('#qManual #qAnchors')).to_have_value('7')
    expect(loc('#qPanel #qAnchors')).to_have_count(0)
    tap('#qExtras summary')


def counts():
    tap('#qMaterials')
    result=loc('#qLines').inner_text()
    tap('#qCloseList')
    return result


def exercise(length,top,floors,n):
    p=ui.p
    tap('#qAdd')
    start('facade',length,top,floors)
    tap('#qLock')
    fit(n,floors)
    capture('grid'+str(length))
    if length==34:
        roles()
    tap('#qSave')
    before=eng('caseEngine.quickRead()')
    totals=counts()
    side=before if length==34 else before['sides'][-1]
    assert side['job']=='facade'
    if length==34:
        assert side['levels'][0]['anchors']['qty']==7
    p.locator('[data-side-action=edit]').last.tap()
    last=f'[data-row="0"][data-col="{n-1}"]'
    tap(last)
    expect(loc(last)).to_have_attribute('aria-pressed','true')
    fit(n,floors)
    for scope,count in [('bay',floors),('level',n),('side',n*floors),('cell',1)]:
        loc('#qScope').select_option(scope)
        expect(p.locator('.q-scope')).to_have_count(count)
    tap('[data-part=brace]')
    expect(loc(last+' .brace')).to_be_visible()
    capture('last'+str(length))
    interrupted()
    p.set_viewport_size(dict(width=740,height=width))
    fit(n,floors)
    p.set_viewport_size(dict(width=width,height=740))
    fit(n,floors)
    expect(loc(last+' .brace')).to_be_visible()
    assert eng('caseEngine.quickRead()')==before
    tap('#qUndo')
    expect(loc('#qUndo')).to_be_disabled()
    expect(p.locator('#qBoard .brace')).to_have_count(0)
    tap('#qPlus')
    layout()
    tap('#qMinus')
    fit(n,floors)
    tap('#qSave')
    expect(loc('#qMaterials')).to_be_visible()
    assert eng('caseEngine.quickRead()')==before and counts()==totals
    p.locator('[data-side-action=edit]').last.tap()
    tap(last)
    tap('[data-part=brace]')
    tap('#qSave')
    expect(loc('#qMaterials')).to_be_visible()
    after=eng('caseEngine.quickRead()')
    changed=after if length==34 else after['sides'][-1]
    for level in changed['levels']:
        assert [(part['kind'],part['bay']) for part in level['parts']]==[('brace',side['bays'][-1]['id'])]
    tap('#qRevert')
    assert counts()==totals and eng('caseEngine.quickRead()')==before
    ok(f'{width}px · {length}m, {n} bays × {floors} levels, final ID, interrupted touch, rotation, undo, totals')


with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=CHROMIUM,args=['--no-sandbox'])
    for width in (320,360):
        ui.p=browser.new_page(viewport=dict(width=width,height=740),has_touch=True,is_mobile=True)
        ui.p.goto(url)
        ready(ui.p)
        field('job').select_option('other')
        saved()
        original=eng('caseEngine.snapshot()')
        assert original['workflow']['input']['job']=='other'
        tap('#openQuickSketch')
        start('roof',12,5,3)
        tap('#qCancelLevels')
        tap('#quickCancel')
        assert eng('caseEngine.snapshot()')==original
        ui.p.goto(url)
        tap('#quickCases')
        tap('#createCase')
        exercise(34,9,5,12)
        exercise(30,30,15,10)
        assert not ui.errors,ui.errors
        ui.p.close()
    browser.close()
