"""Independent hand counts for one stored side. Exercise the real touch controls."""
import os
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

import mobile as ui
from quick_access_controls import add_ladder, move_ladder
from mobile import (eng, expect, layout, loc, ok, ready, saved, sync_playwright,
                    tap, url)
from runtime import CHROMIUM


EXPECTED = {
    'Startramme 66 cm med 25 cm indstik': 4,
    'Startramme 80 cm uden indstik': 2,
    'Ramme 2 m': 24, 'Spindelfod': 12, 'Trykudligner': 12,
    'Heldæk 3 m': 26, 'Heldæk 2 m': 18,
    'Lemdæk 3 m': 4, 'Lemdæk 2 m': 1, 'Løs stige': 5,
    'Klo-dæk 2 m': 1, 'Konsol 70 cm': 30,
    'Udvendigt gelænder 3 m': 30, 'Udvendigt gelænder 2 m': 19,
    'Fodspark 3 m': 15, 'Fodspark 2 m': 9,
    'Bunddiagonal · variant uafklaret': 1, 'Diagonaler 203': 4,
    'Enkelt tværgelænder': 16, 'Dobbelt tværgelænder': 10,
    'Ende-G': 2, 'L-rør': 3, 'Hejseramme-top 2 m': 1,
    'Røranker': 24, 'Retvinklet kobling': 24,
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


def materials(partial=True):
    tap('#openQuickSketch')
    tap('#qMaterials')
    if partial:
        expect(loc('#quickSketch .notice')).to_contain_text('Delvis liste · Kræver kontrol')
    else:
        expect(loc('#quickSketch .notice')).to_have_count(0)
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


def door(mode,shot=None,cancel=False,wide=False):
    tap('#qDoorStart')
    expect(loc('#qDoorTitle')).to_have_text('Erstat hoveddækket med et klo-dæk?')
    if mode=='claw':
        expect(loc('#qDoorDialog')).to_contain_text('Ingen konsol eller konsoldæk')
    tap('#qSwapEmpty' if mode=='none' else '#qSwap')
    if mode in ('keep','drop'):
        expect(loc('#qDoorTitle')).to_have_text('Behold konsoldækket?')
        if wide:
            expect(loc('#qDoorDialog')).to_contain_text('1 heldæk à 3 m + 1 halvdæk à 3 m')
        tap('#qKeep' if mode=='keep' else '#qDrop')
    expect(loc('#qDoorTitle')).to_have_text('Før og efter')
    if shot:
        rows=ui.p.locator('#qDoorDialog p').all_inner_texts()
        assert 'Fjernes' in rows[0] and 'Tilføjes' in rows[1] and 'Beholdes' in rows[2]
        if mode=='keep':
            assert 'Heldæk 2 m · ramme' in rows[0] and 'Klo-dæk 2 m' in rows[1]
            assert 'Heldæk 2 m · konsol' in rows[2]
        if mode=='drop':
            assert 'Heldæk 2 m · konsol' in rows[0] and 'Klo-dæk 2 m' in rows[2]
        assert rows[2].count('Konsol 70 cm')==2
        assert loc('#qDoorDialog').evaluate('d=>d.scrollWidth<=d.clientWidth')
        capture('door-'+shot)
    tap('#qDoorCancel' if cancel else '#qDoorApply')
    expect(loc('#qDoorDialog')).to_have_count(0)


def drop_console(original):
    edit()
    cell(4,1)
    door('drop',cancel=True)
    expect(loc('[data-col="3"][data-row="0"] .console')).to_have_count(1)
    door('drop',shot='drop')
    expect(loc('[data-col="3"][data-row="0"] .console')).to_have_count(0)
    tap('#qUndo')
    expect(loc('[data-col="3"][data-row="0"] .console')).to_have_count(1)
    save()
    assert snapshot()==original
    edit()
    cell(4,1)
    door('drop')
    save()
    assert materials()=={**EXPECTED,'Heldæk 2 m':17}
    side=original['quick']
    level=side['levels'][0]
    parts=level['parts']
    removed=next(p for p in parts if p['kind']=='console' and p['bay']==side['bays'][3]['id'])
    assert snapshot()['quick']['levels'][0]['parts']==[
        dict(p,removedConsole=removed) if p['kind']=='swap' else p for p in parts if p!=removed]
    supports=ui.p.locator('#qLines > details').filter(has=ui.p.get_by_text('Konsol 70 cm',exact=True)).locator('li')
    rows=supports.evaluate_all('els=>els.map(e=>JSON.parse(e.dataset.source))')
    for pos,bay in [(4,2),(5,4)]:
        expected=[p['id'] for p in parts if p['kind']=='console' and p['bay']==side['bays'][bay]['id']]
        assert [r['choices'] for r in rows if r['level']==level['id'] and r['position']==pos]==[expected]
    tap('#qCloseList')
    dropped=snapshot()
    edit()
    cell(4,1)
    expect(loc('#qPanel #qDoorStart')).to_have_text('Redigér dør')
    tap('#qDoorStart')
    expect(loc('#qDoorDialog')).to_contain_text('Konsoldæk fjernet')
    expect(loc('#qSwap')).to_have_attribute('aria-pressed','true')
    tap('#qSwap')
    expect(loc('#qDrop')).to_have_attribute('aria-pressed','true')
    tap('#qDrop')
    expect(loc('#qDoorApply')).to_be_disabled()
    tap('#qDoorCancel')
    expect(loc('#qUndo')).to_be_disabled()
    tap('#qDoorStart')
    tap('#qSwap')
    tap('#qKeep')
    tap('#qDoorApply')
    expect(loc('[data-col="3"][data-row="0"] .console')).to_have_count(1)
    tap('#qUndo')
    expect(loc('[data-col="3"][data-row="0"] .console')).to_have_count(0)
    expect(loc('#qUndo')).to_be_disabled()
    tap('#qSwapRemove')
    expect(loc('#qDoorTitle')).to_have_text('Fjern dør?')
    expect(loc('#qDoorDialog')).to_contain_text('1 × Heldæk 2 m · ramme')
    expect(loc('#qDoorDialog')).to_contain_text('1 × Heldæk 2 m · konsol')
    capture('remove-door')
    tap('#qDoorCancel')
    expect(loc('#qUndo')).to_be_disabled()
    tap('#qSwapRemove')
    tap('#qDoorApply')
    expect(loc('[data-col="3"][data-row="0"] .console')).to_have_count(1)
    tap('#qUndo')
    expect(loc('[data-col="3"][data-row="0"] .console')).to_have_count(0)
    expect(loc('#qUndo')).to_be_disabled()
    capture('remove-door-undo')
    save()
    assert snapshot()==dropped and materials()=={**EXPECTED,'Heldæk 2 m':17}
    tap('#qCloseList')
    edit()
    cell(4,1)
    tap('#qSwapRemove')
    tap('#qDoorApply')
    save()
    baseline={**EXPECTED,'Heldæk 2 m':19,'Udvendigt gelænder 2 m':20,'Fodspark 2 m':10}
    del baseline['Klo-dæk 2 m']
    assert materials()==baseline
    tap('#qCloseList')
    # Identical prior parts apart from the removed door; its console kept its ID.
    after=snapshot()['quick']
    assert sorted(after['levels'][0]['parts'],key=lambda p:p['id'])==sorted(
        [p for p in parts if p['kind']!='swap'],key=lambda p:p['id'])
    assert after['levels'][1:]==original['quick']['levels'][1:]
    ambiguous=deepcopy(dropped['quick'])
    next(p for p in ambiguous['levels'][0]['parts'] if p['kind']=='swap').pop('removedConsole')
    ui.p.evaluate('s=>flowHost.saveQuick(s)',ambiguous)
    saved()
    edit()
    cell(4,1)
    tap('#qSwapRemove')
    expect(loc('#qSkipped')).to_contain_text('viser ikke, om det fjernede et konsoldæk')
    expect(loc('#qUndo')).to_be_disabled()
    save()
    assert snapshot()['quick']==ambiguous
    ui.p.evaluate('s=>flowHost.saveQuick(s)',original['quick'])
    saved()
    verify()
    ok(f'{width}px · door removal 19/0, restore one console and prior ID, unchanged/undo/unknown blocked')

    return dropped['quick']


def exercise():
    tap('#openQuickSketch')
    tap('[data-job=facade]')
    for key, value in [('Length','13,00'), ('Height','9'), ('Floors','5')]:
        loc('#quick'+key).fill(value)
    tap('#quickForm button.primary')
    expect(loc('.quick-choice span')).to_have_text('4 × 3 + 1 m')
    tap('[data-quick="1"]')
    expect(loc('.quick-choice[aria-pressed=true] span')).to_have_text('3 + 3 + 3 + 2 + 2 m')
    tap('#quickChoose')
    tap('#qLock')
    tap('[data-part=brace]')
    loc('#qScope').select_option('side')
    loc('#qConsole').select_option(label='Konsol 70 cm')
    tap('#qApply')
    cell(3, 1)
    add_ladder()
    loc('#qScope').select_option('cell')
    cell(3, 5)
    move_ladder(3)
    tap('#qPoint summary')
    loc('#qDoor').fill('10')
    tap('#qDoorForm button')
    tap('#qExtras summary')
    for i, start in enumerate(['66','80','66','66','80','66']):
        ui.p.locator('[data-start]').nth(i).select_option(start)
    tap('[data-hoist="2"]')
    expect(loc('[data-hoist="2"]')).to_have_attribute('aria-pressed','true')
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
    door('keep',shot='keep')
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
    door('none')
    tap('#quickCancel')
    assert snapshot() == original
    ok(f'{width}px · hand counts, stable source IDs, marker, replacement, cancellation and undo')
    return original


def without_claw(original):
    edit()
    cell(4,1)
    tap('#qExtras summary')
    door('none',shot='empty')
    tap('#qUndo')
    expect(loc('#qDoorChoice')).to_contain_text('1 klo-dæk à 2 m')
    door('none')
    save()
    expected=EXPECTED.copy()
    del expected['Klo-dæk 2 m']
    assert materials()==expected
    tap('#qCloseList')
    parts=snapshot()['quick']['levels'][0]['parts']
    old=original['quick']['levels'][0]['parts']
    assert parts==[dict(p,replacement='none') if p['kind']=='swap' else p for p in old]
    tap('#openQuickSketch')
    tap('#qRevert')
    expect(loc('#qRevert')).to_have_count(0)
    assert snapshot()==original
    tap('#quickCancel')
    verify()
    ok(f'{width}px · no replacement 18 full, 0 claw, all other lines identical, both undo paths')


def cases():
    from quick_fixture import legacy_side
    stock=[dict(key='claw:2000',label='Klo-dæk 2 m',qty=2)]
    ui.p.evaluate('args=>flowHost.saveQuick(...args)',[legacy_side(),stock])
    saved()
    original=snapshot()
    assert materials()=={**EXPECTED,'Heldæk 2 m':17,'Klo-dæk 2 m':2}
    tap('#qCloseList')
    edit()
    cell(4,1)
    tap('#qExtras summary')
    expect(loc('#qDoorChoice')).to_contain_text('Tidligere dørvalg')
    expect(ui.p.locator('#qDoorChoice button',has_text='to klo-dæk')).to_have_count(0)
    door('none')
    tap('#quickCancel')
    assert snapshot()==original
    edit()
    cell(4,1)
    tap('#qExtras summary')
    door('keep')
    save()
    verify()
    assert snapshot()['quickPacked']==stock
    tap('#openQuickSketch')
    tap('#qRevert')
    expect(loc('#qRevert')).to_have_count(0)
    assert snapshot()==original
    tap('#quickCancel')
    ok(f'{width}px · old 17/2 unchanged, explicit conversion to 18/1, stock unchanged, restored')

    # A single work cell, without a console or a fixed door marker.
    side=dict(id='test',version=1,job='facade',target=3000,bays=[dict(id='b',length=3000)],
              frames=[dict(id='left',start='66',hoist=False),dict(id='right',start='80',hoist=False)],
              levels=[dict(id='level',height=1000,role='work',parts=[])])
    ui.p.evaluate('s=>flowHost.saveQuick(s,[])',side)
    saved()
    edit()
    tap('#qExtras summary')
    door('claw')
    save()
    actual=materials(partial=False)
    assert actual['Klo-dæk 3 m']==1 and 'Heldæk 3 m' not in actual
    assert 'Dobbelt tværgelænder' not in actual
    tap('#qCloseList')
    edit()
    tap('#qExtras summary')
    door('none')
    save()
    del actual['Klo-dæk 3 m']
    assert materials(partial=False)==actual
    tap('#qCloseList')
    edit()
    loc('#qConsole').select_option(label='Konsol 100 cm')
    tap('#qApply')
    tap('#qExtras summary')
    door('keep',wide=True)
    tap('[data-part=ladder]')
    expect(loc('#qAccessDialog')).to_contain_text('Konflikt med dørvalg')
    expect(loc('#qAccessApply')).to_be_disabled()
    tap('#qAccessCancel')
    save()
    # Older saved conflicts must remain readable even though new ones are blocked.
    old=snapshot()['quick']
    assert {p['kind'] for p in old['levels'][0]['parts']}=={'console','swap'}
    old['levels'][0]['parts'].append(dict(id='legacy-step',kind='ladder',bay='b'))
    ui.p.evaluate('s=>flowHost.saveQuick(s,[])',old)
    saved()
    edit()
    expect(loc('#qStatus')).to_contain_text('konflikt med stigeopgang')
    expect(loc('#qDoorStart')).to_have_count(0)
    save()
    actual=materials()
    assert actual['Heldæk 3 m']==actual['Halvdæk 3 m']==1 and actual['Konsol 100 cm']==2
    assert 'Klo-dæk 3 m' not in actual and 'Lemdæk 3 m' not in actual and 'Løs stige' not in actual
    expect(loc('#quickSketch .notice')).to_contain_text('Fag 1 · dæk 1 m over jord · Dørudskiftning · konflikt med opgang')
    assert {p['kind'] for p in snapshot()['quick']['levels'][0]['parts']}=={'console','ladder','swap'}
    tap('#qCloseList')
    edit()
    tap('#qExtras summary')
    tap('#qSwapRemove')
    tap('#qDoorApply')
    expect(loc('#qDoorStart')).to_have_count(0)
    save()
    actual=materials(partial=False)
    assert actual['Lemdæk 3 m']==actual['Løs stige']==1
    tap('#qCloseList')
    # Removing a console deck at a free end also removes its free-end rail
    # and its outer support. The neighbour still owns the other support.
    end=legacy_side()
    l=end['levels'][0]
    l['parts']=[p for p in l['parts'] if p['kind']!='swap']
    ui.p.evaluate('s=>flowHost.saveQuick(s,[])',end)
    saved()
    before=materials()
    tap('#qCloseList')
    edit()
    cell(5,1)
    tap('#qDoorStart')
    tap('#qSwap')
    tap('#qDrop')
    rows=ui.p.locator('#qDoorDialog p').all_inner_texts()
    assert 'Dobbelt tværgelænder' in rows[0] and 'Konsol 70 cm · række 6' in rows[0]
    assert 'Konsol 70 cm · række 5' in rows[2] and 'Klo-dæk 2 m' in rows[1]
    tap('#qDoorApply')
    save()
    assert materials()=={**before,'Heldæk 2 m':17,'Klo-dæk 2 m':1,'Konsol 70 cm':29,
                         'Udvendigt gelænder 2 m':19,'Fodspark 2 m':9,'Dobbelt tværgelænder':9}
    tap('#qCloseList')
    ok(f'{width}px · free end 30→29 supports, 10→9 double rails, neighbour retained')
    ok(f'{width}px · 3 m without console, ladder conflict preserved, 100 cm console and both decks remain')


def variants():
    edit()
    loc('#qScope').select_option('cell')
    cell(4, 5)
    move_ladder(2)
    save()
    actual = materials()
    assert actual['Lemdæk 3 m'] == 5 and 'Lemdæk 2 m' not in actual
    assert actual['Heldæk 3 m'] == 25 and actual['Heldæk 2 m'] == 19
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
        assert actual['Konsol 70 cm'] == supports and actual['Heldæk 3 m'] == decks, actual
        tap('#qCloseList')
    edit()
    tap('#qPoint summary')
    tap('#qEditLevels')
    loc('#qJob').select_option('roof')
    tap('#qLock')
    save()
    actual = materials()
    assert actual['Løs stige'] == 1 and actual['Lemdæk 3 m'] == 1
    assert not any('gelænder' in k or 'Fodspark' in k for k in actual)
    assert 'L-rør' not in actual and 'Ende-G' not in actual
    expect(loc('#quickSketch .notice')).to_contain_text('Montagelag')
    expect(loc('#quickSketch .notice')).to_contain_text('Tagets')
    ok(f'{width}px · offline restart, moved access, shared and end supports, partial roof')


def copy_door(side):
    ui.p.evaluate('s=>flowHost.saveQuick(s)',side)
    saved()
    tap('#openQuickSketch')
    tap('[data-side-action=copy]')
    save()
    a,b=snapshot()['quick']['sides']
    assert a==side
    swaps=[next(p for p in s['levels'][0]['parts'] if p['kind']=='swap') for s in (a,b)]
    first,second=[p['removedConsole'] for p in swaps]
    assert first['id']!=second['id'] and second['bay']==swaps[1]['bay']==b['bays'][3]['id']
    return snapshot()['quick'],ui.download()


def imported_door(expected,content):
    assert not eng('caseEngine.quickRead()')
    tap('[data-action=cases]')
    tap('[data-action=files]')
    with ui.p.expect_file_chooser() as picker:
        tap('#importSketch')
    picker.value.set_files(dict(name='sag.html',mimeType='text/html',buffer=content))
    ui.p.wait_for_url('**/?skitse=*')
    expect(loc('#openQuickSketch')).to_be_visible()
    assert snapshot()['quick']==expected
    tap('#openQuickSketch')
    ui.p.locator('[data-side-action=edit]').nth(1).tap()
    cell(4,1)
    tap('#qSwapRemove')
    tap('#qDoorApply')
    save()
    a,b=snapshot()['quick']['sides']
    assert a==expected['sides'][0]
    prior=expected['sides'][1]['levels'][0]['parts']
    assert next(p['removedConsole'] for p in prior if p['kind']=='swap') in b['levels'][0]['parts']
    tap('#openQuickSketch')
    tap('#qMaterials')
    totals=dict(loc('#qLines').evaluate("""e=>Array.from(e.children,r=>[
        r.querySelector('summary span').textContent,+r.querySelector('summary b').textContent])"""))
    assert totals['Heldæk 2 m']==36 and totals['Klo-dæk 2 m']==1 and totals['Konsol 70 cm']==60
    tap('#qCloseList')
    ok(f'{width}px · door with removed console copied with distinct IDs, HTML imported offline, removal changes copied side only')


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
                    dropped=drop_console(original)
                    without_claw(original)
                    variants()
                    tap('#qCloseList')
                    cases()
                    expected,content=copy_door(dropped)
                else:
                    expect(loc('#offlineState')).to_have_text('Klar til offlinebrug', timeout=20000)
                    original = exercise()
                assert not ui.errors, ui.errors
                context.close()
        with TemporaryDirectory() as fresh:
            context=pw.chromium.launch_persistent_context(fresh,executable_path=CHROMIUM,args=['--no-sandbox'],
                is_mobile=True,has_touch=True,viewport={'width':width,'height':850})
            ui.p=context.new_page()
            ui.p.bring_to_front()
            ui.p.goto(url)
            ready(ui.p)
            expect(loc('#offlineState')).to_have_text('Klar til offlinebrug',timeout=20000)
            context.set_offline(True)
            imported_door(expected,content)
            assert not ui.errors,ui.errors
            context.close()
