"""Independent hand counts for one stored side. Exercise the real touch controls."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import mobile as ui
from mobile import (eng, expect, layout, loc, ok, ready, saved, sync_playwright,
                    tap, url)
from runtime import CHROMIUM


EXPECTED = {
    'Startramme 66 cm med 25 cm indstik': 4,
    'Startramme 80 cm uden indstik': 2,
    'Ramme 2 m': 24, 'Spindelfod': 12, 'Trykudligner': 12,
    'Heldæk 3 m': 26, 'Heldæk 2 m': 17,
    'Lemdæk 3 m': 4, 'Lemdæk 2 m': 1, 'Løs stige': 5,
    'Klo-dæk 2 m': 2, 'Konsol 70': 30,
    'Udvendigt gelænder 3 m': 30, 'Udvendigt gelænder 2 m': 19,
    'Fodspark 3 m': 15, 'Fodspark 2 m': 9,
    'Bunddiagonal · variant uafklaret': 1, 'Diagonaler 203': 4,
    'Enkelt tværgelænder': 16, 'Dobbelt tværgelænder': 10,
    'Ende-G': 2, 'L-rør': 3, 'Hejseramme 2 m': 1,
    'Røranker · variant uafklaret': 24, 'Retvinklet kobling': 24,
    'Rawlplug': 24, 'Øjeskrue': 24,
}


def capture(name):
    layout()
    assert loc('#quickSketch').evaluate('d=>d.scrollWidth<=d.clientWidth')
    assert ui.p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    if shots := os.getenv('SKITSE_SHOTS'):
        ui.p.screenshot(path=str(Path(shots)/f'{name}-{width}.png'))


def snapshot():
    return eng('caseEngine.snapshot()')


def cell(bay, level):
    tap(f'[data-col="{bay-1}"][data-row="{level-1}"]')


def edit():
    tap('#openQuickSketch')
    tap('#quickResume')


def save():
    tap('#qSave')
    expect(loc('#quickSketch')).to_have_count(0)
    saved()


def materials():
    tap('#openQuickSketch')
    tap('#qMaterials')
    expect(loc('#quickSketch .notice')).to_contain_text('Delvis liste · Kræver kontrol')
    rows = loc('#qLines').evaluate("""e=>Array.from(e.children, row=>({
        name:row.querySelector('summary span').textContent,
        qty:Number(row.querySelector('summary b').textContent),
        sources:Array.from(row.querySelectorAll('li'),li=>JSON.parse(li.dataset.source))
    }))""")
    counts = {r['name']: r['qty'] for r in rows}
    assert len(rows) == len(counts)
    side = snapshot()['quick']
    levels = {l['id']: l for l in side['levels']}
    for row in rows:
        assert sum(s['qty'] for s in row['sources']) == row['qty']
        for s in row['sources']:
            assert s['side'] == side['id']
            if 'row' in s:
                assert s['row'] == side['frames'][s['position']-1]['id']
            if 'bay' in s:
                assert s['bay'] in [b['id'] for b in side['bays']]
            if 'level' in s:
                level = levels[s['level']]
                selections = {p['id']: p for p in level['parts']}
                if 'anchors' in level:
                    selections[level['anchors']['id']] = level['anchors']
                for choice in s.get('choices', []):
                    assert choice in selections
                    if 'bay' in s:
                        assert selections[choice]['bay'] == s['bay']
    return counts


def verify():
    actual = materials()
    assert actual == EXPECTED, actual
    capture('materials')
    ui.p.locator('#qLines summary', has_text='Klo-dæk').tap()
    expect(loc('#qLines details[open]')).to_contain_text('Fag 4 · 1,00 m')
    expect(loc('#qLines details[open]')).to_contain_text('Dørudskiftning i fag 4')
    loc('#qLines details[open]').evaluate("e=>e.scrollIntoView({block:'center'})")
    capture('source')
    tap('#qCloseList')
    return actual


def exercise():
    tap('#openQuickSketch')
    for key, value in [('Length','13,00'), ('Height','9'), ('Floors','5')]:
        loc('#quick'+key).fill(value)
    tap('#quickForm button')
    expect(loc('.quick-choice span')).to_have_text('4 × 3 + 1 m')
    tap('[data-quick="1"]')
    expect(loc('.quick-choice[aria-pressed=true] span')).to_have_text('3 + 3 + 3 + 2 + 2 m')
    tap('#quickChoose')
    loc('#qJob').select_option('facade')
    tap('[data-part=brace]')
    loc('#qScope').select_option('side')
    loc('#qConsole').select_option(label='Konsol 70')
    tap('#qApply')
    cell(3, 1)
    tap('[data-part=ladder]')
    tap('#qOne')
    cell(4, 5)
    tap('[data-part=ladder]')
    tap('#qPoint summary')
    loc('#qDoor').fill('10')
    tap('#qDoorForm button')
    tap('#qExtras summary')
    for i, start in enumerate(['66','80','66','66','80','66']):
        loc(f'[data-start="{i}"]').select_option(start)
    loc('#qHoist').select_option('2')
    save()
    # A door marker is not a deck replacement. There are no implicit anchors.
    before = materials()
    assert not any('anker' in k or 'Klo-' in k for k in before)
    assert before['Heldæk 2 m'] == 19 and before['Udvendigt gelænder 2 m'] == 20
    assert before['Fodspark 2 m'] == 10
    tap('#qCloseList')
    edit()
    tap('#qExtras summary')
    for level in range(2, 6):
        cell(4, level)
        loc('#qAnchors').fill('6')
        loc('#qAnchors').blur()
    cell(4, 1)
    tap('#qSwap')
    capture('manual')
    tap('#qMove')
    loc('#qDest').select_option('0')
    tap('#qAccept')
    tap('#qUndo')
    ui.p.context.set_offline(True)
    save()
    actual = verify()
    assert actual['Udvendigt gelænder 3 m'] + actual['Udvendigt gelænder 2 m'] == 49
    assert actual['Fodspark 3 m'] + actual['Fodspark 2 m'] == 24
    assert actual['Diagonaler 203'] + actual['Bunddiagonal · variant uafklaret'] == 5
    for key, expected in EXPECTED.items():
        print(f'{width}px | {key} | {expected} | {actual[key]}')
    original = snapshot()
    side = original['quick']
    assert [l['height'] for l in side['levels']] == [1000, 3000, 5000, 7000, 9000]
    assert all(l['role']=='work' for l in side['levels'])
    assert [l.get('anchors', {}).get('qty', 0) for l in side['levels']] == [0,6,6,6,6]
    assert [b['length'] for b in side['bays']] == [3000,3000,3000,2000,2000]
    edit()
    tap('#qExtras summary')
    cell(4, 1)
    tap('#qSwap')
    tap('#quickCancel')
    assert snapshot() == original
    ok(f'{width}px · hand counts, stable source IDs, marker, replacement, cancellation and undo')
    return original


def variants():
    edit()
    tap('#qOne')
    cell(3, 5)
    tap('[data-part=ladder]')
    save()
    actual = materials()
    assert actual['Lemdæk 3 m'] == 5 and 'Lemdæk 2 m' not in actual
    assert actual['Heldæk 3 m'] == 25 and actual['Heldæk 2 m'] == 18
    assert actual['Løs stige'] == 5
    tap('#qCloseList')
    # Two adjacent removals on level 2, then one isolated end on level 3.
    for col, level, supports, decks in [(2,2,30,24), (3,2,29,23), (1,3,28,22)]:
        edit()
        cell(col, level)
        loc('#qScope').select_option('cell')
        loc('#qConsole').select_option('')
        tap('#qApply')
        save()
        actual = materials()
        assert actual['Konsol 70'] == supports and actual['Heldæk 3 m'] == decks, actual
        tap('#qCloseList')
    edit()
    loc('#qJob').select_option('roof')
    save()
    actual = materials()
    assert actual['Løs stige'] == 1 and actual['Lemdæk 3 m'] == 1
    assert not any('gelænder' in k or 'Fodspark' in k for k in actual)
    assert 'L-rør' not in actual and 'Ende-G' not in actual
    expect(loc('#quickSketch .notice')).to_contain_text('Montagelag')
    expect(loc('#quickSketch .notice')).to_contain_text('Tagets')
    ok(f'{width}px · offline restart, moved access, shared and end supports, partial roof')


with sync_playwright() as pw:
    for width in (320, 360):
        with TemporaryDirectory() as profile:
            for offline in (False, True):
                context = pw.chromium.launch_persistent_context(
                    profile, executable_path=CHROMIUM, args=['--no-sandbox'], offline=offline,
                    has_touch=True, is_mobile=True, viewport={'width': width, 'height': 850})
                # A restored tab can be in the background with throttled touch events.
                ui.p = context.new_page()
                ui.p.bring_to_front()
                reply = ui.p.goto(url)
                ready(ui.p)
                if offline:
                    assert reply.from_service_worker and not ui.p.evaluate('navigator.onLine')
                    assert snapshot() == original
                    verify()
                    assert snapshot() == original
                    ok(f'{width}px · all lines restored offline')
                    variants()
                else:
                    expect(loc('#offlineState')).to_have_text('Klar til offlinebrug', timeout=20000)
                    original = exercise()
                assert not ui.errors, ui.errors
                context.close()
