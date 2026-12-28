"""Manual and suggested start frames, one-step undo and offline persistence."""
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
    '200-0': '200 cm uden indstik',
    '200-15': '200 cm med 15 cm indstik',
    '200-25': '200 cm med 25 cm indstik',
}
MIXED = ['66','80','66','66','80','66']
STOCK = [dict(key='start:66',label='Startramme 66 cm med 25 cm indstik',qty=3)]


def capture(name):
    layout()
    for selector in ('#quickSketch','#qStartDialog','#qFoundationDialog'):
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
    loc('#qStartAll').select_option(key)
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
    side=dict(id='fifteen',version=1,job='facade',target=42000,door=None,
              bays=[dict(id=f'b{i}',length=3000) for i in range(14)],
              levels=[dict(id='low',height=1000,role='work',parts=[])])
    seed(side)
    edit()
    initial=rows()
    assert len(initial)==len({rid for rid,_ in initial})==15
    for selector in ('#qStartAll','[data-start]'):
        groups=loc(selector).evaluate("""select=>[...select.querySelectorAll('optgroup')].map(
            group=>[group.label,[...group.children].map(o=>[o.value,o.text])])""")
        choices={key:label for _,options in groups for key,label in options}
        assert [label for label,_ in groups]==['66 cm','80 cm','100 cm','150 cm','200 cm']
        assert len(choices)==15 and choices.keys()==VARIANTS.keys()
        for label,options in groups:
            nominal=int(label.split()[0])
            assert [text.split(' · ')[0] for _,text in options]==['Uden indstik','15 cm indstik','25 cm indstik']
            assert [text.split(' · ')[1] for _,text in options]==[f'bygger {nominal+cm} cm' for cm in (0,15,25)]
        assert choices['66-15']=='15 cm indstik · bygger 81 cm'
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
        loc(f'[data-start="{rid}"]').select_option(key)
    save()
    side['frames']=[dict(id=rid,start=key,hoist=False) for rid,key in zip(ids,VARIANTS)]
    assert snapshot()['quick']==side
    materials(side,shot="fifteen")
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
    ok(f'{width}px · 15 grouped options and individual material lines including 66/15, sources and clipboard, invalid aliases rejected')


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
        loc(f'[data-start="{rid}"]').select_option('80')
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


def propose():
    tap('#qSuggestStarts')
    expect(loc('#qFoundationDialog')).to_be_visible()


def measure_row(i, inner, outer):
    row=ui.p.locator('[data-foundation-row]').nth(i)
    for kind,value in [('inner',inner),('outer',outer)]:
        row.locator(f'[data-measure={kind}]').fill(value)
    return row.locator('[data-row-fit]')


