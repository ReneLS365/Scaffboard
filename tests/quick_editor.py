"""Touch editing and persistent offline restart, with an existing case."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import mobile as ui
from quick_access_controls import add_ladder, move_ladder
from mobile import (eng, expect, field, fill, generate, layout, loc, ok, ready,
                    saved, step, sync_playwright, tap, url)
from runtime import CHROMIUM


def capture(name, width):
    layout()
    assert loc('#quickSketch').evaluate('d=>d.scrollWidth<=d.clientWidth')
    assert ui.p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    if shots := os.getenv('SKITSE_SHOTS'):
        ui.p.screenshot(path=str(Path(shots)/f'{name}-{width}.png'))


def snapshot():
    return eng('caseEngine.snapshot()')


def choose():
    tap('#openQuickSketch')
    tap('[data-job=facade]')
    for key, value in [('Length', '13,00'), ('Height', '9'), ('Floors', '5')]:
        loc('#quick'+key).fill(value)
    tap('#quickForm button.primary')
    expect(loc('.quick-choice span')).to_have_text('4 × 3 + 1 m')
    tap('[data-quick="1"]')
    expect(loc('.quick-choice[aria-pressed=true] span')).to_have_text('3 + 3 + 3 + 2 + 2 m')
    tap('#quickChoose')
    tap('#qLock')
    expect(loc('#quickTitle')).to_have_text('13,00 m')


def cell(col, row):
    return f'[data-col="{col}"][data-row="{row}"]'


def gesture(start, end, hold=False, pinch=False):
    cdp = ui.p.context.new_cdp_session(ui.p)
    a, b = [loc(s).bounding_box() for s in (start, end)]
    def point(r):
        return dict(x=r['x']+r['width']/2, y=r['y']+r['height']/2)
    x, y = point(a), point(b)
    def send(kind, points):
        cdp.send('Input.dispatchTouchEvent', dict(type=kind, touchPoints=points))
    near = {k: x[k]+(y[k]-x[k])/6 for k in x}
    send('touchStart', [x, near] if pinch else [x])
    if hold:
        ui.p.wait_for_timeout(550)
    for i in range(2 if pinch else 1, 7):
        pos = {k: x[k]+(y[k]-x[k])*i/6 for k in x}
        send('touchMove', [x, pos] if pinch else [pos])
    send('touchEnd', [])
    if pinch:
        ui.p.wait_for_function('visualViewport.scale>1')



def check_grid(col, moved):
    p = ui.p
    expect(p.locator('.q-handle')).to_have_text(['2','3','3','3','2'] if moved else ['3','3','3','2','2'])
    expect(loc('#quickTitle')).to_have_text('13,00 m')
    expect(p.locator('[data-role]')).to_have_text(['A9','M7','M5','M3','M1'])
    expect(p.locator(f'[data-col="{col}"] .brace')).to_have_count(5)
    expect(p.locator(f'[data-col="{col}"] .ladder')).to_have_count(4)
    expect(p.locator(cell(2 if moved else 1, 2)+' .ladder')).to_have_count(1)
    expect(p.locator('[data-col="0"] .q-door')).to_have_count(1)
    expect(loc('#qStatus')).to_contain_text('1,00 m fra venstre')
    expect(p.locator('#qStatus .q-warning')).to_have_count(int(moved))


def exercise(width):
    p = ui.p
    field('job').select_option('facade')
    fill(name='Prøve', length=12, depth=8, eave=4, overhang=0)
    step(1)
    fill(work=4)
    generate()
    ui.cell(1, 1)
    ui.add(75, 3)
    saved()
    step(0)
    before = snapshot()
    choose()
    tap('[data-part=brace]')
    tap('#quickCancel')
    assert snapshot() == before
    choose()
    expect(p.locator('[data-role]')).to_have_text(['A9','A7','A5','A3','A1'])
    tap('#qPoint summary')
    tap('#qEditLevels')
    loc('#qJob').select_option('roof')
    tap('#qLock')
    tap('[data-role="1"]')
    expect(loc('[data-role="1"]')).to_have_text('M3')
    tap('#qPoint summary')
    tap('#qEditLevels')
    ui.p.locator('[data-level-id]').nth(1).select_option('work')
    tap('#qLock')
    expect(loc('[data-role="1"]')).to_have_text('A3')
    tap('#qUndo')
    expect(loc('[data-role="1"]')).to_have_text('M3')
    capture('start-editor', width)
    tap(cell(3, 0))
    expect(loc(cell(3, 0))).to_have_attribute('aria-pressed','true')
    tap('[data-part=brace]')
    add_ladder()
    loc('#qScope').select_option('cell')
    tap(cell(3, 2))
    move_ladder(1)
    tap(cell(3, 0))
    for scope, n in [('side', 25), ('level', 20), ('bay', 21)]:
        loc('#qScope').select_option(scope)
        loc('#qConsole').select_option('' if scope=='level' else 'company-042')
        tap('#qApply')
        expect(p.locator('#qBoard .console')).to_have_count(n)
    tap('#qPoint summary')
    loc('#qDoor').fill('1')
    tap('#qDoorForm button')
    loc('#quickSketch').evaluate('d=>d.scrollTop=0')
    check_grid(3, False)
    capture('editor', width)
    p.context.set_offline(True)
    tap('#qSave')
    expect(loc('#quickSketch')).to_have_count(0)
    saved()
    original = snapshot()
    assert {k:v for k,v in original.items() if k!='quick'} == before
    side = original['quick']
    ids = [side['id'], *(b['id'] for b in side['bays'])]
    for level in side['levels']:
        ids.append(level['id'])
        ids.extend(part['id'] for part in level['parts'])
    assert len(set(ids)) == len(ids)
    assert [level['height'] for level in side['levels']] == [1000, 3000, 5000, 7000, 9000]
    assert side['door'] == 1000 and side['target'] == 13000
    assert eng('''() => {
        const bad = caseEngine.snapshot();
        bad.quick.levels[0].parts[0].bay = "missing";
        try { caseEngine.validateCase(bad); return false; } catch { return true; }
    }''')
    tap('#openQuickSketch')
    tap('#quickResume')
    for drag in (False, True):
        tap(cell(3, 0))
        if drag:
            gesture(cell(3, 1), cell(0, 1), hold=True)
        else:
            tap('#qMove')
            loc('#qDest').select_option('0')
        expect(loc('#qDest')).to_have_value('0')
        expect(loc('#qPanel')).to_contain_text('Før · 3 + 3 + 3 + 2 + 2 m')
        expect(loc('#qPanel')).to_contain_text('Efter · 2 + 3 + 3 + 3 + 2 m')
        expect(loc('#qPanel .q-warning')).to_be_visible()
        check_grid(3, False)
        capture('move', width)
        tap('#qBack')
        check_grid(3, False)
        if drag:
            gesture('.q-handle[data-col="3"]', '.q-handle[data-col="0"]', hold=True)
        else:
            tap('#qMove')
            loc('#qDest').select_option('0')
        tap('#qAccept')
        check_grid(0, True)
        tap('#qUndo')
        check_grid(3, False)
    tap('#qMove')
    loc('#qDest').select_option('0')
    tap('#qAccept')
    check_grid(0, True)
    capture('conflict', width)
    assert snapshot() == original
    tap('#qSave')
    expect(loc('#quickSketch')).to_have_count(0)
    saved()
    moved = snapshot()
    bays = original['quick']['bays']
    expected = [bays[3], *bays[:3], bays[4]]
    assert moved == {**original, 'quick': {**original['quick'], 'bays': expected}}
    assert not ui.errors, ui.errors
    ok(f'{width}px touch · roles, ladder switch, consoles, hold/drag, move, cancel, undo, fixed door, stable IDs')
    return moved


with sync_playwright() as pw:
    for width in (320, 360):
        # Exercise native pinch last on this page so its scale cannot affect later taps.
        browser = pw.chromium.launch(executable_path=CHROMIUM, args=['--no-sandbox'])
        p = ui.p = browser.new_page(has_touch=True, is_mobile=True, viewport={'width': width, 'height': 850})
        p.goto(url)
        ready(p)
        choose()
        tap('#qPlus')
        expect(loc('#qMinus')).to_be_enabled()
        gesture(cell(2, 2), cell(0, 2))
        p.wait_for_function("document.getElementById('qBoard').scrollLeft>0")
        p.wait_for_timeout(650)  # let inertial scrolling finish
        expect(p.locator('#qBoard .q-icon')).to_have_count(0)
        tap('#qMinus')
        expect(loc('#qMinus')).to_be_disabled()
        gesture(cell(0, 2), cell(4, 2), pinch=True)
        expect(p.locator('#qBoard .q-icon')).to_have_count(0)
        ok(f'{width}px · scroll and pinch placed no parts')
        browser.close()
        with TemporaryDirectory() as profile:
            for offline in (False, True):
                context = pw.chromium.launch_persistent_context(
                    profile, executable_path=CHROMIUM, args=['--no-sandbox'], offline=offline,
                    has_touch=True, is_mobile=True, viewport={'width': width, 'height': 850})
                ui.p = context.pages[0]
                reply = ui.p.goto(url)
                ready(ui.p)
                if offline:
                    assert reply.from_service_worker and not ui.p.evaluate('navigator.onLine')
                    assert snapshot() == moved
                    tap('#openQuickSketch')
                    tap('#quickResume')
                    check_grid(0, True)
                    capture('offline', width)
                    tap('[data-part=brace]')
                    tap('#quickCancel')
                    assert snapshot() == moved
                    step(2)
                    ui.totals({75: 3})
                    ok(f'{width}px · offline browser restart, existing case and parts unchanged')
                else:
                    expect(loc('#offlineState')).to_have_text('Klar til offlinebrug', timeout=20000)
                    moved = exercise(width)
                context.close()
