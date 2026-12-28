"""Nominal manual start frames, row identity, one-step undo and offline persistence."""
from collections import Counter
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import mobile as ui
from mobile import eng, expect, layout, loc, ok, ready, saved, sync_playwright, tap, url
from quick_fixture import legacy_side
from runtime import CHROMIUM


# Old keys must still designate the same two choices.
VARIANTS = {
    '66-15': '66 cm med 15 cm indstik',
    '66': '66 cm med 25 cm indstik',
    '66-0': '66 cm uden indstik',
    '80-15': '80 cm med 15 cm indstik',
    '80-25': '80 cm med 25 cm indstik',
    '80': '80 cm uden indstik',
    '100-15': '100 cm med 15 cm indstik',
    '100-25': '100 cm med 25 cm indstik',
    '100-0': '100 cm uden indstik',
    '150-15': '150 cm med 15 cm indstik',
    '150-25': '150 cm med 25 cm indstik',
    '150-0': '150 cm uden indstik',
}
MIXED = ['66','80','66','66','80','66']
STOCK = [dict(key='start:66',label='Startramme 66 cm med 25 cm indstik',qty=3)]


def capture(name):
    layout()
    for selector in ('#quickSketch','#qStartDialog'):
        if loc(selector).count():
            assert loc(selector).evaluate('e=>e.scrollWidth<=e.clientWidth')
    assert ui.p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    if shots := os.getenv('SKITSE_SHOTS'):
        ui.p.screenshot(path=str(Path(shots)/f'frames-{name}-{width}.png'))


def snapshot():
    return eng('caseEngine.snapshot()')


def seed(side):
    ui.p.evaluate('args=>flowHost.saveQuick(...args)',[side,STOCK])
    saved()
    assert snapshot()['quick']==side and snapshot()['quickPacked']==STOCK


def edit(index=0):
    tap('#openQuickSketch')
    ui.p.locator('[data-side-action=edit]').nth(index).tap()
    tap('#qExtras summary')


def save():
    tap('#qSave')
    expect(loc('#quickSketch')).to_have_count(0)
    saved()


def rows():
    return ui.p.locator('[data-start]').evaluate_all('els=>els.map(e=>[e.dataset.start,e.value])')


def bulk(key,apply=True,shot=None):
    loc('#qStartAll').select_option(label=VARIANTS[key])
    before=rows()
    tap('#qStartUse')
    expect(loc('#qStartDialog')).to_contain_text(f'alle {len(before)} rammerækker')
    expect(loc('#qStartDialog')).to_contain_text(VARIANTS[key])
    assert rows()==before
    if shot:
        capture(shot)
    tap('#qStartApply' if apply else '#qStartCancel')
    expect(loc('#qStartDialog')).to_have_count(0)
    assert rows()==([[rid,key] for rid,_ in before] if apply else before)


def materials(*sides,shot=None):
    tap('#openQuickSketch')
    tap('#qMaterials')
    expect(ui.p.locator('#qPackTools,#qPackView,#qSurplus,[data-mode],#qDeckRest')).to_have_count(0)
    expected=Counter()
    sources={}
    for side in sides:
        for i,row in enumerate(side['frames'],1):
            label='Startramme '+VARIANTS[row['start']]
            expected[label]+=1
            sources.setdefault(label,[]).append((side['id'],row['id'],i,1))
    lines=ui.p.locator('#qLines > details')
    values=lines.evaluate_all("""els=>els.map(e=>[
        e.querySelector('summary span').textContent,+e.querySelector('summary b').textContent])""")
    counts=dict(values)
    assert len(counts)==len(values)
    actual={label:n for label,n in values if label.startswith('Startramme')}
    assert actual==expected,(actual,expected)
    if shot:
        start=lines.filter(has_text='Startramme').first
        if shot=='trace':
            start.locator('summary').first.tap()
        start.evaluate("e=>e.scrollIntoView({block:'start'})")
        capture(shot)
    for i,(label,n) in enumerate(values):
        if label not in expected:
            continue
        line=lines.nth(i)
        if len(sides)>1:
            line.locator('summary').first.tap()
            for group in line.locator('details.q-from').all():
                group.locator('summary').tap()
        expect(line.locator('li')).to_have_count(n)
        trace=line.locator('li').evaluate_all("els=>els.map(e=>JSON.parse(e.dataset.source))")
        assert [(s['side'],s['row'],s['position'],s['qty']) for s in trace]==sources[label]
    tap('#qCopyList')
    expect(loc('#qCopyStatus')).to_have_text('Listen er kopieret.')
    text=ui.p.evaluate('navigator.clipboard.readText()')
    assert sorted(s for s in text.splitlines() if ' × Startramme ' in s)==sorted(
        f'{n} × {label}' for label,n in expected.items())
    assert 'effektive montagemål' in text
    tap('#qCloseList')
    return {k:v for k,v in counts.items() if k not in actual}


