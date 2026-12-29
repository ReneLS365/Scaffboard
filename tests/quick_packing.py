"""One material list, legacy stock retention, clipboard, backup and offline restart."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import mobile as ui
from quick_access_controls import move_ladder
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
    expect(loc('#qCopyList')).to_have_text('Kopiér som tekst')
    expect(loc('#qPackTools,#qPackView,#qSurplus,[data-mode],#qDeckRest')).to_have_count(0)
    for word in ('Start pakning','Fortsæt pakning','Restliste','For meget pakket'):
        expect(loc('#quickSketch')).not_to_contain_text(word)


def clipboard():
    tap('#qCopyList')
    expect(loc('#qCopyStatus')).to_have_text('Listen er kopieret.')
    text = ui.p.evaluate('navigator.clipboard.readText()')
    assert text.startswith('Prøvesag\nSamlet materialeliste\n'), text
    assert 'Kræver kontrol' in text and 'variant uafklaret' in text
    assert not any(word in text for word in ('Pakket','Mangler ','Restliste','For meget pakket'))
    return text


def check(label,qty):
    line=ui.p.locator('#qLines > details').filter(has=ui.p.get_by_text(label,exact=True))
    expect(line.locator(':scope > summary b')).to_have_text(str(qty))


def move_hatch():
    tap('#openQuickSketch')
    action(1, 'edit')
    loc('#qScope').select_option('cell')
    tap('[data-col="3"][data-row="4"]')
    move_ladder(2)
    save()


def changed():
    materials()
    total=clipboard()
    for label,qty in [('Heldæk 3 m',51),('Heldæk 2 m',35),('Lemdæk 3 m',9),('Lemdæk 2 m',1),
                      ('Løs stige',10),('Konsol 70 cm',60)]:
        check(label,qty)
        assert f'{qty} × {label}' in total.splitlines()
    capture('changed')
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
    assert snapshot()==original and 'quickPacked' not in original
    check('Heldæk 3 m',52)
    check('Heldæk 2 m',34)
    tap('#qCloseList')
    stock=[dict(key='deck:3000',label='Heldæk 3 m',qty=52),
           dict(key='deck:2000',label='Heldæk 2 m',qty=34),
           dict(key='ladder',label='Løs stige',qty=3)]
    ui.p.evaluate('args=>flowHost.saveQuick(...args)',[original['quick'],stock])
    saved()
    pair=snapshot()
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
    ok(f'{width}px · 52/34 packed, needs 51/35, only total list, legacy stock hidden and preserved')
    tap('#openQuickSketch')
    tap('#qRevert')
    expect(loc('#qRevert')).to_have_count(0)
    assert snapshot()==pair
    tap('#qMaterials')
    check('Heldæk 3 m',52)
    check('Heldæk 2 m',34)
    tap('#qCloseList')
    tap('#openQuickSketch')
    action(0, 'copy')
    expect(loc('#qName')).to_be_visible()
    tap('#quickCancel')
    materials()
    check('Heldæk 3 m',78)
    check('Heldæk 2 m',51)
    tap('#qCloseList')
    tap('#openQuickSketch')
    for i in (2,1,0):
        action(i, 'delete')
        expect(ui.p.locator('.q-side')).to_have_count(i)
        assert snapshot()['quickPacked']==stock
    expect(loc('#qMaterials,[data-mode]')).to_have_count(0)
    for i in (1,2):
        tap('#qRestore')
        expect(ui.p.locator('.q-side')).to_have_count(i)
    assert snapshot()==pair
    tap('#quickCancel')
    ok(f'{width}px · undo to 52/34, third copy, delete through zero demand, restore with unchanged stock')
    move_hatch()
    return snapshot()


def variants():
    stock=snapshot()['quickPacked']
    tap('#openQuickSketch')
    action(1, 'edit')
    tap('#qExtras summary')
    tap('[data-col="1"][data-row="1"]')
    expect(loc('#qAnchorType')).to_have_count(0)
    loc('#qAnchors').fill('4')
    loc('#qAnchors').blur()
    save()
    materials()
    check('Røranker',46)
    assert snapshot()['quickPacked']==stock
    ui.p.evaluate("Object.defineProperty(navigator,'clipboard',{value:undefined})")
    tap('#qCopyList')
    text = loc('#qCopyStatus textarea').input_value()
    assert '46 × Røranker' in text and text.count('× Røranker')==1 and 'Pakket' not in text
    capture('manual')
    ok(f'{width}px · anchor total after editing one level, manual text fallback')


def restore(pw,content,expected):
    with TemporaryDirectory() as fresh:
        ctx=pw.chromium.launch_persistent_context(fresh,executable_path=CHROMIUM,args=['--no-sandbox'],
            is_mobile=True,has_touch=True,viewport={'width':width,'height':850},
            permissions=['clipboard-write','clipboard-read'])
        ui.p=ctx.new_page()
        ui.p.bring_to_front()
        ui.p.goto(url)
        ready(ui.p)
        assert not eng('caseEngine.quickRead()') and eng('caseEngine.quickPackedRead()')==[]
        expect(loc('#offlineState')).to_have_text('Klar til offlinebrug',timeout=20000)
        ctx.set_offline(True)
        tap('[data-action=cases]')
        tap('[data-action=files]')
        with ui.p.expect_file_chooser() as picker:
            tap('#importSketch')
        picker.value.set_files(dict(name='sag.html',mimeType='text/html',buffer=content))
        ui.p.wait_for_url('**/?skitse=*')
        expect(loc('#openQuickSketch')).to_be_visible()
        for key in ('quick','quickPacked'):
            assert snapshot()[key]==expected[key]
        changed()
        variants()
        assert not ui.errors,ui.errors
        ctx.close()
        ok(f'{width}px · editable HTML imported offline in fresh profile, 2 sides, same materials and old stock')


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
                    ok(f'{width}px · offline browser restart, same case, materials and legacy stock')
                    with ui.p.expect_download() as downloaded:
                        tap('[data-action=export]')
                    content=downloaded.value.path().read_bytes()
                else:
                    expect(loc('#offlineState')).to_have_text('Klar til offlinebrug',timeout=20000)
                    ctx.set_offline(True)
                    final=exercise()
                assert not ui.errors,ui.errors
                ctx.close()
            restore(pw,content,final)
