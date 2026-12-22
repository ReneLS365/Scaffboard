"""Case-wide packed stock, independent demand, clipboard and offline restart."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import mobile as ui
from mobile import eng, expect, layout, loc, ok, ready, saved, sync_playwright, tap, url
from quick_fixture import legacy_side
from runtime import CHROMIUM


def snapshot():
    return eng('caseEngine.snapshot()')


def capture(name):
    layout()
    assert loc('#quickSketch').evaluate('d=>d.scrollWidth<=d.clientWidth')
    assert ui.p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    if shots := os.getenv('SKITSE_SHOTS'):
        ui.p.screenshot(path=str(Path(shots)/f'{name}-{width}.png'))


def action(index, name):
    ui.p.locator('.q-side').nth(index).locator(f'[data-side-action="{name}"]').tap()


def save():
    tap('#qSave')
    expect(loc('#quickSketch')).to_have_count(0)
    saved()


def materials():
    tap('#openQuickSketch')
    tap('#qMaterials')
    expect(loc('#qLines')).to_be_visible()
    expect(loc('#qPackView')).to_be_hidden()


def row(key):
    return loc(f'#qPackView [data-variant="{key}"]')


def check(key, need, count, missing):
    expect(row(key).locator('dd')).to_have_text([str(need), str(count), str(missing)])


def register(key, qty=None):
    line = row(key)
    if qty is None:
        line.locator('[data-done]').tap()
    else:
        line.locator('input').fill(str(qty))
        line.locator('[type=submit]').tap()
    expect(line.locator('[role=status]')).to_have_text('Gemt på enheden')


def clipboard(kind):
    tap('#qCopyList')
    expect(loc('#qCopyStatus')).to_have_text('Listen er kopieret.')
    text = ui.p.evaluate('navigator.clipboard.readText()')
    assert text.startswith('Prøvesag\n'+kind+'\n'), text
    assert 'Kræver kontrol' in text and 'variant uafklaret' in text
    return text


def move_hatch():
    tap('#openQuickSketch')
    action(1, 'edit')
    tap('#qOne')
    tap('[data-col="2"][data-row="4"]')
    tap('[data-part=ladder]')
    save()


def changed():
    materials()
    expect(loc('#qSurplus')).to_contain_text('1 × Heldæk 3 m · behov 51')
    total = clipboard('Samlet materialeliste')
    assert '51 × Heldæk 3 m · Behov 51 · Pakket 52 · Mangler 0' in total
    assert '35 × Heldæk 2 m · Behov 35 · Pakket 34 · Mangler 1' in total
    tap('[data-mode=pack]')
    check('deck:3000', 51, 52, 0)
    check('deck:2000', 35, 34, 1)
    check('hatch:3000', 9, 0, 9)
    check('hatch:2000', 1, 0, 1)
    row('deck:3000').evaluate("e=>e.scrollIntoView({block:'center'})")
    capture('changed')
    tap('[data-mode=rest]')
    expect(row('deck:3000')).to_have_count(0)
    expect(ui.p.locator('#qPackView article')).to_have_count(26)
    check('deck:2000', 35, 34, 1)
    check('ladder', 10, 3, 7)
    check('console:company-044', 60, 0, 60)
    capture('rest')
    row('deck:2000').evaluate("e=>e.scrollIntoView({block:'center'})")
    capture('missing')
    rest = clipboard('Restliste')
    assert '1 × Heldæk 2 m · Behov 35 · Pakket 34 · Mangler 1' in rest
    assert '7 × Løs stige' in rest and '51 × Heldæk 3 m' not in rest
    assert 'For meget pakket\n1 × Heldæk 3 m · Behov 51 · Pakket 52' in rest
    tap('#qCloseList')


def exercise():
    ui.fill(name='Prøvesag')
    ui.p.evaluate('side=>flowHost.saveQuick(side)', legacy_side())
    saved()
    tap('#openQuickSketch')
    action(0, 'copy')
    loc('#qName').fill('Gård')
    save()
    original = snapshot()
    materials()
    expect(ui.p.locator('#qLines > details')).to_have_count(27)
    expect(loc('[data-mode=pack]')).to_have_text('Start pakning')
    assert snapshot()==original and 'quickPacked' not in original
    tap('[data-mode=pack]')
    register('deck:3000')
    register('deck:2000')
    register('ladder', 1)
    register('ladder', 0)
    check('ladder', 10, 0, 10)
    register('ladder', 3)
    check('deck:3000', 52, 52, 0)
    check('deck:2000', 34, 34, 0)
    check('ladder', 10, 3, 7)
    row('deck:2000').evaluate("e=>e.scrollIntoView({block:'center'})")
    capture('packed')
    tap('#qCloseList')
    pair = snapshot()
    stock = pair['quickPacked']
    assert {r['key']:r['qty'] for r in stock}=={'deck:3000':52,'deck:2000':34,'ladder':3}
    assert pair==dict(original, quickPacked=stock)
    assert eng('''() => {
        for(const qty of [-1, 1.5, '2', 0, 1e20, 52]){
            const bad=caseEngine.snapshot();
            if(qty===52)bad.quickPacked.push(bad.quickPacked[0]);
            else bad.quickPacked[0].qty=qty;
            try { caseEngine.validateCase(bad); return false; } catch {}
        }
        return true;
    }''')
    move_hatch()
    assert snapshot()['quick']['sides'][0]==legacy_side()
    assert snapshot()['quickPacked']==stock
    changed()
    ok(f'{width}px · 52/34 packed, needs 51/35, surplus 1, shortage 1, 26 missing variants, both clipboards')
    tap('#openQuickSketch')
    tap('#qRevert')
    expect(loc('#qRevert')).to_have_count(0)
    assert snapshot()==pair
    tap('#qMaterials')
    tap('[data-mode=pack]')
    check('deck:3000', 52, 52, 0)
    check('deck:2000', 34, 34, 0)
    expect(loc('#qSurplus')).to_be_empty()
    tap('#qCloseList')
    tap('#openQuickSketch')
    action(0, 'copy')
    expect(loc('#qName')).to_be_visible()
    tap('#quickCancel')
    materials()
    tap('[data-mode=pack]')
    check('deck:3000', 78, 52, 26)
    check('deck:2000', 51, 34, 17)
    tap('#qCloseList')
    tap('#openQuickSketch')
    for i in (2,1,0):
        action(i, 'delete')
        expect(ui.p.locator('.q-side')).to_have_count(i)
        assert snapshot()['quickPacked']==stock
    tap('#qMaterials')
    tap('[data-mode=rest]')
    expect(loc('#qSurplus')).to_contain_text('52 × Heldæk 3 m · behov 0')
    expect(loc('#qPackView')).to_contain_text('Ingen mangler')
    tap('[data-mode=pack]')
    check('deck:2000', 0, 34, 0)
    tap('#qCloseList')
    tap('#openQuickSketch')
    for i in (1,2):
        tap('#qRestore')
        expect(ui.p.locator('.q-side')).to_have_count(i)
    assert snapshot()==pair
    tap('#quickCancel')
    ok(f'{width}px · undo to 52/34, third copy, delete through zero demand, restore with unchanged stock')
    move_hatch()
    return snapshot()


def variants():
    materials()
    tap('[data-mode=pack]')
    register('anchor:unknown', 8)
    tap('#qCloseList')
    tap('#openQuickSketch')
    action(1, 'edit')
    tap('#qExtras summary')
    tap('[data-col="1"][data-row="1"]')
    expect(loc('#qAnchorType')).to_have_count(0)
    loc('#qAnchors').fill('4')
    loc('#qAnchors').blur()
    save()
    materials()
    tap('[data-mode=rest]')
    check('anchor:unknown', 46, 8, 38)
    expect(ui.p.locator('#qPackView [data-variant^="anchor:"]')).to_have_count(1)
    ui.p.evaluate("Object.defineProperty(navigator,'clipboard',{value:undefined})")
    tap('#qCopyList')
    text = loc('#qCopyStatus textarea').input_value()
    assert '38 × Røranker · Behov 46 · Pakket 8' in text and text.count('× Røranker')==1
    capture('manual')
    ok(f'{width}px · anchor total after editing one level, manual text fallback')


with sync_playwright() as pw:
    for width in (320,360):
        with TemporaryDirectory() as profile:
            for offline in (False,True):
                ctx = pw.chromium.launch_persistent_context(
                    profile, executable_path=CHROMIUM, args=['--no-sandbox'], offline=offline,
                    is_mobile=True, has_touch=True, viewport={'width':width,'height':850},
                    permissions=['clipboard-write','clipboard-read'])
                ui.p=ctx.new_page()
                ui.p.bring_to_front()
                reply=ui.p.goto(url)
                ready(ui.p)
                if offline:
                    assert reply.from_service_worker and not ui.p.evaluate('navigator.onLine')
                    assert snapshot()==final
                    changed()
                    ok(f'{width}px · offline browser restart, same case, packing and remainder')
                    variants()
                else:
                    expect(loc('#offlineState')).to_have_text('Klar til offlinebrug',timeout=20000)
                    ctx.set_offline(True)
                    final=exercise()
                assert not ui.errors,ui.errors
                ctx.close()
