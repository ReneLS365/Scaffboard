"""New draft defaults, manual exceptions, and the boundary with stored choices."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import mobile as ui
from mobile import eng, expect, layout, loc, ok, ready, saved, sync_playwright, tap, url
from quick_access_controls import add_ladder
from runtime import CHROMIUM


def capture(label,selector=None):
    if selector:
        loc(selector).evaluate("e=>e.scrollIntoView({block:'start'})")
    layout()
    for element in ('#quickSketch','#qDock','#qFoundationDialog'):
        if loc(element).count():
            assert loc(element).evaluate('e=>e.scrollWidth<=e.clientWidth')
    if dest:=os.getenv('SKITSE_SHOTS'):
        ui.p.screenshot(path=str(Path(dest)/f'{width}-{label}.png'))


def read():
    return eng('caseEngine.quickRead()')


def save():
    tap('#qSave')
    expect(loc('#quickSketch')).to_have_count(0)
    saved()
    return read()


def materials():
    tap('#openQuickSketch')
    tap('#qMaterials')
    result=loc('#qLines').evaluate("""e=>Array.from(e.children,r=>[
        r.querySelector('summary span').textContent,+r.querySelector('summary b').textContent,
        Array.from(r.querySelectorAll('li'),li=>li.dataset.source)])""")
    tap('#qCloseList')
    return result


def create(top='9,30',manual=False):
    tap('#openQuickSketch')
    if loc('#qAdd').is_visible():
        tap('#qAdd')
    tap('[data-job=facade]')
    for key,value in [('Length','13'),('Height',top),('Floors','5')]:
        loc('#quick'+key).fill(value)
    if manual:
        tap('#qPick')
        for length in (3000,3000,3000,1500,1500,1000):
            tap(f'[data-length="{length}"]')
        tap('#qUse')
    else:
        tap('#quickForm button.primary')
        tap('#quickChoose')
    tap('#qLock')
    expect(loc('#qUndo')).to_be_disabled()
    expect(loc('#qMinus')).to_be_disabled()
    assert loc('#qBoard').evaluate('e=>e.scrollHeight===e.clientHeight && e.scrollWidth===e.clientWidth')
    expect(loc('#qFoundationDialog')).to_have_count(0)


def rows():
    return ui.p.locator('[data-start]').evaluate_all('els=>els.map(e=>[e.dataset.start,e.value])')


def row(n):
    return ui.p.locator('[data-foundation-row]').nth(n-1)


def foot(height,kind='normal'):
    return dict(heightMm=height,type=kind)


def initial():
    create()
    expect(ui.p.locator('[data-role]')).to_have_text(['A9,3','A7,3','A5,3','A3,3','A1,3'])
    capture('grid')
    initial_rows=rows()
    ids=[rid for rid,_ in initial_rows]
    assert len(set(ids))==6 and initial_rows==[[k,'66-15'] for k in ids]
    assert not read()
    tap('#qExtras summary')
    expect(loc('#qAutoStart')).to_contain_text('66 cm med 15 cm indstik')
    expect(loc('#qAutoStart')).to_contain_text('Trykudligner 4 cm')
    expect(loc('#qStartWarning')).to_be_hidden()
    capture('panel','#qStarts')
    expect(ui.p.locator('#qStartAll optgroup option')).to_have_count(15)
    expect(loc('#qStartAll option[value="66-15"]')).to_contain_text('bygger 81 cm')
    for i in range(6):
        expect(ui.p.locator('[data-start-row]').nth(i)).to_contain_text(
            'Inderfod Almindelig · 45 cm · Yderfod Almindelig · 45 cm')
    return ids


def manual_exception():
    tap('#qSuggestStarts')
    expect(loc('#qFlatGround')).to_have_attribute('aria-pressed','true')
    expect(loc('[data-measure=pad]')).to_have_value('4')
    expect(loc('[data-measure=flat]')).to_have_value('0')
    expect(ui.p.locator('[data-measure=pad]')).to_have_count(1)
    expect(loc('#qFoundationUse')).to_be_disabled()
    loc('#qFoundationVariant').select_option('66-15')
    r=row(2)
    r.locator('summary').tap()
    r.locator('[data-measure=outer]').fill('-30')
    expect(r.locator('[data-row-fit]')).to_have_text(
        'Præcist · 66 cm med 15 cm indstik · Inderfod Almindelig · 45 cm · Yderfod Lang · 75 cm')
    capture('slope','[data-foundation-row]:nth-of-type(2)')
    r.locator('[data-row-start-use]').tap()
    expect(loc('#qFoundationDialog')).to_have_count(0)
    expect(ui.p.locator('[data-start-row]').nth(1)).to_contain_text('Yderfod Lang · 75 cm')
    expect(ui.p.locator('[data-auto-start]')).to_have_count(1)


def change_pad():
    tap('#qSuggestStarts')
    loc('[data-measure=pad]').fill('5')
    expect(row(2).locator('[data-row-fit]')).to_contain_text('Manuelt valg bevares')
    expect(row(2).locator('[data-row-fit]')).to_contain_text('passer ikke')
    expect(loc('#qFoundationSummary')).to_contain_text('5 rækker ændres.')
    tap('#qFoundationUse')
    expect(loc('#qFoundationDialog')).to_have_count(0)
    expect(loc('#qStartWarning')).to_contain_text('Række 2')
    capture('conflict','#qStartWarning')
    for i in range(6):
        expect(ui.p.locator('[data-start-row]').nth(i)).to_contain_text(
            'Yderfod Lang · 75 cm' if i==1 else 'Yderfod Almindelig · 44 cm')


def lifecycle():
    ids=initial()
    tap('#qSuggestStarts')
    loc('[data-measure=flat]').fill('10')
    tap('#qFoundationCancel')
    expect(loc('#qFoundationDialog')).to_have_count(0)
    expect(loc('#qUndo')).to_be_disabled()
    ui.p.locator('[data-start]').nth(2).select_option('80')
    assert rows()==[[rid,'80' if i==2 else '66-15'] for i,rid in enumerate(ids)]
    expect(ui.p.locator('[data-start-row]').nth(2)).to_contain_text('Yderfod Almindelig · 46 cm')
    tap('[data-auto-start]')
    assert rows()==[[rid,'66-15'] for rid in ids]
    tap('#qUndo')
    assert rows()[2]==[ids[2],'80']
    tap('#qUndo')
    expect(loc('#qUndo')).to_be_disabled()
    manual_exception()
    change_pad()
    tap('#qUndo')
    expect(loc('#qStartWarning')).to_be_hidden()
    expect(ui.p.locator('[data-start-row]').nth(1)).to_contain_text('Yderfod Lang · 75 cm')
    expect(loc('#qAutoStart')).to_contain_text('Trykudligner 4 cm')
    tap('#qUndo')
    expect(loc('#qUndo')).to_be_disabled()
    expect(loc('[data-auto-start]')).to_have_count(0)
    capture('undo','#qStarts')
    tap('#qSuggestStarts')
    row(2).locator('summary').tap()
    expect(row(2).locator('[data-measure=outer]')).to_have_value('0')
    tap('#qFoundationCancel')
    expect(loc('#qFoundationDialog')).to_have_count(0)
    tap('#qExtras summary')
    tap('#qPlus')
    tap('#qMinus')
    tap('[data-role="0"]')
    expect(loc('#qUndo')).to_be_disabled()
    tap('[data-col="0"][data-row="0"]')
    tap('#qDoorStart')
    tap('#qSwap')
    tap('#qDoorApply')
    tap('[data-col="3"][data-row="0"]')
    add_ladder()
    tap('#qMulti')
    for i in (1,2):
        for j in (0,1):
            tap(f'[data-col="{i}"][data-row="{j}"]')
    tap('[data-batch=gate]')
    tap('[data-beam="6000"]')
    tap('#qGateApply')
    original=save()
    assert original['frames']==[dict(id=k,hoist=False,start='66-15',feet=[foot(450),foot(450)]) for k in ids]
    assert [l['height'] for l in original['levels']]==[1300,3300,5300,7300,9300]
    assert all(l['role']=='work' for l in original['levels'])
    assert len(original['gates'])==1
    counts={name:n for name,n,_ in materials()}
    assert counts['Startramme 66 cm med 15 cm indstik']==6
    assert counts['Spindelfod']==counts['Trykudligner']==12 and 'Lang spindelfod' not in counts
    assert counts['6 m aludrager · 45 cm høj']==2 and counts['Klo-dæk 3 m']==1
    assert sum(count for label,count in counts.items() if label.startswith('Lemdæk'))==5
    ok(f'{width}px · no foundation taps, 6 × 66/15, 12 × 450 mm, manual 450/750, pad conflict, undo both, openings + ladder')
    return original


def other_sides(original):
    tap('#openQuickSketch')
    tap('[data-side-action=copy]')
    expect(loc('#qAutoStart')).to_have_count(0)
    expect(loc('#qUndo')).to_be_disabled()
    a,b=save()['sides']
    assert a==original
    assert {r['id'] for r in a['frames']}.isdisjoint(r['id'] for r in b['frames'])
    assert [dict(r,id='') for r in b['frames']]==[dict(r,id='') for r in a['frames']]
    create(top='8,79')
    expect(loc('#qStartWarning')).to_contain_text('+1 cm · kote 80 cm')
    expect(loc('#qStartWarning')).to_contain_text('kræver valg')
    assert all(not key for _,key in rows())
    capture('near')
    tap('#qExtras summary')
    tap('#qSuggestStarts')
    expect(row(1).locator('[data-row-fit]')).to_contain_text('+1 cm · kote 80 cm')
    expect(loc('#qFoundationUse')).to_be_disabled()
    row(1).locator('summary').tap()
    row(1).locator('[data-measure=outer]').fill('-110')
    expect(row(1).locator('[data-row-fit]')).to_have_text('Ingen fælles kote')
    tap('#qFoundationCancel')
    expect(loc('#qFoundationDialog')).to_have_count(0)
    a2,b2,near=save()['sides']
    assert a2==a and b2==b and near['levels'][0]['height']==790
    assert all(not r['start'] and 'feet' not in r for r in near['frames'])
    create(top='9,40',manual=True)
    assert len(rows())==7
    side=save()['sides'][-1]
    assert [l['height'] for l in side['levels']]==[1400,3400,5400,7400,9400]
    assert len(side['bays'])==6 and len({r['id'] for r in side['frames']})==7
    assert all(r['start']=='66' and r['feet']==[foot(450),foot(450)] for r in side['frames'])
    counts={name:n for name,n,_ in materials()}
    assert counts['Startramme 66 cm med 15 cm indstik']==12
    assert counts['Startramme 66 cm med 25 cm indstik']==7
    assert counts['Spindelfod']==counts['Trykudligner']==2*(6+6+6+7)
    create()
    tap('#qExtras summary')
    manual_exception()
    mixed=save()['sides'][-1]
    assert mixed['frames'][1]['feet']==[foot(450),foot(750,'long')]
    assert all(r['feet']==[foot(450),foot(450)] for i,r in enumerate(mixed['frames']) if i!=1)
    after={name:n for name,n,_ in materials()}
    assert after['Spindelfod']==counts['Spindelfod']+11 and after['Lang spindelfod']==1
    assert after['Startramme 66 cm med 15 cm indstik']==18
    ok(f'{width}px · copy, 790 mm unchanged, 800 mm reference only, six manual bays → seven rows at 1400 mm')


def launch(profile,offline=False,address=url):
    ctx=pw.chromium.launch_persistent_context(profile,executable_path=CHROMIUM,args=['--no-sandbox'],
        has_touch=True,is_mobile=True,offline=offline,viewport=dict(width=width,height=740))
    ui.p=ctx.new_page()
    ui.p.bring_to_front()
    reply=ui.p.goto(address)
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


def legacy():
    # Saved #40 shape, including one mixed pair and a hand-picked frame without settings.
    side=dict(id='old',version=1,name='Vest',job='facade',target=13000,door=None,
        bays=[dict(id=f'b{i}',length=n) for i,n in enumerate([3000]*4+[1000])],
        levels=[dict(id=f'l{i}',height=1300+2000*i,role='work',parts=[]) for i in range(5)],
        frames=[dict(id=f'r{i}',hoist=False,start='66-15',feet=[foot(450),foot(450)]) for i in range(6)])
    side['frames'][1]['feet'][1]=foot(750,'long')
    side['frames'][4]=dict(id='r4',hoist=False,start='80')
    ui.p.evaluate('s=>flowHost.saveQuick(s,[])',side)
    saved()
    assert read()==side
    lines=materials()
    counts={name:n for name,n,_ in lines}
    assert counts['Spindelfod']==11 and counts['Lang spindelfod']==1
    assert counts['Startramme 66 cm med 15 cm indstik']==5
    assert counts['Startramme 80 cm uden indstik']==1
    return side,lines


def unchanged(side,lines):
    assert read()==side and materials()==lines
    tap('#openQuickSketch')
    tap('#quickResume')
    expect(loc('#qAutoStart')).to_have_count(0)
    tap('#qPlus')
    tap('#qMinus')
    tap('#qExtras summary')
    tap('#qSuggestStarts')
    expect(loc('[data-measure=pad]')).to_have_value('')
    expect(loc('#qFlatGround')).to_have_attribute('aria-pressed','false')
    tap('#qFoundationCancel')
    expect(loc('#qFoundationDialog')).to_have_count(0)
    expect(loc('#qUndo')).to_be_disabled()
    capture('legacy','[data-start-row]:nth-of-type(2)')
    assert save()==side and materials()==lines


with sync_playwright() as pw:
    for width in (320,360):
        with TemporaryDirectory() as profile:
            ctx=launch(profile)
            original=lifecycle()
            other_sides(original)
            final=read()
            counts=materials()
            ctx.close()
            ctx=launch(profile,True)
            assert read()==final and materials()==counts
            ctx.close()
        with TemporaryDirectory() as profile:
            ctx=launch(profile)
            side,lines=legacy()
            ctx.close()
            ctx=launch(profile,True)
            unchanged(side,lines)
            content=ui.download()
            ctx.close()
        with TemporaryDirectory() as fresh:
            ctx=launch(fresh)
            restore(content)
            unchanged(side,lines)
            imported=ui.p.url
            ctx.close()
            ctx=launch(fresh,True,imported)
            unchanged(side,lines)
            assert not ui.errors,ui.errors
            ctx.close()
            ok(f'{width}px · offline restart, legacy 11+1 and all material sources preserved, fresh HTML import')
