"""A gate from a complete, bottom-aligned rectangle in the fitted touch grid."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import mobile as ui
from mobile import eng, expect, layout, loc, ok, ready, saved, sync_playwright, tap, url
from runtime import CHROMIUM

GATE = '[data-batch=gate]'
FOUR = [(2, 1), (1, 0), (2, 0), (1, 1)]  # deliberately out of order


def capture(label):
    layout()
    for selector in ('#quickSketch', '#qGateDialog', '#qDock'):
        if loc(selector).count():
            assert loc(selector).evaluate('e=>e.scrollWidth<=e.clientWidth')
    if folder := os.getenv('SKITSE_SHOTS'):
        ui.p.screenshot(path=str(Path(folder)/f'{width}-{label}.png'))


def fixture(lengths=(3000,)*4, count=3, first=1000):
    return dict(version=1, job='facade', name='Nord', id='north', target=sum(lengths), door=None,
                bays=[dict(length=n, id=f'b{i}') for i, n in enumerate(lengths)],
                levels=[dict(id=f'l{j}', height=first+2000*j, role='work', parts=[]) for j in range(count)])


def read():
    return eng('caseEngine.quickRead()')


def seed(side):
    ui.p.evaluate('s=>flowHost.saveQuick(s,[])', side)
    saved()
    assert read()==side


def save():
    tap('#qSave')
    expect(loc('#quickSketch')).to_have_count(0)
    saved()
    return read()


def materials(expected=None):
    tap('#openQuickSketch')
    tap('#qMaterials')
    rows=loc('#qLines').evaluate("""e=>Array.from(e.children,r=>[
        r.querySelector('summary span').textContent,+r.querySelector('summary b').textContent])""")
    counts=dict(rows)
    assert len(rows)==len(counts)
    if expected:
        actual=tuple(counts.get(k,0) for k in ('Heldæk 3 m','6 m aludrager · 45 cm høj','8 m aludrager · 45 cm høj'))
        assert actual==expected,actual
    tap('#qCloseList')
    return counts


def edit(index=0):
    tap('#openQuickSketch')
    ui.p.locator('[data-side-action=edit]').nth(index).tap()


def field(i,j):
    return f'[data-col="{i}"][data-row="{j}"]'


def check_cells(cells, selector='[aria-pressed=true]'):
    found=ui.p.locator('#qBoard [data-row]'+selector).evaluate_all(
        'els=>els.map(e=>[+e.dataset.col,+e.dataset.row])')
    assert sorted(map(tuple,found))==sorted(cells),found


def select(cells):
    for pos in cells:
        tap(field(*pos))
    check_cells(cells)
    expect(loc('#qCount')).to_have_text(f'{len(cells)} valgt')


def interrupt():
    cdp=ui.p.context.new_cdp_session(ui.p)
    for event,col in [('touchStart',0),('touchMove',3)]:
        r=loc(field(col,0)).bounding_box()
        point=dict(x=r['x']+r['width']/2,y=r['y']+r['height']/2)
        cdp.send('Input.dispatchTouchEvent',dict(type=event,touchPoints=[point]))
    expect(loc('#qCount')).to_have_text('6 valgt')
    cdp.send('Input.dispatchTouchEvent',dict(type='touchCancel',touchPoints=[]))
    cdp.detach()
    expect(loc('#qCount')).to_have_text('4 valgt')
    check_cells(FOUR)
    expect(loc('#qUndo')).to_be_disabled()


def apply(length):
    tap(f'[data-beam="{length}"]')
    tap('#qGateApply')
    expect(loc('#qGateDialog')).to_have_count(0)


def create():
    tap('#qMulti')
    select(FOUR)
    tap(GATE)
    expect(loc('#qGateHeight')).to_have_value('l2')
    apply(6000)
    check_cells(FOUR,'.q-gate')


def change():
    tap(field(2,1))
    tap('[data-edit-gate]')
    expect(loc('#qGateHeight')).to_have_value('l2')
    apply(8000)
    check_cells(FOUR,'.q-gate')
    expect(loc('#qGates')).to_contain_text('8 m')


def remove(remaining=()):
    tap(field(1,1))
    tap('[data-remove-gate]')
    tap('#qGateRemove')
    check_cells(remaining,'.q-gate')


def lifecycle():
    original=fixture()
    seed(original)
    before=materials((12,0,0))
    edit()
    tap('#qMulti')
    select(FOUR)
    interrupt()
    capture('four')
    expect(ui.p.locator(GATE)).to_have_count(1)
    tap(GATE)
    expect(loc('#qGateHeight')).to_have_value('l2')
    expect(loc('#qGateDialog')).to_contain_text('Bredde 6,00 m')
    expect(loc('#qGateArea')).to_contain_text('4 felter')
    expect(loc('#qGateArea')).to_contain_text('Etage 3 · 5,00 m')
    expect(loc('#qGateApply')).to_be_disabled()
    expect(loc('[data-beam][aria-pressed=true]')).to_have_count(0)
    capture('height')
    loc('#qGateHeight').select_option('l1')
    check_cells([(1,0),(2,0)])
    tap('[data-beam="8000"]')
    tap('#qGateCancel')
    check_cells(FOUR)
    expect(loc('#qUndo')).to_be_disabled()
    tap(GATE)
    tap('[data-beam="6000"]')
    expect(loc('#qGatePreview')).to_contain_text('4 × Heldæk 3 m')
    expect(loc('#qGatePreview')).to_contain_text('2 × 6 m aludrager')
    tap('#qGateApply')
    check_cells(FOUR,'.q-gate')
    tap('#qUndo')
    expect(loc('#qUndo')).to_be_disabled()
    check_cells([],'.q-gate')
    capture('undo-create')
    assert save()==original and materials()==before
    edit()
    create()
    six=save()
    gate,=six['gates']
    assert gate==dict(id=gate['id'],level='l0',above='l2',bays=['b1','b2'],removedParts=[],length=6000)
    expected=fixture()
    for level in expected['levels'][:2]:
        level['omitted']=['b1','b2']
    assert six==dict(expected,gates=[gate])
    six_counts=materials((8,2,0))
    edit()
    capture('six')
    change()
    capture('eight')
    tap('#qUndo')
    check_cells(FOUR,'.q-gate')
    capture('undo-length')
    assert save()==six and materials()==six_counts
    edit()
    change()
    eight=save()
    assert eight==dict(six,gates=[dict(gate,length=8000)])
    eight_counts=materials((8,0,2))
    edit()
    remove()
    capture('removed')
    tap('#qUndo')
    check_cells(FOUR,'.q-gate')
    capture('undo-remove')
    assert save()==eight and materials()==eight_counts
    edit()
    remove()
    assert save()==original and materials()==before
    ok(f'{width}px · 12/0/0 → 8/2/0 ↔ 8/0/2 ↔ 12/0/0, exact IDs, cancel, interrupted stroke, undo')
    return six,six_counts


def rejects():
    side=fixture((3000,)*7)
    side['levels'][1].update(omitted=['b6'], parts=[
        dict(kind='swap',id='door',bay='b2',replacement='claw'),
        dict(kind='ladder',id='step',bay='b4')])
    seed(side)
    counts=materials()
    edit()
    tap('#qMulti')
    for cells,reason,label in [
        ([(0,0),(2,0),(0,1),(1,1),(2,1)],'uden huller','hole'),
        ([(1,0),(2,0),(2,1),(3,1)],'samme sammenhængende','shift'),
        ([(1,1),(2,1)],'nederste','floating'),
        ([(0,0),(0,1),(0,2)],'etage over','roof'),
        (FOUR,'Fag 3 · Etage 2 · Dørudskiftning','door'),
        ([(i,j) for i in (3,4) for j in (0,1)],'Fag 5 · Etage 2 · Stigeopgang','ladder'),
        ([(i,j) for i in (5,6) for j in (0,1)],'Fag 7 · Etage 2 er allerede fjernet','missing')]:
        select(cells)
        tap(GATE)
        expect(loc('#qSkipped')).to_contain_text(reason)
        expect(loc('#qGateDialog')).to_have_count(0)
        expect(loc('#qUndo')).to_be_disabled()
        check_cells(cells)
        capture(label)
        tap('#qClear')
    assert save()==side and materials()==counts
    ok(f'{width}px · holes, stagger, no bottom, no deck above, door, ladder, omitted cell all rejected unchanged')


def large(lengths,count,first):
    side=fixture(lengths,count,first)
    seed(side)
    edit()
    tap('[data-role="0"]')
    expect(loc('[data-role="0"]')).to_have_text('A'+str(first//1000))
    tap('#qPlus')
    layout()
    tap('#qMinus')
    tap('#qMulti')
    right=len(lengths)-1
    cells=[(i,j) for i in (right,right-1) for j in (1,0)]
    select(cells)
    expect(loc('#qMinus')).to_be_disabled()
    expect(loc('#qUndo')).to_be_disabled()
    for selector in ('#qSave','#qUndo'):
        expect(loc(selector)).to_be_in_viewport(ratio=1)
    assert loc('#qBoard').evaluate('b=>b.scrollWidth===b.clientWidth && b.scrollHeight===b.clientHeight')
    capture(f'grid-{count}')
    tap(GATE)
    expect(loc('#qGateHeight')).to_have_value('l2')
    expect(loc('#qGateDialog')).to_contain_text('Bredde '+('4,00 m' if lengths[-1]==1000 else '6,00 m'))
    apply(6000)
    check_cells(cells,'.q-gate')
    result=save()
    gate,=result['gates']
    assert gate['bays']==[b['id'] for b in side['bays'][-2:]]
    assert result['levels'][2:]==side['levels'][2:] and gate['above']=='l2'
    ok(f'{width}px · {len(lengths)} × {count} grid, locked levels, zoom, final two bay IDs, fixed save/undo')


def copy_and_resize(six,six_counts):
    seed(six)
    edit()
    tap('#qMulti')
    select(FOUR)
    tap(GATE)
    expect(loc('#qSkipped')).to_contain_text('overlapper')
    check_cells(FOUR)
    expect(loc('#qUndo')).to_be_disabled()
    capture('overlap')
    assert save()==six and materials()==six_counts
    edit()
    tap('#qMulti')
    select([(3,1),(3,0)])
    tap(GATE)
    apply(6000)
    both=save()
    assert len(both['gates'])==2 and both['gates'][0]==six['gates'][0]
    assert both['levels'][-1]==six['levels'][-1]
    materials((6,4,0))
    tap('#openQuickSketch')
    tap('[data-side-action=copy]')
    original,copy=save()['sides']
    assert original==both
    assert len({g['id'] for s in (original,copy) for g in s['gates']})==4
    edit(1)
    tap(field(1,1))
    tap('[data-edit-gate]')
    expect(loc('#qGateHeight')).to_have_value(copy['levels'][2]['id'])
    loc('#qGateHeight').select_option(copy['levels'][1]['id'])
    tap('#qGateApply')
    result=save()
    a,b=result['sides']
    assert a==both and b['gates'][1]==copy['gates'][1]
    assert b['levels'][1]['omitted']==[b['bays'][3]['id']]
    assert b['levels'][2]==copy['levels'][2]
    return result,materials((14,8,0))


def launch(profile,offline=False):
    ctx=pw.chromium.launch_persistent_context(profile,executable_path=CHROMIUM,args=['--no-sandbox'],
        is_mobile=True,has_touch=True,viewport=dict(width=width,height=740),offline=offline)
    ui.p=ctx.new_page()
    reply=ui.p.goto(url)
    ready(ui.p)
    if offline:
        assert reply.from_service_worker and not ui.p.evaluate('navigator.onLine')
    else:
        expect(loc('#offlineState')).to_have_text('Klar til offlinebrug',timeout=20000)
    return ctx


def restore(content):
    assert not read()
    ui.p.context.set_offline(True)
    tap('[data-action=cases]')
    tap('[data-action=files]')
    with ui.p.expect_file_chooser() as picker:
        tap('#importSketch')
    picker.value.set_files(dict(name='sag.html',mimeType='text/html',buffer=content))
    ui.p.wait_for_url('**/?skitse=*')
    expect(loc('#openQuickSketch')).to_be_visible()


with sync_playwright() as pw:
    for width in (320,360):
        with TemporaryDirectory() as profile:
            ctx=launch(profile)
            six,counts=lifecycle()
            rejects()
            large([3000]*11+[1000],5,1000)
            large([3000]*10,15,2000)
            final,totals=copy_and_resize(six,counts)
            ctx.close()
            ctx=launch(profile,True)
            assert read()==final and materials()==totals
            content=ui.download()
            ctx.close()
        with TemporaryDirectory() as fresh:
            ctx=launch(fresh)
            restore(content)
            assert read()==final and materials()==totals
            edit()
            neighbour=[(3,0),(3,1)]
            remove(neighbour)
            tap('#qUndo')
            check_cells(FOUR+neighbour,'.q-gate')
            assert save()==final and materials()==totals
            assert not ui.errors,ui.errors
            ctx.close()
            ok(f'{width}px · overlap, two gates, isolated height edit on copy, offline restart, fresh HTML import')