def suggested_frames():
    side=legacy_side()
    for i,level in enumerate(side['levels']):
        level['height']=1300+i*2000
    seed(side)
    counts=materials(side)
    before=snapshot()
    edit()
    propose()
    expect(loc('#qFoundationUse')).to_be_disabled()
    expect(loc('#qFoundationSummary')).to_contain_text('6 · mangler mål')
    expect(loc('#qFoundationDialog')).to_contain_text('Første dæks overside · 130 cm')
    assert loc('[data-measure=pad]').count()==1
    expect(loc('[data-measure=pad]')).to_have_attribute('inputmode','decimal')
    loc('#qFoundationVariant').select_option('66-15')
    loc('[data-measure=pad]').fill('1')
    expect(measure_row(0,'0','0')).to_have_text(
        'Præcist · 66 cm med 15 cm indstik · Inderfod Almindelig · 48 cm · Yderfod Almindelig · 48 cm')
    negative=measure_row(1,'0','30')
    ui.p.locator('[data-foundation-row]').nth(1).get_by_role('button',name='Skift fortegn for jord ved yderfod').tap()
    expect(negative).to_have_text(
        'Præcist · 66 cm med 15 cm indstik · Inderfod Almindelig · 48 cm · Yderfod Lang · 78 cm')
    expect(measure_row(3,'0','-110')).to_have_text('Ingen fælles kote')
    loc('[data-measure=pad]').fill('0')
    expect(ui.p.locator('[data-row-fit]').nth(0)).to_contain_text('49 cm')
    loc('[data-measure=pad]').fill('1')
    negative.evaluate("e=>e.scrollIntoView({block:'center'})")
    capture('mixed-feet')
    tap('#qFoundationCancel')
    expect(loc('#qUndo')).to_be_disabled()
    assert snapshot()==before
    expect(loc(f'[data-start="{side["frames"][0]["id"]}"] option[value="66-15"]')).to_contain_text('Præcist')
    expect(loc(f'[data-start="{side["frames"][3]["id"]}"] option[value="66-15"]')).to_contain_text('Ingen fælles kote')

    def mixed_proposal():
        propose()
        loc('#qFoundationVariant').select_option('')
        expect(measure_row(1,'0','-50')).to_contain_text('Yderfod Lang · 98 cm')
        expect(measure_row(2,'60','60')).to_contain_text('+7 cm · kote 137 cm')
        expect(measure_row(4,'0','')).to_have_text('Mangler mål')
        expect(loc('#qFoundationSummary')).to_have_text(
            '2 rækker ændres. Uændret: 1 · afvigelse · 1 · ingen fælles kote · 2 · mangler mål.')
    original_rows=rows()
    mixed_proposal()
    capture('mass-preview')
    tap('#qFoundationUse')
    expect(loc('#qFoundationDialog')).to_have_count(0)
    assert rows()[:2]==[[rid,'66-15'] for rid,_ in original_rows[:2]] and rows()[2:]==original_rows[2:]
    expect(ui.p.locator('[data-start-row]').nth(1)).to_contain_text('Yderfod Lang · 98 cm')
    tap('#qUndo')
    assert rows()==original_rows
    expect(loc('#qUndo')).to_be_disabled()
    ui.p.locator('[data-start-row]').nth(1).scroll_into_view_if_needed()
    capture('mass-undo')
    save()
    assert snapshot()==before and materials(side)==counts

    edit()
    propose()
    loc('[data-measure=pad]').fill('1')
    measure_row(0,'0','0')
    measure_row(3,'0','-110')
    tap('#qFoundationCancel')
    mixed_proposal()
    tap('#qFoundationUse')
    expect(loc('#qFoundationDialog')).to_have_count(0)
    rid=side['frames'][1]['id']
    loc(f'[data-start="{rid}"]').select_option('200-25')
    expect(ui.p.locator('[data-start-row]').nth(1)).not_to_contain_text('Yderfod')
    tap('#qUndo')
    expect(ui.p.locator('[data-start-row]').nth(1)).to_contain_text('Yderfod Lang · 98 cm')
    save()
    for i,(outer_type,outer_mm) in enumerate([('normal',480),('long',980)]):
        side['frames'][i].update(start='66-15',feet=[dict(type='normal',heightMm=480),
                                                    dict(type=outer_type,heightMm=outer_mm)])
    assert snapshot()['quick']==side
    assert counts['Spindelfod']==12
    assert materials(side)=={**counts,'Spindelfod':11,'Lang spindelfod':1}
    assert eng("""()=> {
      const bad=caseEngine.snapshot();
      bad.quick.frames[1].feet[1].heightMm=1001;
      try{caseEngine.validateCase(bad);return false;}catch{return true;}
    }""")
    tap('#openQuickSketch')
    tap('[data-side-action=copy]')
    save()
    original,copied=snapshot()['quick']['sides']
    assert original==side
    assert original['frames'][1]['id']!=copied['frames'][1]['id']
    assert copied['frames'][1]['feet']==original['frames'][1]['feet']
    edit(1)
    loc(f'[data-start="{copied["frames"][1]["id"]}"]').select_option('200-25')
    save()
    copied['frames'][1]['start']='200-25'
    del copied['frames'][1]['feet']
    final=snapshot()
    assert final['quick']['sides']==[side,copied] and final['quickPacked']==STOCK
    assert materials(side,copied)=={**{k:2*v for k,v in counts.items()},'Spindelfod':23,'Lang spindelfod':1}
    ok(f'{width}px · active proposals 2 of 6, 11 normal + 1 long = 12 feet, cancel and one undo, manual 200/25 on copy only')
    return final


def near_foundation():
    side=legacy_side()
    for i,level in enumerate(side['levels']):
        level['height']=910+i*2000
    seed(side)
    edit()
    propose()
    loc('#qFoundationVariant').select_option('66-15')
    loc('[data-measure=pad]').fill('1')
    expect(measure_row(0,'0','0')).to_have_text(
        '+1 cm · kote 92 cm · 66 cm med 15 cm indstik · Inderfod Almindelig · 10 cm · Yderfod Almindelig · 10 cm')
    expect(loc('#qFoundationSummary')).to_contain_text('0 rækker ændres')
    expect(loc('#qFoundationUse')).to_be_disabled()
    capture('deviation')
    tap('#qFoundationCancel')
    tap('#quickCancel')
    assert snapshot()['quick']==side

