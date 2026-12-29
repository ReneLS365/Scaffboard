"""Independent ladder routes in the packaged app, including old ungrouped steps."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import mobile as ui
from mobile import eng, expect, layout, loc, ok, ready, saved, sync_playwright, tap, url
from quick_access_controls import add_ladder, apply_access, move_ladder
from quick_fixture import legacy_side
from runtime import CHROMIUM


def capture(name):
    layout()
    for selector in ('#quickSketch', '#qAccessDialog'):
        if loc(selector).count():
            assert loc(selector).evaluate('e=>e.scrollWidth<=e.clientWidth')
    assert ui.p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    if shots := os.getenv('SKITSE_SHOTS'):
        ui.p.screenshot(path=str(Path(shots)/f'access-{name}-{width}.png'))


def snapshot():
    return eng('caseEngine.snapshot()')


def edit(i=0):
    tap('#openQuickSketch')
    ui.p.locator('[data-side-action=edit]').nth(i).tap()


def save():
    tap('#qSave')
    expect(loc('#quickSketch')).to_have_count(0)
    saved()


def cell(bay, level=1):
    tap(f'[data-row="{level-1}"][data-col="{bay-1}"]')


def fixture(lengths):
    return dict(id='route-test',version=1,job='facade',target=sum(lengths),door=None,
                bays=[dict(id=f'b{i}',length=n) for i,n in enumerate(lengths)],
                levels=[dict(id=f'l{i}',height=h,role='work',parts=[])
                        for i,h in enumerate((1000,3000,5000))])


def seed(side):
    stock = [dict(key='ladder',label='Løs stige',qty=3)]
    ui.p.evaluate('args=>flowHost.saveQuick(...args)',[side,stock])
    saved()
    assert snapshot()['quick']==side
    assert snapshot()['quickPacked']==stock


def steps(side):
    return [p for l in side['levels'] for p in l['parts'] if p['kind']=='ladder']


def materials(hatches, decks, trace=False):
    tap('#openQuickSketch')
    tap('#qMaterials')
    expect(ui.p.locator('#qPackTools,#qPackView,#qSurplus,[data-mode],#qDeckRest')).to_have_count(0)
    rows=loc('#qLines').evaluate("""e=>Array.from(e.children,r=>[
        r.querySelector('summary span').textContent,+r.querySelector('summary b').textContent])""")
    counts=dict(rows)
    assert len(rows)==len(counts)
    expected={'Løs stige':sum(hatches)} if sum(hatches) else {}
    for kind,values in [('Lemdæk',hatches),('Heldæk',decks)]:
        for length,n in zip(('3','2','1,5'),values):
            if n:
                expected[f'{kind} {length} m']=n
    actual={k:v for k,v in counts.items() if k.startswith(('Lemdæk','Heldæk','Løs stige'))}
    assert actual==expected,(actual,expected)
    if trace:
        line=ui.p.locator('#qLines > details').filter(has_text='Løs stige')
        line.locator('summary').first.tap()
        sources=line.locator('li').evaluate_all("els=>els.map(e=>JSON.parse(e.dataset.source))")
        side=snapshot()['quick']
        assert sorted((s['level'],s['bay'],s['choices'][0]) for s in sources)==sorted(
            (l['id'],p['bay'],p['id']) for l in side['levels'] for p in l['parts'] if p['kind']=='ladder')
        tap('#qCopyList')
        expect(loc('#qCopyStatus')).to_have_text('Listen er kopieret.')
        text=ui.p.evaluate('navigator.clipboard.readText()')
        assert all(f'{n} × {label}' in text for label,n in expected.items())
    tap('#qCloseList')
    return counts


def cancel():
    tap('#qAccessCancel')
    expect(loc('#qAccessDialog')).to_have_count(0)


def grid(n):
    expect(ui.p.locator('#qBoard .ladder')).to_have_count(n)


def create():
    seed(fixture([3000,2000,1500]))
    materials((0,0,0),(3,3,3))
    edit()
    cell(1)
    tap('[data-part=ladder]')
    expect(loc('#qAccessDialog')).to_contain_text('Fag 1 · Etage 3')
    grid(0)
    cancel()
    expect(loc('#qUndo')).to_be_disabled()
    add_ladder()
    cell(2)
    add_ladder()
    grid(6)
    loc('#qBoard').scroll_into_view_if_needed()
    capture('two')
    save()
    original=snapshot()['quick']
    first,second=[p['accessId'] for p in original['levels'][0]['parts']]
    assert first!=second
    for level in original['levels']:
        assert [(p['accessId'],p['bay']) for p in level['parts']]==[(first,'b0'),(second,'b1')]
    initial_counts=materials((3,3,0),(0,0,3),trace=True)
    ok(f'{width}px · two routes, hatch 3/3/0, loose 6, full 0/0/3, six sources and clipboard')
    edit()
    cell(1,3)
    expect(loc('[data-part=ladder]')).to_have_count(0)
    tap('#qMulti')
    cell(1,3)
    tap('[data-batch=ladder]')
    expect(loc('#qAccessApply')).to_be_disabled()
    expect(loc('#qAccessDialog')).to_contain_text('allerede en stige')
    cancel()
    tap('#qMulti')
    tap('#qAccessMove')
    expect(ui.p.locator('[data-target=true]')).to_have_count(1)
    expect(loc('[data-row="2"][data-col="2"]')).to_have_attribute('data-target','true')
    cell(2,3)
    expect(loc('#qStepHint')).to_contain_text('Opgang 2')
    expect(loc('#qAccessApply')).to_have_count(0)
    cell(3,1)
    expect(loc('#qStepHint')).to_contain_text('etage 3')
    tap('#qStopStep')
    expect(loc('#qUndo')).to_be_disabled()
    tap('#qAccessMove')
    cell(3,3)
    expect(loc('#qAccessDialog')).to_contain_text('Etage 3 · Fag 1 → Fag 3')
    capture('move')
    cancel()
    expect(loc('#qUndo')).to_be_disabled()
    save()
    assert snapshot()['quick']==original
    edit()
    cell(1,3)
    move_ladder(2)
    expect(loc('[data-col="2"][data-row="2"] .ladder')).to_be_visible()
    tap('#qUndo')
    expect(loc('[data-col="0"][data-row="2"] .ladder')).to_be_visible()
    expect(loc('[data-col="2"][data-row="2"] .ladder')).to_have_count(0)
    expect(loc('#qUndo')).to_be_disabled()
    save()
    assert snapshot()['quick']==original and materials((3,3,0),(0,0,3))==initial_counts
    edit()
    cell(1,3)
    move_ladder(2)
    save()
    original['levels'][2]['parts'][0]['bay']='b2'
    assert snapshot()['quick']==original
    counts=materials((2,3,1),(1,0,2),trace=True)
    edit()
    cell(3,3)
    tap('#qAccessDelete')
    expect(loc('#qAccessDialog')).to_contain_text('Fag 1 · Etage 1')
    expect(loc('#qAccessDialog')).to_contain_text('Fag 3 · Etage 3')
    apply_access()
    grid(3)
    loc('#qBoard').scroll_into_view_if_needed()
    capture('deleted')
    expect(ui.p.locator('[data-col="1"] .ladder')).to_have_count(3)
    tap('#qUndo')
    grid(6)
    expect(loc('#qUndo')).to_be_disabled()
    loc('#qBoard').scroll_into_view_if_needed()
    capture('undo')
    save()
    assert snapshot()['quick']==original and materials((2,3,1),(1,0,2))==counts
    ok(f'{width}px · rejected duplicate and occupied B, moved A top only, hatch 2/3/1, full 1/0/2, delete A 6 → 3, undo 6 identical')
    return original


def copy_side(original):
    tap('#openQuickSketch')
    tap('[data-side-action=copy]')
    save()
    a,b=snapshot()['quick']['sides']
    assert a==original
    def ids(s):
        return {p[k] for p in steps(s) for k in ('id','accessId','bay')}|{l['id'] for l in s['levels']}
    assert ids(a).isdisjoint(ids(b))
    assert len({p['accessId'] for p in steps(b)})==2
    materials((4,6,2),(2,0,4))
    assert eng("""() => {
        for(const modify of [
          (a,b)=>a.push({...a[0],id:'duplicate',accessId:'different'}),
          (a,b)=>a[0].accessId=a[1].id,
          (a,b)=>b[0].accessId=a[0].accessId,
          (a,b)=>a[0].accessId=''
        ]){
          const bad=caseEngine.snapshot();
          modify(...bad.quick.sides.map(s=>s.levels[0].parts));
          try{caseEngine.validateCase(bad);return false;}catch{}
          try{caseEngine.quickWrite(bad.quick);return false;}catch{}
        }
        return true;
    }""")
    edit(1)
    cell(3,3)
    tap('#qAccessDelete')
    apply_access()
    save()
    result=snapshot()
    assert result['quick']['sides'][0]==original
    assert steps(result['quick']['sides'][1])==[p for p in steps(b) if p['bay']==b['bays'][1]['id']]
    assert result['quickPacked']==[dict(key='ladder',label='Løs stige',qty=3)]
    return result,materials((2,6,1),(4,0,5))


def blocked_grid_targets():
    side=fixture([3000]*6)
    bottom=side['levels'][0]
    bottom['omitted']=['b3','b4']
    bottom['parts']=[dict(kind='ladder',id='first',bay='b0',accessId='route-a'),
                     dict(kind='ladder',id='second',bay='b1',accessId='route-b'),
                     dict(kind='swap',id='door',bay='b2',replacement='claw')]
    side['gates']=[dict(id='gate',level='l0',bays=['b3'],length=6000)]
    seed(side)
    edit()
    tap('[data-hoist="1"]')
    expect(loc('#qPanel')).to_contain_text('Rammerække 2')
    tap('#qGoStart')
    expect(ui.p.locator('#qManual [data-start]').nth(1)).to_be_focused()
    expect(loc('#qMove')).to_have_count(0)
    ui.p.locator('#qManual [data-start]').nth(1).select_option('66')
    tap('#qUndo')
    expect(ui.p.locator('#qManual [data-start]').nth(1)).to_have_value('')
    tap('#qUndo')
    expect(loc('#qUndo')).to_be_disabled()
    tap('#qMulti')
    expect(loc('#qPanel')).to_be_hidden()
    cell(1)
    expect(loc('[data-batch=brace]')).to_be_visible()
    tap('#qMulti')
    cell(1)
    tap('#qAccessMove')
    target=loc('[data-target=true]')
    expect(target).to_have_count(1)
    expect(target).to_have_attribute('data-col','5')
    for bay,reason in [(2,'Opgang 2'),(3,'dørvalg'),(4,'port'),(5,'fjernet')]:
        cell(bay)
        expect(loc('#qStepHint')).to_contain_text(reason)
        expect(loc('#qAccessDialog')).to_have_count(0)
    tap('#qPlus')
    tap('#qMinus')
    target.scroll_into_view_if_needed()
    box=target.bounding_box()
    point=dict(x=box['x']+box['width']/2,y=box['y']+box['height']/2)
    session=ui.p.context.new_cdp_session(ui.p)
    for event,points in [('touchStart',[point]),('touchMove',[{**point,'y':point['y']-25}]),
                         ('touchCancel',[])]:
        session.send('Input.dispatchTouchEvent',dict(type=event,touchPoints=points))
    session.detach()
    expect(loc('#qAccessDialog')).to_have_count(0)
    expect(loc('[data-source=true]')).to_have_attribute('data-col','0')
    target.tap()
    expect(loc('#qAccessDialog')).to_contain_text('Fag 1 → Fag 6')
    cancel()
    expect(loc('#qUndo')).to_be_disabled()
    save()
    assert snapshot()['quick']==side
    ok(f'{width}px · only valid grid target highlighted, other ladder/door/gate/omission rejected, zoom and interrupted touch preserved both steps')


def conflicts():
    side=fixture([3000]*6)
    bottom=side['levels'][0]
    bottom['omitted']=['b3','b4']
    bottom['parts']=[dict(kind='swap',id='swap',bay='b2',replacement='claw'),
                     dict(kind='ladder',id='existing',bay='b5')]
    side['gates']=[dict(id='gate',level='l0',bays=['b3'],length=6000)]
    seed(side)
    edit()
    cell(1)
    loc('#qScope').select_option('cell')
    add_ladder()
    cell(2)
    add_ladder()
    grid(3)
    tap('#qUndo')
    grid(2)
    tap('#qUndo')
    grid(1)
    loc('#qScope').select_option('bay')
    cell(4,2)
    tap('[data-part=ladder]')
    expect(loc('#qAccessDialog')).to_contain_text('Fag 4 · Etage 1 · Feltet indgår i en port')
    expect(loc('#qAccessDialog')).to_contain_text('Fag 4 · Etage 2 · Lemdæk')
    cancel()
    tap('#qMulti')
    for i in range(1,7):
        cell(i)
    tap('[data-batch=ladder]')
    reasons=['Fag 3 · Etage 1 · Konflikt med dørvalg','Fag 4 · Etage 1 · Feltet indgår i en port',
             'Fag 5 · Etage 1 · Feltet er fjernet','Fag 6 · Etage 1 · Her er allerede en stige']
    for reason in reasons:
        expect(loc('#qAccessDialog')).to_contain_text(reason)
    capture('conflicts')
    cancel()
    grid(1)
    expect(loc('#qUndo')).to_be_disabled()
    expect(loc('#qCount')).to_have_text('6 valgt')
    tap('[data-batch=ladder]')
    apply_access()
    expect(loc('#qCount')).to_have_text('0 valgt')
    for reason in reasons:
        expect(loc('#qSkipped')).to_contain_text(reason)
    grid(3)
    tap('#qUndo')
    grid(1)
    expect(loc('#qUndo')).to_be_disabled()
    save()
    assert snapshot()['quick']==side
    edit()
    tap('#qMulti')
    for i in range(1,7):
        cell(i)
    tap('[data-batch=ladder]')
    apply_access()
    save()
    actual=snapshot()['quick']
    added=actual['levels'][0]['parts'][2:]
    assert [p['bay'] for p in added]==['b0','b1'] and len({p['accessId'] for p in added})==2
    bottom['parts']+=added
    assert actual==side
    materials((3,0,0),(12,0,0))
    # A conflict with the second ladder in imported data must also be reported.
    bottom['parts'].append(dict(kind='swap',id='overlap',bay='b0',replacement='claw'))
    seed(side)
    edit()
    expect(loc('#qStatus')).to_contain_text('konflikt med stigeopgang · fag 1')
    tap('#quickCancel')
    assert snapshot()['quick']==side
    materials((2,0,0),(12,0,0))
    ok(f'{width}px · mixed selection +2, door/port/omission/duplicate skipped, batch undo, second ladder conflict warned')


def legacy():
    side=legacy_side()
    seed(side)
    original=snapshot()
    counts=materials((4,1,0),(26,17,0))
    edit()
    cell(3,1)
    expect(loc('.q-access')).to_contain_text('Tidligere stigefelt')
    expect(loc('#qAccessDelete')).to_have_text('Slet trin')
    tap('#quickCancel')
    assert snapshot()==original and materials((4,1,0),(26,17,0))==counts
    ok(f'{width}px · ungrouped legacy side unchanged, 4 + 1 hatches and 5 ladders')


def launch(pw,profile,offline=False):
    ctx = pw.chromium.launch_persistent_context(profile,executable_path=CHROMIUM,args=['--no-sandbox'],
        is_mobile=True,has_touch=True,viewport={'width':width,'height':850},offline=offline,
        permissions=['clipboard-write','clipboard-read'])
    ui.p = ctx.new_page()
    ui.p.bring_to_front()
    reply = ui.p.goto(url)
    ready(ui.p)
    if offline:
        assert reply.from_service_worker and not ui.p.evaluate('navigator.onLine')
    else:
        expect(loc('#offlineState')).to_have_text('Klar til offlinebrug',timeout=20000)
    return ctx


with sync_playwright() as pw:
    for width in (320,360):
        with TemporaryDirectory() as profile:
            ctx = launch(pw,profile)
            legacy()
            blocked_grid_targets()
            conflicts()
            original = create()
            final,totals = copy_side(original)
            assert not ui.errors,ui.errors
            ctx.close()
            ctx = launch(pw,profile,True)
            assert snapshot()==final and materials((2,6,1),(4,0,5))==totals
            content = ui.download()
            assert not ui.errors,ui.errors
            ctx.close()
        with TemporaryDirectory() as fresh:
            ctx = launch(pw,fresh)
            assert not eng('caseEngine.quickRead()')
            ctx.set_offline(True)
            tap('[data-action=cases]')
            tap('[data-action=files]')
            with ui.p.expect_file_chooser() as picker:
                tap('#importSketch')
            picker.value.set_files(dict(name='sag.html',mimeType='text/html',buffer=content))
            ui.p.wait_for_url('**/?skitse=*')
            expect(loc('#openQuickSketch')).to_be_visible()
            assert snapshot()['quick']==final['quick'] and materials((2,6,1),(4,0,5))==totals
            assert snapshot()['quickPacked']==final['quickPacked']
            edit(1)
            grid(3)
            tap('#quickCancel')
            ok(f'{width}px · separate IDs, original 6 + copy 3, offline restart, HTML import in fresh profile and old stock')
            assert not ui.errors,ui.errors
            ctx.close()