def all_variants():
    side=dict(id='twelve',version=1,job='facade',target=33000,door=None,
              bays=[dict(id=f'b{i}',length=3000) for i in range(11)],
              levels=[dict(id='low',height=1000,role='work',parts=[])])
    seed(side)
    edit()
    initial=rows()
    assert len(initial)==len({rid for rid,_ in initial})==12
    for selector in ('#qStartAll','[data-start]'):
        choices=loc(selector).evaluate('e=>[...e.options].filter(o=>o.value).map(o=>[o.value,o.text])')
        assert len(choices)==12 and dict(choices)==VARIANTS
    bulk('66-15',apply=False)
    expect(loc('#qUndo')).to_be_disabled()
    bulk('66-15',shot='66-15')
    tap('#qUndo')
    assert rows()==initial
    save()
    assert snapshot()['quick']==side  # Undo must not create frame records.
    edit()
    bulk('66-15')
    ids=[rid for rid,_ in rows()]
    for rid,key in zip(ids,VARIANTS):
        loc(f'[data-start="{rid}"]').select_option(label=VARIANTS[key])
    save()
    side['frames']=[dict(id=rid,start=key,hoist=False) for rid,key in zip(ids,VARIANTS)]
    assert snapshot()['quick']==side
    materials(side,shot="twelve")
    assert eng("""()=>{
      for(const value of ['0,80','66-25','80-0','66-10',66,null]){
        const bad=caseEngine.snapshot();
        bad.quick.frames[0].start=value;
        try{caseEngine.validateCase(bad);return false;}catch{}
        try{caseEngine.quickWrite(bad.quick);return false;}catch{}
      }
      return true;
    }""")
    assert snapshot()['quick']==side
    ok(f'{width}px · 12 distinct options, 12 single-quantity lines including 66/15, sources and clipboard, invalid aliases rejected')


