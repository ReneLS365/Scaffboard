"""Independent console deck counts, through the saved-case material and packing UI."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import mobile as ui
from mobile import eng, expect, layout, loc, ok, ready, saved, sync_playwright, tap, url
from runtime import CHROMIUM


# One console per work level in bay 2. Bay 1 has none. Quantities are
# (full, half, included in the original full deck line), not catalogue IDs.
HAND = {35: (0, 1, 0), 70: (1, 0, 1), 100: (1, 1, 0), 140: (2, 0, 0)}
CONSOLES = {35:'company-045', 70:'company-044', 100:'company-043', 140:'company-042'}
STOCK = [{'key':'deck:2000', 'label':'Heldæk 2 m', 'qty':9},
         {'key':'deck:3000', 'label':'Heldæk 3 m', 'qty':4},
         {'key':'console:company-043', 'label':'Konsol 100', 'qty':3}]


def catalog():
    path=Path(__file__).resolve().parents[1]/'evidence/bosta70/company-catalog.json'
    profile=json.loads(path.read_text())
    assert profile['automaticAssemblyEnabled'] is False
    items=[p for p in profile['items'] if p['label'].startswith(('Gulvplade ', 'Ståldæk '))]
    for length in (2000,3000):
        names={p['label'] for p in items if p['dimensions']['designation']['length']['valueMm']==length}
        assert names=={f'Gulvplade {length//10}/70', f'Gulvplade {length//10}/35', f'Ståldæk {length//10}/35'}
    assert not any(p['dimensions']['designation']['length']['valueMm']==1000 for p in items)
    assert all(p['dimensions']['effective']['length']['valueMm'] is None for p in items)
    ok('2/3 m designation matches only, effective lengths absent, 1 m absent')


def capture(name):
    if shots := os.getenv('SKITSE_SHOTS'):
        ui.p.screenshot(path=str(Path(shots)/f'{name}-{width}.png'))


def side(name, length, rows, job='facade'):
    bays = [dict(id=f'{name}b{i}', length=length) for i in range(len(rows[0]))]
    levels = []
    for j, row in enumerate(rows):
        parts = [dict(id=f'{name}c{j}-{i}', kind='console', bay=bays[i]['id'],
                      catalogId=CONSOLES[size]) for i, size in enumerate(row) if size]
        levels.append(dict(id=f'{name}l{j}', height=1000+2000*j, role='work', parts=parts))
    return dict(id=name, name=name, version=1, job=job, target=length*len(bays),
                bays=bays, levels=levels)


def add(s, level, bay, kind):
    s['levels'][level]['parts'].append(dict(id=s['id']+kind+str(bay), kind=kind,
                                             bay=s['bays'][bay]['id']))


def fixture(name, length):
    s=side(name, length, [[0,35], [0,100], [0,70], [0,140]])
    add(s, 1, 1, 'ladder')
    return s


def write(*sides, stock=None):
    value=sides[0] if len(sides)==1 else dict(version=2,sides=sides)
    ui.p.evaluate('([s,p])=>flowHost.saveQuick(s,p??undefined)',[value,stock])
    saved()


def materials(partial=True):
    tap('#openQuickSketch')
    tap('#qMaterials')
    if partial:
        expect(loc('#quickSketch .notice')).to_contain_text('Delvis liste · Kræver kontrol')
    else:
        expect(loc('#quickSketch')).not_to_contain_text('Kræver kontrol')
    layout()
    return loc('#qLines').evaluate("""e=>Object.fromEntries(Array.from(e.children,r=>
        [r.querySelector('summary span').textContent,+r.querySelector('summary b').textContent]))""")


def sources():
    groups=ui.p.locator('#qDeckNeeds details')
    for group in groups.all():
        group.locator('summary').tap()
        expect(group.locator('li').first).to_be_visible()
    layout()
    assert loc('#quickSketch').evaluate('d=>d.scrollWidth<=d.clientWidth')
    assert ui.p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    return loc('#qDeckNeeds').evaluate("""e=>Array.from(e.querySelectorAll('li'),
        li=>JSON.parse(li.dataset.source))""")


def check_sides(*sides,stocked=False):
    lines=materials()
    expect(loc('#quickSketch .notice')).not_to_contain_text('Tagets')
    if len(sides)==1:
        capture('console-needs')
    lengths=[s['bays'][1]['length']//1000 for s in sides]
    expected={}
    for m in set(lengths):
        n=lengths.count(m)
        # 7 frame decks and 4 full console decks, plus two half decks.
        expected[f'Heldæk {m} m']=11*n
        expected[f'Halvdæk {m} m']=2*n
        assert lines[f'Lemdæk {m} m']==n
    extra=check_deck_totals(expected)
    if stocked:
        # 11 material decks include 3 outside the old packing balance.
        # The 9 packed still exceed the 8 on the packing line by one.
        assert '1 × Heldæk 2 m · Behov 8 · Pakket 9' in extra,extra
        expect(loc('#qSurplus')).to_contain_text('1 × Heldæk 2 m · behov 8')
    if len(sides)==2 and len(set(lengths))==1:
        row=ui.p.locator('#qLines > details',has_text='Halvdæk 2 m')
        row.locator(':scope > summary').tap()
        expect(row.locator('.q-from b')).to_have_text(['2 stk.','2 stk.'])
        for i,s in enumerate(sides):
            group=row.locator('.q-from').nth(i)
            group.locator('summary').tap()
            expect(group.locator('li')).to_have_count(2)
            trace=group.locator('li').evaluate_all('els=>els.map(e=>JSON.parse(e.dataset.source))')
            assert all(r['side']==s['id'] and r['bay']==s['bays'][1]['id'] for r in trace)
            assert [r['level'] for r in trace]==[level['id'] for level in s['levels'][:2]]
    tap('[data-mode=pack]')
    actual=sources()
    assert len(actual)==5*len(sides)
    for s in sides:
        for j,size in enumerate([35,100,70,140]):
            level=s['levels'][j]
            subset=[r for r in actual if r['side']==s['id'] and r['level']==level['id']]
            for r in subset:
                assert r['bay']==s['bays'][1]['id'] and r['length']==s['bays'][1]['length']
                assert r['choices']==[level['parts'][0]['id']]
                assert r['consoleName']==f'Konsol {size}'
            got=tuple(sum(r['qty'] for r in subset if r['type']==t) for t in ('heldæk','halvdæk'))
            got+= (sum(r['qty'] for r in subset if r['counted']),)
            assert got==HAND[size], (size,got)
            print(f"{width}px | {s['name']} | {s['bays'][1]['length']} mm | {size} cm | {HAND[size]} | {got}")
        length=s['bays'][1]['length']//1000
        expect(loc('#qDeckNeeds')).to_contain_text(
            f"{s['name']} · Fag 2 · dæk 3 m over jord · 1 halvdæk til 100 cm-konsol, faglængde {length} m · uafklaret")
    assert lines['Løs stige']==len(sides)
    summaries=ui.p.locator('#qDeckNeeds summary').all_inner_texts()
    assert len(summaries)==2*len(set(lengths))
    for m in set(lengths):
        n=lengths.count(m)
        for kind,qty,count in [('heldæk',4*n,n),('halvdæk',2*n,0)]:
            assert any(f'{qty} {kind} · fag {m} m' in t and
                       f'Pakbare {count} · Uafklarede {qty-count}' in t for t in summaries)
    for size in HAND:
        assert lines[f'Konsol {size} cm']==2*len(sides)
    tap('[data-mode=all]')
    ok(f'{width}px · {lengths} m · each side 4 full / 2 half in materials, 1 in packing, 0 confirmed deck/console combinations, exact field IDs')


def packing():
    tap('[data-mode=pack]')
    actual=loc('#qPackView').evaluate("""e=>Array.from(e.querySelectorAll('article'),
        a=>[a.dataset.variant,...Array.from(a.querySelectorAll('dd'),d=>+d.textContent)])""")
    # No extra product may enter the packing list under a new key.
    allowed={'foot','pad','frame:2000','end-g','l-tube','ladder','cross:single','cross:double'}
    allowed.update('console:'+id for id in CONSOLES.values())
    allowed.update(f'{kind}:{mm}' for kind in ('deck','hatch','guard','toe') for mm in (2000,3000))
    assert {row[0] for row in actual}==allowed
    assert sorted(row for row in actual if row[0].startswith(('deck:', 'hatch:')))==[
        ['deck:2000',8,9,0],['deck:3000',8,4,4],['hatch:2000',1,0,1],['hatch:3000',1,0,1]]
    assert len(actual)==len(set(row[0] for row in actual))
    assert ['console:company-043',4,3,1] in actual
    assert not any('halvdæk' in t.lower() for t in ui.p.locator('#qPackView strong').all_text_contents())
    expect(loc('#qSurplus')).to_contain_text('1 × Heldæk 2 m')
    tap('[data-mode=rest]')
    expect(loc('[data-variant="deck:2000"]')).to_have_count(0)
    expect(loc('[data-variant="deck:3000"]').locator('dd')).to_have_text(['8','4','4'])
    tap('#qCopyList')
    expect(loc('#qCopyStatus')).to_have_text('Listen er kopieret.')
    text=ui.p.evaluate('navigator.clipboard.readText()')
    assert '2 heldæk til 140 cm-konsol' in text and 'ikke dokumenteret' in text
    assert 'Uafklarede konsoldæk · 10' in text and '70 cm-konsol' not in text
    assert '3 heldæk · fag 2 m' in text and '3 heldæk · fag 3 m' in text
    expect(loc('#qDeckRest')).to_contain_text('Uafklarede konsoldæk · 10')
    for summary in ui.p.locator('#qDeckRest summary').all():
        summary.tap()
    expect(ui.p.locator('#qDeckRest li')).to_have_count(8)
    expect(loc('#qDeckRest')).not_to_contain_text('70 cm-konsol')
    for name in ('Nord','Syd'):
        expect(loc('#qDeckRest')).to_contain_text(name+' · Fag 2 · dæk 7 m over jord')
    layout()
    assert '4 × Heldæk 3 m · Behov 8 · Pakket 4' in text
    assert eng('caseEngine.quickPackedRead()')==STOCK
    tap('#qCloseList')
    ok(f'{width}px · existing deck and console keys, packed 9/4/3 unchanged, surplus 1, remainder 4')


def check_deck_totals(expected):
    rows=loc('#qLines').evaluate("""e=>Array.from(e.children,r=>
        [r.querySelector('summary span').textContent,+r.querySelector('summary b').textContent])""")
    actual=[(name,n) for name,n in rows if name.startswith(('Heldæk ','Halvdæk '))]
    tap('#qCopyList')
    expect(loc('#qCopyStatus')).to_have_text('Listen er kopieret.')
    text=ui.p.evaluate('navigator.clipboard.readText()')
    totals,_,extra=text.partition('\nFor meget pakket\n')
    copied=[line.split(' · ')[0] for line in totals.splitlines()
            if 'heldæk' in line.lower() or 'halvdæk' in line.lower()]
    print(f'{width}px · list {actual}, copy {copied[:4]} ({len(copied)} lines)')
    assert sorted(actual)==sorted(expected.items()),actual
    assert sorted(copied)==sorted(f'{qty} × {label}' for label,qty in expected.items()),copied
    assert 'varenummer' not in text.lower() and 'varenumre' not in text.lower()
    assert 'Ingen montagegodkendelse' in text
    expect(loc('#qDeckNeeds')).to_have_count(0)
    expect(loc('#qLines')).not_to_contain_text('Varenummer')
    return extra


def samsung():
    # Hand count excludes the eleven decks in the frames.
    s=side('Langside',3000,[[100]*11])
    for bay in s['bays'][-2:]:
        bay['length']=1500
    s['target']=30000
    s['frames']=[dict(id=f'row{i}',start='66',hoist=False) for i in range(12)]
    write(s,stock=[])
    materials(partial=False)
    totals={'Heldæk 3 m':18,'Halvdæk 3 m':9,'Heldæk 1,5 m':4,'Halvdæk 1,5 m':2}
    assert not check_deck_totals(totals)
    assert 'Kræver kontrol' not in ui.p.evaluate('navigator.clipboard.readText()')
    trace=loc('#qLines').evaluate('''e=>Object.fromEntries(Array.from(e.children,r=>
        [r.querySelector('summary span').textContent,
         Array.from(r.querySelectorAll('li'),li=>JSON.parse(li.dataset.source))]))''')
    for label,qty in totals.items():
        console=[r for r in trace[label] if r['use']=='konsol']
        frame=[r for r in trace[label] if r['use']=='ramme']
        n=9 if '3 m' in label else 2
        assert len(console)==n and len(frame)==qty-n
        indexes=range(9) if n==9 else range(9,11)
        assert all(r['side']=='Langside' and r['level']=='Langsidel0' and r['qty']==1 for r in console)
        assert [(r['bay'],r['choices']) for r in console]==[(f'Langsideb{i}',[f'Langsidec0-{i}']) for i in indexes]
    line=ui.p.locator('#qLines > details',has_text='Halvdæk 1,5 m')
    line.evaluate("e=>e.scrollIntoView({block:'start'})")
    capture('decks-total')
    line.locator('summary').tap()
    expect(line).to_contain_text('Fag 10 · 1,00 m · konsol')
    capture('decks-trace')
    tap('[data-mode=pack]')
    tap('#qCopyList')
    expect(loc('#qCopyStatus')).to_have_text('Listen er kopieret.')
    assert '18 × Heldæk 3 m' in ui.p.evaluate('navigator.clipboard.readText()')
    expected={('heldæk',3000):9,('halvdæk',3000):9,('heldæk',1500):2,('halvdæk',1500):2}
    actual=sources()
    assert len(actual)==22 and not any(d['counted'] for d in actual)
    for (kind,length),qty in expected.items():
        subset=[d for d in actual if (d['type'],d['length'])==(kind,length)]
        assert sum(d['qty'] for d in subset)==qty
        assert {d['bay'] for d in subset}=={b['id'] for b in s['bays'] if b['length']==length}
    rows=ui.p.locator('#qPackView article')
    decks=[(r.get_attribute('data-variant'),r.locator('dd').first.inner_text())
           for r in rows.all() if 'dæk' in r.locator('strong').inner_text().lower()]
    assert sorted(decks)==[('deck:1500','2'),('deck:3000','9')]
    ok(f'{width}px · 30 m · 9+9 at 3 m, 2+2 at 1.5 m, console decks 22 needed / 0 packable, frames 11')
    expect(loc('#qDeckNeeds')).to_contain_text('Behov 22 · Pakbare 0 · Uafklarede 22')
    for r in rows.all():
        r.locator('[data-done]').tap()
        expect(r.locator('[role=status]')).to_have_text('Gemt på enheden')
    tap('[data-mode=rest]')
    expect(rows).to_have_count(0)
    rest=loc('#qDeckRest')
    expect(rest).to_contain_text('Uafklarede konsoldæk · 22')
    expect(rest.locator('button,input,[data-variant]')).to_have_count(0)
    for (kind,length),qty in expected.items():
        label='3' if length==3000 else '1,5'
        expect(rest).to_contain_text(f'{qty} {kind} · fag {label} m')
    capture('decks-rest')
    for i,summary in enumerate(rest.locator('summary').all()):
        summary.tap()
        if not i:
            expect(rest.locator('li').first).to_be_visible()
            capture('rest-trace')
    expect(rest.locator('li')).to_have_count(22)
    expect(rest).to_contain_text('Langside · Fag 11 · dæk 1 m over jord')
    layout()
    assert loc('#quickSketch').evaluate('e=>e.scrollWidth<=e.clientWidth')
    tap('#qCopyList')
    expect(loc('#qCopyStatus')).to_have_text('Listen er kopieret.')
    text=ui.p.evaluate('navigator.clipboard.readText()')
    assert text.count('Uafklarede konsoldæk · 22')==1
    assert text.count('Langside · Fag ')==22 and 'ikke dokumenteret' in text
    assert 'Ingen mangler' not in text and ' · Pakket ' not in text
    tap('#qCloseList')
    ok(f'{width}px · 22 unresolved in rest and clipboard after all packable rows completed')


def exceptions():
    write(side('Kort',1000,[[35,35,100]]),stock=[])
    lines=materials()
    assert lines['Heldæk 1 m']==4 and lines['Halvdæk 1 m']==3 and lines['Konsol 35 cm']==2 and lines['Konsol 100 cm']==1
    assert lines['Konsol 100 cm / Konsol 35 cm · variant uafklaret']==1
    expect(loc('#quickSketch .notice')).to_contain_text('Rammerække 3 · dæk 1 m over jord · Forskellige konsoltyper')
    tap('[data-mode=pack]')
    assert len(sources())==4
    expect(loc('#qDeckNeeds')).to_contain_text('1 halvdæk til 35 cm-konsol, faglængde 1 m · uafklaret')
    expect(loc('#qDeckNeeds')).to_contain_text('mangler en katalogvariant i denne længde')
    tap('#qCloseList')
    ok(f'{width}px · 1 m unmatched, 3 bays, 4 supports including 1 mixed')

    s=side('Facade',2000,[[70,70,100,0]])
    for i in range(3):
        add(s,0,i,'swap')
    add(s,0,1,'ladder')
    write(s)
    lines=materials()
    assert lines['Klo-dæk 2 m']==2 and lines['Heldæk 2 m']==1
    assert 'Løs stige' not in lines and 'Lemdæk 2 m' not in lines
    assert lines['Udvendigt gelænder 2 m']==3 and lines['Fodspark 2 m']==1
    expect(loc('#qDeckNeeds')).to_have_count(0)
    notice=loc('#quickSketch .notice')
    expect(notice).not_to_contain_text('Tagets')
    messages=notice.locator('small').all_text_contents()
    for i,reason in [(2,'konflikt med opgang'),(3,'mangler kompatibelt dækvalg')]:
        at=f'Facade · Fag {i} · dæk 1 m over jord'
        assert any(at in m and reason in m and 'klo-dæk' in m and 'ikke medregnet' in m for m in messages)
        assert any(at in m and 'Gelænder og fodspark' in m for m in messages)
    assert not any('Fag 1 ·' in m for m in messages)
    capture('console-door')
    tap('#qCloseList')
    write(side('Tag',3000,[[35],[70]],'roof'))
    lines=materials()
    expect(loc('#quickSketch .notice')).to_contain_text('Tagets afslutning er uafklaret')
    expect(loc('#quickSketch .notice')).to_contain_text('dæk 3 m over jord · Gelændere og fodspark')
    assert not any('gelænder' in k or 'Fodspark' in k for k in lines)
    tap('#qCloseList')
    ok(f'{width}px · valid door 2 claws, access conflict, missing compatible deck, separate roof warning')


catalog()
with sync_playwright() as pw:
    for width in (320,360):
        a,b,c=fixture('Nord',2000),fixture('Syd',3000),fixture('Vest',2000)
        with TemporaryDirectory() as profile:
            for offline in (False,True):
                ctx=pw.chromium.launch_persistent_context(profile,executable_path=CHROMIUM,
                    args=['--no-sandbox'],has_touch=True,is_mobile=True,offline=offline,
                    viewport={'width':width,'height':840},permissions=['clipboard-write','clipboard-read'])
                ui.p=ctx.new_page()
                ui.p.bring_to_front()
                reply=ui.p.goto(url)
                ready(ui.p)
                if offline:
                    assert reply.from_service_worker and not ui.p.evaluate('navigator.onLine')
                    assert eng('caseEngine.snapshot()')==before
                else:
                    expect(loc('#offlineState')).to_have_text('Klar til offlinebrug',timeout=20000)
                    samsung()
                    exceptions()
                    for sides in [(a,), (b,), (a,c)]:
                        write(*sides)
                        check_sides(*sides)
                        tap('#qCloseList')
                    write(a,b,stock=STOCK)
                    before=eng('caseEngine.snapshot()')
                    tap('#openQuickSketch')
                    tap('[data-side-action=delete]')
                    tap('#qMaterials')
                    extra=check_deck_totals({'Heldæk 3 m':11,'Halvdæk 3 m':2})
                    assert '9 × Heldæk 2 m · Behov 0 · Pakket 9' in extra
                    tap('[data-mode=pack]')
                    expect(loc('#qDeckNeeds')).to_contain_text('Behov 6 · Pakbare 1 · Uafklarede 5')
                    assert eng('caseEngine.quickPackedRead()')==STOCK
                    tap('#qCloseList')
                    tap('#openQuickSketch')
                    tap('#qRestore')
                    expect(ui.p.locator('.q-side')).to_have_count(2)
                    assert eng('caseEngine.snapshot()')==before
                    tap('#quickCancel')
                check_sides(a,b,stocked=True)
                packing()
                assert eng('caseEngine.snapshot()')==before
                assert not ui.errors,ui.errors
                ctx.close()
        ok(f'{width}px · offline restart, unchanged case and packing')
