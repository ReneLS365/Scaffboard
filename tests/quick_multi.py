"""Touch selection, batch changes and independent top rows in the packaged app."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import mobile as ui
from quick_access_controls import apply_access
from mobile import eng, expect, layout, loc, ok, ready, saved, sync_playwright, tap, url
from quick_fixture import legacy_side
from runtime import CHROMIUM


def fixture():
    parts = [dict(id=f'c{i}', kind='console', catalogId='company-044', bay=f'b{i}') for i in range(3)]
    parts.extend(dict(id=f'd{i}', kind='brace', bay=f'b{i}') for i in range(2))
    parts.append(dict(id='ladder', kind='ladder', bay='b2'))
    return dict(id='north', name='Nord', version=1, job='facade', target=12000, door=None,
                bays=[dict(id=f'b{i}', length=3000) for i in range(4)],
                frames=[dict(id=f'r{i}', start='66', hoist=False) for i in range(5)],
                levels=[dict(id='low', height=1000, role='work', parts=parts),
                        dict(id='high', height=3000, role='work', parts=[])])


def capture(name):
    layout()
    assert loc('#quickSketch').evaluate('d=>d.scrollWidth<=d.clientWidth')
    assert ui.p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    if shots := os.getenv('SKITSE_SHOTS'):
        ui.p.screenshot(path=str(Path(shots)/f'{name}-{width}.png'))


def snapshot():
    return eng('caseEngine.snapshot()')


def edit():
    tap('#openQuickSketch')
    tap('#quickResume')


def save():
    tap('#qSave')
    expect(ui.p.locator('#quickSketch')).to_have_count(0)
    saved()


def revert():
    tap('#openQuickSketch')
    tap('#qRevert')
    expect(ui.p.locator('#qRevert')).to_have_count(0)
    tap('#quickCancel')
    assert snapshot() == original


def materials(copy=False):
    tap('#openQuickSketch')
    tap('#qMaterials')
    expect(ui.p.locator('#qPackTools,#qPackView,#qSurplus,[data-mode],#qDeckRest')).to_have_count(0)
    rows = loc('#qLines').evaluate("""e=>Array.from(e.children,r=>[
        r.querySelector('summary span').textContent,+r.querySelector('summary b').textContent,
        Array.from(r.querySelectorAll('li'),li=>JSON.parse(li.dataset.source))])""")
    counts = {name:n for name,n,_ in rows}
    assert len(rows) == len(counts)
    for name,n,sources in rows:
        assert sum(s['qty'] for s in sources) == n
        if name == 'Hejseramme-top 2 m':
            side = snapshot()['quick']
            assert [s['row'] for s in sources] == [r['id'] for r in side['frames'] if r['hoist']]
    if copy:
        tap('#qCopyList')
        expect(loc('#qCopyStatus')).to_have_text('Listen er kopieret.')
        text = ui.p.evaluate('navigator.clipboard.readText()')
        assert '2 × Hejseramme-top 2 m' in text and '1 × L-rør' in text and '2 × Ende-G' in text
        assert 'Restliste' not in text
    tap('#qCloseList')
    return counts


def cell(i, j=0):
    return f'[data-col="{i}"][data-row="{j}"]'


def gesture(columns, hold=False):
    loc('#qBoard').evaluate("e=>e.scrollIntoView({block:'center'})")
    cdp = ui.p.context.new_cdp_session(ui.p)
    def send(kind, i):
        box = loc(cell(i)).bounding_box()
        point = dict(x=box['x']+box['width']/2, y=box['y']+box['height']/2)
        cdp.send('Input.dispatchTouchEvent', dict(type=kind, touchPoints=[point]))
    send('touchStart', columns[0])
    if hold:
        ui.p.wait_for_timeout(550)  # Simulate holding the bay past the long-press threshold.
    for i in columns[1:]:
        send('touchMove', i)
    cdp.send('Input.dispatchTouchEvent', dict(type='touchEnd', touchPoints=[]))
    cdp.detach()


def selection(*coords):
    expect(loc('#qCount')).to_have_text(f'{len(coords)} valgt')
    actual = ui.p.locator('[data-row][aria-pressed=true]').evaluate_all(
        'els=>els.map(e=>[+e.dataset.col,+e.dataset.row])')
    assert sorted(map(tuple,actual)) == sorted(coords), actual


def gestures():
    edit()
    tap('#qMulti')
    gesture([0,2,1,2], hold=True)
    selection((0,0),(1,0),(2,0))
    tap(cell(3,1))
    selection((0,0),(1,0),(2,0),(3,1))
    tap(cell(1))
    selection((0,0),(2,0),(3,1))
    expect(ui.p.locator('#qDest')).to_have_count(0)
    capture('multi')
    loc('#qConsole').select_option(label='Konsol 100 cm')
    tap('[data-batch=console]')
    selection()
    expect(ui.p.locator('#qBoard .console')).to_have_count(4)
    tap('#qUndo')
    expect(ui.p.locator('#qBoard .console')).to_have_count(3)
    tap(cell(2))
    tap(cell(3,1))
    tap('[data-batch=brace]')
    selection()
    expect(ui.p.locator('#qBoard .brace')).to_have_count(4)
    tap('#qUndo')
    tap(cell(0))
    tap(cell(3,1))
    tap(cell(2))
    tap('[data-batch=ladder]')
    apply_access()
    expect(loc('#qSkipped')).to_contain_text('Fag 3 · Etage 1 · Her er allerede en stige')
    expect(loc(cell(0)+' .ladder')).to_be_visible()
    expect(loc(cell(2)+' .ladder')).to_be_visible()
    expect(loc(cell(3,1)+' .ladder')).to_be_visible()
    tap('#qUndo')
    tap(cell(2))
    tap('#qClear')
    selection()
    tap('#qMulti')
    gesture([3,2,1,0], hold=True)
    expect(loc('#qDest')).to_have_value('0')
    tap('#qAccept')
    expect(ui.p.locator(cell(3)+' .ladder')).to_have_count(1)
    tap('#qUndo')
    expect(ui.p.locator(cell(2)+' .ladder')).to_have_count(1)
    save()
    assert snapshot() == original
    ok(f'{width}px · held stroke with backtracking 3 → 4 → 3, console batch, clear, move and undo')


def doors():
    edit()
    tap('#qMulti')
    tap(cell(2))
    tap('#qDoorStart')
    expect(ui.p.locator('#qDoorDialog')).to_have_count(0)
    expect(loc('#qSkipped')).to_contain_text('Fag 3 · Etage 1 · Konflikt med stigeopgang')
    expect(loc('#qUndo')).to_be_disabled()
    tap(cell(3))
    tap('#qDoorStart')
    tap('#qSwap')
    expect(loc('#qDoorTitle')).to_have_text('Før og efter')
    tap('#qDoorCancel')
    tap(cell(1))
    for cancel in (True,False):
        selection((1,0),(2,0),(3,0))
        tap('#qDoorStart')
        expect(loc('#qDoorDialog')).to_contain_text('Fag 3 · Etage 1 · Konflikt med stigeopgang')
        tap('#qSwap')
        expect(loc('#qDoorTitle')).to_have_text('Behold konsoldækket?')
        info = loc('#qDoorDialog p').inner_text()
        assert 'Fag 2' in info and 'Fag 3' not in info and 'Fag 4' not in info
        capture('multi-door')
        tap('#qDrop')
        expect(loc('#qDoorDialog')).to_contain_text('2 × Klo-dæk 3 m')
        tap('#qDoorCancel' if cancel else '#qDoorApply')
        if cancel:
            expect(ui.p.locator('#qBoard .swap')).to_have_count(0)
            expect(ui.p.locator('#qBoard .console')).to_have_count(3)
            expect(loc('#qUndo')).to_be_disabled()
    selection()
    expect(loc('#qSkipped')).to_contain_text('Fag 3 · Etage 1 · Konflikt med stigeopgang')
    capture('multi-applied')
    save()
    parts = snapshot()['quick']['levels'][0]['parts']
    assert [p for p in parts if p['kind']!='swap'] == [
        p for p in fixture()['levels'][0]['parts'] if p['id']!='c1']
    assert sorted(p['bay'] for p in parts if p['kind']=='swap') == ['b1','b3']
    assert materials() == {**initial, 'Heldæk 3 m':7, 'Klo-dæk 3 m':2,
                           'Udvendigt gelænder 3 m':14, 'Fodspark 3 m':6}
    revert()
    ok(f'{width}px · mixed door, cancel, ladder skipped, 2 claws, 7 decks, 4 supports, undo')


def remove(cancel=False):
    for i in (0,1):
        tap(cell(i))
    tap('[data-batch=remove]')
    if cancel:
        tap('#qRemoveCancel')
        selection((0,0),(1,0))
        expect(ui.p.locator('#qBoard .brace')).to_have_count(2)
        tap('[data-batch=remove]')
    tap('#qRemoveApply')
    selection()
    expect(ui.p.locator('#qBoard .q-missing')).to_have_count(2)
    expect(ui.p.locator('#qBoard .brace')).to_have_count(0)
    expect(ui.p.locator(cell(2)+' .ladder')).to_have_count(1)
    expect(ui.p.locator(cell(2)+' .console')).to_have_count(1)


def changes():
    edit()
    tap('#qMulti')
    remove(cancel=True)
    tap('#qUndo')
    save()
    assert snapshot() == original and materials() == initial
    edit()
    tap('#qMulti')
    remove()
    save()
    removed = {**initial, 'Heldæk 3 m':6, 'Konsol 70 cm':2, 'Udvendigt gelænder 3 m':12,
               'Fodspark 3 m':6, 'Enkelt tværgelænder':2}
    del removed['Bunddiagonal · variant uafklaret'], removed['Dobbelt tværgelænder']
    assert materials() == removed
    edit()
    expect(ui.p.locator('[data-hoist]')).to_have_count(3)
    tap('[data-hoist="1"]')
    tap('[data-hoist="3"]')
    capture('multi-tops')
    save()
    side = snapshot()['quick']
    assert side['levels'][0]['omitted'] == ['b0','b1']
    assert side['levels'][0]['parts'] == [p for p in fixture()['levels'][0]['parts'] if p['bay']=='b2']
    assert side['levels'][1] == fixture()['levels'][1]
    assert [r['hoist'] for r in side['frames']] == [False,True,False,True,False]
    expected = {**removed, 'L-rør':1, 'Hejseramme-top 2 m':2}
    assert materials(copy=True) == expected
    edit()
    tap('[data-hoist="1"]')
    save()
    side['frames'][1]['hoist'] = False
    assert snapshot()['quick'] == side
    assert materials() == {**expected,'L-rør':2,'Hejseramme-top 2 m':1}
    edit()
    tap('[data-hoist="1"]')
    tap('[data-hoist="3"]')
    tap('#qUndo')
    save()
    assert materials() == expected
    ok(f'{width}px · removed two fields, supports 4 → 2, decks 10 → 6, undo and neighbour intact')
    ok(f'{width}px · tops/L/Ende-G 0/3/2 → 2/1/2 → 1/2/2 → 2/1/2, sources and clipboard')
    return expected


def backup(content):
    with TemporaryDirectory() as fresh:
        ctx = pw.chromium.launch_persistent_context(fresh,executable_path=CHROMIUM,args=['--no-sandbox'],
            is_mobile=True,has_touch=True,viewport={'width':width,'height':850})
        ui.p = ctx.new_page()
        ui.p.bring_to_front()
        ui.p.goto(url)
        ready(ui.p)
        assert not eng('caseEngine.quickRead()')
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
            assert snapshot()[key] == final[key]
        assert materials() == expected
        tap('#openQuickSketch')
        tap('[data-side-action=copy]')
        expect(ui.p.locator('.q-missing')).to_have_count(2)
        tap('#qMulti')
        tap(cell(1))
        tap('[data-batch=restore]')
        save()
        source, copy = snapshot()['quick']['sides']
        assert source == final['quick']
        assert copy['levels'][0]['omitted'] == [copy['bays'][0]['id']]
        assert copy['bays'][0]['id'] != source['bays'][0]['id']
        assert [r['hoist'] for r in copy['frames']] == [False,True,False,True,False]
        assert not ui.errors, ui.errors
        ctx.close()
        ok(f'{width}px · editable HTML imported offline in fresh profile, independent copy and restore')


with sync_playwright() as pw:
    for width in (320,360):
        with TemporaryDirectory() as profile:
            for offline in (False,True):
                ctx = pw.chromium.launch_persistent_context(profile,executable_path=CHROMIUM,
                    args=['--no-sandbox'],offline=offline,has_touch=True,is_mobile=True,
                    viewport={'width':width,'height':850},permissions=['clipboard-write','clipboard-read'])
                ui.p = ctx.new_page()
                ui.p.bring_to_front()
                reply = ui.p.goto(url)
                ready(ui.p)
                if offline:
                    assert reply.from_service_worker and not ui.p.evaluate('navigator.onLine')
                    assert snapshot() == final and materials(copy=True) == expected
                    edit()
                    expect(ui.p.locator('[data-hoist][aria-pressed=true]')).to_have_count(2)
                    expect(ui.p.locator('.q-missing')).to_have_count(2)
                    tap('#quickCancel')
                    content = ui.download()
                    ok(f'{width}px · offline restart, both tops, removed fields and old packed quantities')
                else:
                    expect(loc('#offlineState')).to_have_text('Klar til offlinebrug',timeout=20000)
                    stock = [dict(key='deck:3000',qty=7,label='Heldæk 3 m')]
                    ui.p.evaluate('args=>flowHost.saveQuick(...args)',[legacy_side(),stock])
                    saved()
                    old = snapshot()
                    edit()
                    expect(loc('[data-hoist="2"]')).to_have_attribute('aria-pressed','true')
                    tap('#quickCancel')
                    counts = materials()
                    assert counts['Hejseramme-top 2 m']==1 and counts['L-rør']==3 and counts['Ende-G']==2
                    assert snapshot() == old
                    ui.p.evaluate('side=>flowHost.saveQuick(side)',fixture())
                    saved()
                    original = snapshot()
                    initial = materials()
                    assert initial['L-rør']==3 and initial['Ende-G']==2 and 'Hejseramme-top 2 m' not in initial
                    assert initial['Heldæk 3 m']==10 and initial['Konsol 70 cm']==4
                    gestures()
                    doors()
                    expected = changes()
                    final = snapshot()
                    assert final['quickPacked'] == stock
                assert not ui.errors, ui.errors
                ctx.close()
            backup(content)