def exercise():
    side=legacy_side()
    side['name']='Vest'
    # Separate gate, door and ladder. Leave the existing hoist on row 3.
    base=side['levels'][0]
    base['omitted']=['b0','b1']
    base['parts']=[p for p in base['parts'] if p['bay'] not in base['omitted']]
    side['gates']=[dict(id='opening',level=base['id'],bays=base['omitted'],length=6000)]
    for i,row in enumerate(side['frames']):
        row.update(id=f'row-{20-2*i}',start='100-15')
    seed(side)
    counts=materials(side)
    edit()
    loc('#qStartAll').select_option('100-15')
    expect(loc('#qStartUse')).to_be_disabled()
    expect(loc('#qStartStatus')).to_contain_text('allerede')
    expect(loc('#qUndo')).to_be_disabled()
    bulk('66',apply=False)
    expect(loc('#qUndo')).to_be_disabled()
    bulk('66',shot='all')
    for i in (1,4):
        rid=side['frames'][i]['id']
        loc(f'[data-start="{rid}"]').select_option(label=VARIANTS['80'])
    mixed=[[row['id'],key] for row,key in zip(side['frames'],MIXED)]
    assert rows()==mixed
    loc('#qStarts').evaluate("e=>e.scrollIntoView({block:'start'})")
    capture('mixed')
    bulk('150-25',apply=False)
    assert rows()==mixed
    bulk('150-25')
    loc('#qStarts').evaluate("e=>e.scrollIntoView({block:'start'})")
    capture('before-undo')
    loc('#qStartAll').select_option('150-25')
    expect(loc('#qStartUse')).to_be_disabled()
    tap('#qUndo')
    assert rows()==mixed
    loc('#qStarts').evaluate("e=>e.scrollIntoView({block:'start'})")
    capture('undo')
    assert snapshot()['quick']==side
    save()
    for row,key in zip(side['frames'],MIXED):
        row['start']=key
    assert snapshot()['quick']==side
    assert [l['height'] for l in side['levels']]==[1000,3000,5000,7000,9000]
    # Invoke the packaged engine against saved frame IDs. A nearest-height
    # reference must leave the mixed manual choices, deck elevations and stock intact.
    before=snapshot()
    proposals=eng("""() => {
        const side=caseEngine.quickRead();
        return caseEngine.quickStartSuggestions({deckMm:side.levels[0].height,padMm:10,
            allowedKeys:['200-15'],rows:side.frames.map(r=>({id:r.id,innerGroundMm:0,outerGroundMm:0}))});
    }""")
    assert proposals['issues']==[] and [r['id'] for r in proposals['rows']]==[r['id'] for r in side['frames']]
    assert all(r['recommended']['deltaMm']==1260 for r in proposals['rows'])
    assert snapshot()==before
    assert materials(side,shot='trace')==counts
    ok(f'{width}px · six rows 66/25, rows 2 and 5 → 80/0, 150/25 then one undo → 4+2, same IDs, 1/3/5/7/9 m, gate, door, ladder, hoist and other counts')
    tap('#openQuickSketch')
    tap('[data-side-action=copy]')
    tap('#qExtras summary')
    bulk('66-15')
    save()
    original,copy=snapshot()['quick']['sides']
    assert original==side
    assert {r['id'] for r in original['frames']}.isdisjoint(r['id'] for r in copy['frames'])
    assert [r['start'] for r in copy['frames']]==['66-15']*6
    edit(1)
    rid=copy['frames'][2]['id']
    loc(f'[data-start="{rid}"]').select_option('66')
    tap('#qUndo')
    save()
    assert snapshot()['quick']['sides']==[side,copy]
    assert snapshot()['quickPacked']==STOCK
    assert materials(side,copy)=={k:2*v for k,v in counts.items()}
    return snapshot()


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
            ctx=launch(pw,profile)
            legacy=legacy_side()
            seed(legacy)
            old=snapshot()
            edit()
            assert [v for _,v in rows()]==MIXED
            bulk('66-15')
            tap('#quickCancel')
            assert snapshot()==old
            materials(legacy)
            previous=ui.download()
            all_variants()
            final=exercise()
            ctx.close()
            ctx=launch(pw,profile,True)
            assert snapshot()==final
            materials(*final['quick']['sides'])
            current=ui.download()
            ctx.close()
        for content,expected in [(previous,old),(current,final)]:
            with TemporaryDirectory() as fresh:
                ctx=launch(pw,fresh)
                assert not eng('caseEngine.quickRead()')
                ctx.set_offline(True)
                tap('[data-action=cases]')
                tap('[data-action=files]')
                with ui.p.expect_file_chooser() as picker:
                    tap('#importSketch')
                picker.value.set_files(dict(name='sag.html',mimeType='text/html',buffer=content))
                ui.p.wait_for_url('**/?skitse=*')
                expect(loc('#openQuickSketch')).to_be_visible()
                quick=expected['quick']
                assert snapshot()['quick']==quick and snapshot()['quickPacked']==STOCK
                materials(*quick.get('sides',[quick]))
                edit()
                assert [v for _,v in rows()]==MIXED
                tap('#quickCancel')
                assert snapshot()['quick']==quick
                ctx.close()
        assert not ui.errors,ui.errors
        ok(f'{width}px · independent copy 6 × 66/15, unchanged stock, offline restart, legacy and new HTML imported offline into separate fresh profiles')
