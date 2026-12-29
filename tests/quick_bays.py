"""Touch selection of ordered catalogue bays, explicit side margins and offline persistence."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import mobile as ui
from mobile import eng, expect, layout, loc, ok, ready, saved, sync_playwright, tap, url
from quick_fixture import legacy_side
from runtime import CHROMIUM


def capture(name):
    layout()
    assert ui.p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    assert loc('#quickSketch').evaluate('d=>d.scrollWidth<=d.clientWidth')
    if shots := os.getenv('SKITSE_SHOTS'):
        ui.p.screenshot(path=str(Path(shots)/f'{name}-{width}.png'))


def snapshot():
    return eng('caseEngine.snapshot()')


def inputs(target):
    tap('#qAdd')
    tap('[data-job=facade]')
    expect(loc('#qAllow')).not_to_be_checked()
    for key,value in [('Length',target),('Height','9'),('Floors','5')]:
        loc('#quick'+key).fill(value)


def inventory():
    tap('#qMaterials')
    totals=loc('#qLines').inner_text()
    expect(loc('[data-mode]')).to_have_count(0)
    packing=snapshot().get('quickPacked',[])
    tap('#qCloseList')
    expect(loc('#qMaterials')).to_be_visible()
    return totals,packing


def add(mm):
    tap(f'[data-length="{mm}"]')


def save(name):
    loc('#qName').fill(name)
    tap('#qSave')
    expect(ui.p.locator('.q-side').filter(has_text=name)).to_have_count(1)
    saved()


def limits():
    inputs('13,01')
    tap('#quickForm button.primary')
    expect(loc('#quickChoose')).to_be_disabled()
    tap('[data-quick="1"]')
    expect(loc('#quickChoose')).to_be_disabled()
    tap('#quickEdit')
    tap('#qAllow')
    loc('#qMargin').fill('0,9')
    tap('#quickForm button.primary')
    expect(loc('#quickResult')).to_contain_text('Ingen kombination inden for margenen')
    expect(loc('#quickChoose')).to_have_count(0)
    tap('#quickEdit')
    loc('#quickLength').fill('13,15')
    loc('#qMargin').fill('15')
    tap('#quickForm button.primary')
    expect(loc('.quick-actual span')).to_have_text('15 cm kortere')
    # Without a scarce 1 m bay, even though 4 × 3 + 1 fits the same total.
    expect(loc('.quick-choice span')).to_have_text('3 + 3 + 3 + 2,5 + 1,5 m')
    tap('#quickEdit')
    loc('#quickLength').fill('13,151')
    tap('#quickForm button.primary')
    expect(loc('#quickResult')).not_to_contain_text('13,00 m')
    tap('#quickCancel')
    expect(loc('#qMaterials')).to_be_visible()
    ok(f'{width}px · no deviation by default, empty range, shorter by 150 vs 151 mm, scarce bay ranking')


def manual():
    inputs('23,30')
    tap('#qPick')
    expect(loc('#qGoal')).to_have_text('Ønsket 23,30 m')
    assert ui.p.locator('[data-length]').evaluate_all('els=>els.map(e=>+e.dataset.length)')==[
        3000,2500,2000,1500,1250,1000,700]
    add(3000)
    expect(loc('#qMeasure')).to_contain_text('Mangler 20,30 m')
    add(2500)
    expect(loc('#qMeasure')).to_contain_text('Mangler 17,80 m')
    capture('manual')
    tap('[data-remove="0"]')
    expect(loc('#qMeasure')).to_contain_text('Mangler 20,80 m')
    for _ in range(7):
        add(3000)
    expect(loc('#qMeasure')).to_contain_text('20 cm længere')
    expect(loc('#qMeasure')).not_to_contain_text('Mangler')
    expect(loc('#qUse')).to_be_disabled()
    tap('#qAllow')
    loc('#qDirection').select_option('both')
    expect(loc('#qMargin')).to_have_value('15')
    expect(loc('#qUse')).to_be_disabled()
    expect(loc('#qReason')).to_contain_text('Uden for valgt margen')
    capture('over')
    tap('#qSuggest')
    expect(loc('#quickResult')).not_to_contain_text('23,50 m')
    expect(loc('#quickResult')).to_contain_text('23,45 m')
    expect(loc('#quickResult')).to_contain_text('23,25 m')
    tap('#qManualBays')
    expect(loc('#qMeasure')).to_contain_text('20 cm længere')
    loc('#qMargin').fill('20')
    expect(loc('#qUse')).to_be_enabled()
    loc('#qDirection').select_option('shorter')
    expect(loc('#qUse')).to_be_disabled()
    loc('#qDirection').select_option('longer')
    expect(loc('#qUse')).to_be_enabled()
    tap('#qUse')
    tap('#qLock')
    expect(loc('#quickTitle')).to_have_text('23,50 m')
    tap('#quickCancel')
    expect(loc('#qMaterials')).to_be_visible()
    ok(f'{width}px · manual remainder 20.30, 17.80, 20.80, +20 cm blocked at 15, retained order, cancel')


def first_side():
    inputs('23,30')
    tap('#qAllow')
    expect(loc('#qDirection')).to_have_value('shorter')
    tap('#quickForm button.primary')
    expect(loc('.quick-target')).to_contain_text('Ønsket 23,30 m')
    expect(loc('.quick-actual strong')).to_have_text('Forslag · 23,25 m')
    expect(loc('.quick-actual span')).to_have_text('5 cm kortere')
    expect(loc('#quickResult h3')).to_have_text('9 fag · 10 rammerækker')
    expect(ui.p.locator('.quick-frame')).to_have_count(10)
    expect(ui.p.locator('.quick-choice[aria-pressed=true]')).to_have_count(0)
    expect(loc('.quick-choice span')).to_have_text('6 × 3 + 2,5 + 1,5 + 1,25 m')
    expect(loc('#quickResult')).not_to_contain_text('længere')
    expect(loc('#quickResult')).not_to_contain_text('23,50 m')
    capture('shorter')
    exact=ui.p.locator('.quick-choice',has_text='Præcist match').first
    expect(exact).to_contain_text('4 × 0,7')
    exact.tap()
    expect(loc('.quick-actual strong')).to_have_text('Forslag · 23,30 m')
    tap('[data-quick="0"]')
    tap('#quickChoose')
    tap('#qLock')
    expect(loc('#quickSketch')).to_contain_text('Ønsket 23,30 m · 5 cm kortere')
    save('Kortere')
    s=snapshot()['quick']['sides'][1]
    assert s['target']==23300 and s['margin']==dict(mm=150,direction='shorter')
    assert [b['length'] for b in s['bays']]==[3000]*6+[2500,1500,1250]
    assert [l['height'] for l in s['levels']]==[1000,3000,5000,7000,9000]
    ok(f'{width}px · 23.30 → 23.25, 9 bays and 10 rows, exact alternative with four 0.70 m bays')


def second_side():
    inputs('5,35')
    tap('#qPick')
    add(2500)
    add(3000)
    expect(loc('#qMeasure')).to_contain_text('15 cm længere')
    expect(loc('#qUse')).to_be_disabled()
    tap('#qAllow')
    expect(loc('#qUse')).to_be_disabled()
    loc('#qDirection').select_option('longer')
    expect(loc('#qUse')).to_be_enabled()
    loc('#qMargin').fill('14,9')
    expect(loc('#qUse')).to_be_disabled()
    loc('#qMargin').fill('16,5')
    expect(loc('#qUse')).to_be_enabled()
    capture('longer')
    tap('#qUse')
    tap('#qLock')
    save('Længere')
    s=snapshot()['quick']['sides'][2]
    assert s['target']==5350 and s['margin']==dict(mm=165,direction='longer')
    assert [b['length'] for b in s['bays']]==[2500,3000]
    ok(f'{width}px · +150 mm allowed at 150, blocked at 149, saved 165 mm and manual order')


def check_saved():
    rows=ui.p.locator('.q-side')
    expect(rows).to_have_count(3)
    expect(rows.nth(1)).to_contain_text('Margen 15 cm · kortere')
    expect(rows.nth(2)).to_contain_text('Margen 16,5 cm · længere')
    assert snapshot()['quick']['sides'][0]==legacy_side()
    assert snapshot()['quickPacked']==stock
    capture('margins')


stock=[dict(key='deck:3000',label='Heldæk 3 m',qty=7)]
with sync_playwright() as pw:
    for width in (320,360):
        with TemporaryDirectory() as profile:
            for stage in ('seed','online','offline'):
                ctx=pw.chromium.launch_persistent_context(profile,executable_path=CHROMIUM,
                    args=['--no-sandbox'],has_touch=True,is_mobile=True,offline=stage=='offline',
                    service_workers='block' if stage=='seed' else 'allow',
                    viewport={'width':width,'height':840})
                ui.p=ctx.new_page()
                ui.p.bring_to_front()
                if stage=='seed':
                    if old:=os.getenv('SC20_HTML'):
                        ui.p.route(url,lambda r:r.fulfill(path=old,content_type='text/html'))
                    ui.p.goto(url)
                    ready(ui.p)
                    ui.p.evaluate('args=>flowHost.saveQuick(...args)',[legacy_side(),stock])
                    saved()
                    before=snapshot()
                else:
                    ui.p.on('pageerror',lambda e:ui.errors.append(str(e)))
                    reply=ui.p.goto(url+'?vis=skitse')
                    expect(loc('#qMaterials')).to_be_visible()
                    if stage=='online':
                        expect(loc('#offlineState')).to_have_text('Klar til offlinebrug',timeout=20000)
                        assert snapshot()==before
                        original=inventory()
                        limits()
                        manual()
                        assert snapshot()==before and inventory()==original
                        first_side()
                        second_side()
                        check_saved()
                        final=snapshot()
                        totals=inventory()
                    else:
                        assert reply.from_service_worker and not ui.p.evaluate('navigator.onLine')
                        check_saved()
                        assert snapshot()==final and inventory()==totals
                        ok(f'{width}px · legacy side and two independent margins, same materials and packed stock after offline restart')
                assert not ui.errors,ui.errors
                ctx.close()
