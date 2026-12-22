"""Free console deck ends on a saved five-level facade."""
import mobile as ui
from mobile import eng, expect, layout, loc, ok, ready, saved, sync_playwright, tap, url
from quick_fixture import legacy_side
from runtime import CHROMIUM


DOUBLE='Dobbelt tværgelænder'
KEY='cross:double'


def facade(*columns, part='company-044'):
    side=legacy_side()
    for level in side['levels']:
        level['parts']=[]
    side['levels'][2]['parts']=[dict(id=f'choice{i}',bay=f'b{i}',kind='console',catalogId=part)
                                for i in columns]
    return side


def write(side, packed=0):
    stock=[dict(key=KEY,label=DOUBLE,qty=packed)] if packed else []
    ui.p.evaluate('args=>flowHost.saveQuick(...args)',[side,stock])
    saved()


def materials(expected):
    tap('#openQuickSketch')
    tap('#qMaterials')
    counts=loc('#qLines').evaluate("""e=>Object.fromEntries(Array.from(e.children,r=>
        [r.querySelector('summary span').textContent,+r.querySelector('summary b').textContent]))""")
    assert counts.get(DOUBLE,0)==expected, (expected,counts.get(DOUBLE,0))
    assert counts['Enkelt tværgelænder']==16 and counts['Ende-G']==2
    layout()
    return counts


def balance(need,packed):
    for mode in ('pack','rest'):
        tap(f'[data-mode={mode}]')
        row=loc('[data-variant="cross:double"]')
        if mode=='rest' and need<=packed:
            expect(row).to_have_count(0)
        else:
            expect(row.locator('dd')).to_have_text([str(need),str(packed),str(max(0,need-packed))])
        if packed>need:
            expect(loc('#qSurplus')).to_contain_text(f'{packed-need} × {DOUBLE} · behov {need}')
        else:
            expect(loc('#qSurplus')).to_be_empty()
    tap('#qCloseList')


def exercise(width):
    write(facade(),10)
    materials(0)
    balance(0,10)
    write(facade(2))
    materials(0)
    tap('#qCloseList')
    ok(f'{width}px · no decks 0, middle only 0, old stock 10 surplus')
    for col,pos,part in [(0,1,'company-044'),(4,6,'company-044'),(4,6,'company-043')]:
        write(facade(col,part=part))
        materials(1)
        line=ui.p.locator('#qLines > details',has_text=DOUBLE)
        line.locator('summary').tap()
        expect(line.locator('li')).to_have_count(1)
        source=line.locator('li').evaluate('e=>JSON.parse(e.dataset.source)')
        assert source==dict(side='original',level='floor2',bay=f'b{col}',row=f'r{pos-1}',
                            position=pos,choices=[f'choice{col}'],qty=1),source
        balance(1,0)
    ok(f'{width}px · left/right 1 at 5 m, including deck with unresolved product')

    door=facade(0)
    parts=door['levels'][2]['parts']
    parts.append(dict(id='swap',kind='swap',bay='b0'))
    write(door)
    assert materials(1)['Klo-dæk 3 m']==2
    tap('#qCloseList')
    parts.append(dict(id='access',kind='ladder',bay='b0'))
    write(door)
    assert materials(0)['Konsol 70 cm']==2
    expect(loc('#quickSketch .notice')).to_contain_text('Fag 1 · dæk 5 m over jord · Venstre ende')
    expect(loc('#quickSketch .notice')).to_contain_text('Dobbelt tværgelænder uafklaret')
    tap('#qCloseList')
    ok(f'{width}px · replacement deck retained, conflicting placement unresolved')

    write(legacy_side(),10)
    original=eng('caseEngine.snapshot()')
    before=materials(10)
    assert len(before)==27
    balance(10,10)
    tap('#openQuickSketch')
    tap('#quickResume')
    tap('[data-col="0"][data-row="2"]')
    loc('#qScope').select_option('cell')
    loc('#qConsole').select_option('')
    tap('#qApply')
    tap('#qSave')
    expect(loc('#quickSketch')).to_have_count(0)
    saved()
    after=materials(9)
    assert after=={**before,DOUBLE:9,'Heldæk 3 m':25,'Konsol 70 cm':29}
    # The next bay still uses the shared support at row 2 on this level.
    sources=ui.p.locator('#qLines > details',has_text='Konsol 70 cm').locator('li')
    assert sources.evaluate_all("""els=>els.some(el=>{
        const s=JSON.parse(el.dataset.source)
        return s.row==='r1' && s.level==='floor2' && s.choices.join()==='c2-1'
    })""")
    balance(9,10)
    assert eng('caseEngine.quickPackedRead()')==original['quickPacked']
    tap('#openQuickSketch')
    tap('#qRevert')
    expect(loc('#qRevert')).to_have_count(0)
    assert eng('caseEngine.snapshot()')==original
    tap('#quickCancel')
    assert materials(10)==before
    balance(10,10)
    ok(f'{width}px · 13 m: 10 → 9 → 10, shared support retained, packed 10, surplus 1 then 0, all 27 lines restored')


with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=CHROMIUM,args=['--no-sandbox'])
    for width in (320,360):
        ui.p=browser.new_page(has_touch=True,is_mobile=True,viewport={'width':width,'height':840})
        ui.p.goto(url)
        ready(ui.p)
        exercise(width)
        assert not ui.errors,ui.errors
        ui.p.close()
    browser.close()