def flat_foundations():
    side=legacy_side()
    for i,level in enumerate(side['levels']):
        level['height']=1300+i*2000
    seed(side)
    before=materials(side)
    edit()
    propose()
    output=ui.p.locator('[data-row-fit]')
    loc('[data-measure=pad]').fill('0')
    for i in range(6):
        measure_row(i,'0','0')
    rowwise=output.all_text_contents()
    tap('#qFoundationUse')
    expect(loc('#qFoundationDialog')).to_have_count(0)
    save()
    expected=snapshot()['quick']
    assert expected['levels']==side['levels']
    expected_counts=materials(expected)
    assert expected_counts==before

    seed(side)
    edit()
    propose()
    expect(loc('#qFlatGround')).to_have_attribute('aria-pressed','false')
    tap('#qFlatGround')
    expect(loc('#qFlatGround')).to_have_attribute('aria-pressed','true')
    assert ui.p.locator('#qFoundationDialog input:visible').count()==2
    loc('[data-measure=pad]').fill('0')
    expect(loc('#qFoundationUse')).to_be_disabled()
    expect(output).to_have_text(['Mangler mål']*6)
    loc('[data-measure=flat]').fill('0')
    expect(output).to_have_text(rowwise)
    expect(loc('#qFoundationSummary')).to_have_text('6 rækker ændres.')
    capture('flat-preview')

    row=ui.p.locator('[data-foundation-row]').nth(2)
    row.locator('summary').tap()
    row.locator('[data-measure=inner]').fill('60')
    expect(output.nth(2)).to_contain_text('+6 cm')
    expect(loc('#qFoundationSummary')).to_contain_text('5 rækker ændres. Uændret: 1 · afvigelse.')
    capture('flat-exception')
    tap('#qFlatGround')
    expect(row.locator('[data-measure=inner]')).to_have_value('')
    measure_row(1,'-5','0')
    tap('#qFlatGround')
    expect(row.locator('[data-measure=inner]')).to_have_value('60')
    loc('[data-measure=flat]').fill('10')
    expect(row.locator('[data-measure=inner]')).to_have_value('60')
    expect(row.locator('[data-measure=outer]')).to_have_value('10')
    expect(ui.p.locator('[data-foundation-row]').nth(1).locator('[data-measure=inner]')).to_have_value('10')
    tap('#qFlatGround')
    expect(ui.p.locator('[data-foundation-row]').nth(1).locator('[data-measure=inner]')).to_have_value('-5')
    tap('#qFlatGround')
    tap('#qFoundationCancel')
    expect(loc('#qFoundationDialog')).to_have_count(0)
    expect(loc('#qUndo')).to_be_disabled()
    assert snapshot()['quick']==side
    assert [v for _,v in rows()]==MIXED

    propose()
    row.locator('summary').tap()
    assert row.locator('[data-row-start] optgroup').count()==5
    assert row.locator('[data-row-start] option[value]:not([value=""])').count()==15
    row.locator('[data-row-start]').select_option('200-25')
    row.locator('[data-row-start-use]').tap()
    expect(loc('#qFoundationDialog')).to_have_count(0)
    assert [v for _,v in rows()]==MIXED[:2]+['200-25']+MIXED[3:]
    tap('#qUndo')
    assert [v for _,v in rows()]==MIXED

    propose()
    loc('[data-measure=flat]').fill('0')
    expect(loc('#qFoundationSummary')).to_contain_text('5 rækker ændres.')
    tap('#qFoundationUse')
    expect(loc('#qFoundationDialog')).to_have_count(0)
    assert rows()[2]==[side['frames'][2]['id'],MIXED[2]]
    tap('#qUndo')
    expect(loc('#qUndo')).to_be_disabled()
    assert [v for _,v in rows()]==MIXED
    capture('flat-undo')
    propose()
    row.locator('summary').tap()
    row.locator('[data-ground-reset]').tap()
    expect(output).to_have_text(rowwise)
    tap('#qFoundationUse')
    save()
    assert snapshot()['quick']==expected and materials(expected)==expected_counts

    tap('#openQuickSketch')
    tap('[data-side-action=copy]')
    save()
    quick=snapshot()['quick']
    a,b=quick['sides']
    assert a==expected and [r['feet'] for r in b['frames']]==[r['feet'] for r in a['frames']]
    assert set(r['id'] for r in a['frames']).isdisjoint(r['id'] for r in b['frames'])
    ui.p.context.set_offline(True)
    assert ui.p.reload().from_service_worker
    ready(ui.p)
    assert snapshot()['quick']==quick
    assert materials(a,b)=={k:2*v for k,v in expected_counts.items()}
    content=ui.download()
    ui.p.context.set_offline(False)
    ok(f'{width}px · flat two inputs = row-wise amounts, blank/zero, isolated override, cancel, manual choice, one undo, copied and reopened offline')
    return content,snapshot()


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
            exercise()
            near_foundation()
            flat_html,flat_result=flat_foundations()
            final=suggested_frames()
            ctx.close()
            ctx=launch(pw,profile,True)
            assert snapshot()==final
            materials(*final['quick']['sides'])
            current=ui.download()
            ctx.close()
        for content,expected in [(previous,old),(current,final),(flat_html,flat_result)]:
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
                assert [v for _,v in rows()]==[row['start'] for row in quick.get('sides',[quick])[0]['frames']]
                tap('#quickCancel')
                assert snapshot()['quick']==quick
                ctx.close()
        assert not ui.errors,ui.errors
        ok(f'{width}px · independent 200/25 copy, stored feet and unchanged stock, offline restart, legacy and new HTML imported offline into separate fresh profiles')
