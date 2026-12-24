"""One case-wide anchor total, including pre-grouping stock and shared supports."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import mobile as ui
from mobile import eng, expect, layout, loc, ok, ready, saved, sync_playwright, tap, url
from runtime import CHROMIUM


def side(name, consoles, anchors):
    bays=[dict(id=f'{name}b{i}',length=2000) for i in range(len(consoles))]
    levels=[]
    for j,(qty,material) in enumerate(anchors):
        parts=[] if j else [dict(id=f'{name}c{i}',kind='console',catalogId=part,bay=bays[i]['id'])
                             for i,part in enumerate(consoles)]
        levels.append(dict(id=f'{name}l{j}',height=1000+j*2000,role='work',parts=parts,
                           anchors=dict(id=f'{name}a{j}',qty=qty,catalogId=material)))
    return dict(version=1,id=name,name=name,job='facade',target=2000*len(bays),bays=bays,levels=levels)


# Two equal neighbours give three supports on A. The mixed row on B is
# unresolved and not assigned to either width. Both ends are counted.
A=side('Nord',['company-045']*2,[(2,'company-075'),(3,'company-076')])
B=side('Syd',['company-045','company-045','company-044'],[(1,None)])
STOCK=[dict(key='anchor:company-075',label='Rør anker alu',qty=1),
       dict(key='anchor:company-076',label='Rør anker stål',qty=2),
       dict(key='anchor:unknown',label='Røranker · variant uafklaret',qty=1),
       dict(key='console:company-045',label='Konsol 35',qty=2)]


def snapshot():
    return eng('caseEngine.snapshot()')


def capture(name):
    layout()
    assert ui.p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    assert loc('#quickSketch').evaluate('d=>d.scrollWidth<=d.clientWidth')
    if shots := os.getenv('SKITSE_SHOTS'):
        ui.p.screenshot(path=str(Path(shots)/f'{name}-{width}.png'))


def materials():
    tap('#openQuickSketch')
    tap('#qMaterials')


def details(label):
    return ui.p.locator('#qLines > details').filter(has=ui.p.get_by_text(label,exact=True))


def check_counts():
    materials()
    labels=loc('#qLines').evaluate("""e=>Array.from(e.children,r=>
        [r.querySelector('summary span').textContent,+r.querySelector('summary b').textContent])""")
    counts=dict(labels)
    assert len(labels)==len(counts)
    assert {k:n for k,n in labels if k.startswith('Konsol')}=={
        'Konsol 35 cm':5,'Konsol 70 cm':1,'Konsol 70 cm / Konsol 35 cm · variant uafklaret':1}
    expect(loc('#quickSketch .notice')).to_contain_text('Forskellige konsoltyper')
    for label in ('Røranker','Retvinklet kobling','Rawlplug','Øjeskrue'):
        assert counts[label]==6
    assert [k for k in counts if 'anker' in k.lower()]==['Røranker']
    for label,totals in [('Konsol 35 cm',[3,2]),('Røranker',[5,1])]:
        line=details(label)
        line.locator(':scope > summary').tap()
        expect(line.locator('.q-from b')).to_have_text([str(q)+' stk.' for q in totals])
        for i,s in enumerate((A,B)):
            group=line.locator('.q-from').nth(i)
            group.locator('summary').tap()
            expect(group.locator('li').first).to_be_visible()
            rows=group.locator('li').evaluate_all('els=>els.map(e=>JSON.parse(e.dataset.source))')
            assert sum(r['qty'] for r in rows)==totals[i]
            assert all(r['side']==s['id'] for r in rows)
            if label=='Røranker':
                assert [(r['level'],r['choices'],r['qty']) for r in rows]==[
                    (l['id'],[l['anchors']['id']],l['anchors']['qty']) for l in s['levels']]
            else:
                assert all(r['level']==s['levels'][0]['id'] for r in rows)
                assert rows[1]['choices']==[s['name']+'c0',s['name']+'c1']
                expect(group).to_contain_text('i fag 2')
        line.evaluate("e=>e.scrollIntoView({block:'start'})")
        capture('trace-'+('anchors' if label=='Røranker' else 'consoles'))
        line.locator(':scope > summary').tap()
    tap('#qCopyList')
    expect(loc('#qCopyStatus')).to_have_text('Listen er kopieret.')
    text=ui.p.evaluate('navigator.clipboard.readText()')
    assert [l for l in text.splitlines() if 'anker' in l.lower()]==['6 × Røranker']
    assert '5 × Konsol 35 cm' in text and '1 × Konsol 70 cm' in text
    assert 'Pakket' not in text and 'Mangler' not in text
    assert snapshot()['quickPacked']==STOCK
    tap('#qCloseList')
    ok(f'{width}px · 35 cm 3+2=5, 70 cm 1, mixed 1, 6 anchors and accessories, old stock unchanged')


def balance(need):
    expect(details('Røranker').locator(':scope > summary b')).to_have_text(str(need))
    expect(loc('#qSurplus,[data-mode]')).to_have_count(0)
    assert snapshot()['quickPacked']==STOCK


def edit_and_undo(original):
    tap('#openQuickSketch')
    tap('[data-side-action=edit]')
    expect(loc('#qConsole').locator('option')).to_have_count(5)
    tap('#qExtras summary')
    expect(loc('#qAnchorType')).to_have_count(0)
    expect(loc('#qAnchors')).to_have_value('2')
    loc('#qAnchors').fill('3')
    loc('#qAnchors').blur()
    tap('#qSave')
    expect(loc('#quickSketch')).to_have_count(0)
    saved()
    edited=snapshot()
    assert edited['quick']['sides'][0]['levels'][0]['anchors']==dict(A['levels'][0]['anchors'],qty=3)
    assert edited['quickPacked']==STOCK
    materials()
    balance(7)
    tap('#qCloseList')
    tap('#openQuickSketch')
    tap('#qRevert')
    expect(loc('#qRevert')).to_have_count(0)
    assert snapshot()==original
    tap('[data-side-action=delete]')
    expect(ui.p.locator('.q-side')).to_have_count(1)
    tap('#qMaterials')
    balance(1)
    tap('#qCloseList')
    tap('#openQuickSketch')
    tap('#qRestore')
    expect(ui.p.locator('.q-side')).to_have_count(2)
    assert snapshot()==original
    tap('#quickCancel')
    ok(f'{width}px · edited legacy quantity, variant retained, stock after deletion, undo both')


with sync_playwright() as pw:
    for width in (320,360):
        with TemporaryDirectory() as profile:
            for stage in ('seed','online','offline'):
                ctx=pw.chromium.launch_persistent_context(profile,executable_path=CHROMIUM,
                    args=['--no-sandbox'],has_touch=True,is_mobile=True,offline=stage=='offline',
                    service_workers='block' if stage=='seed' else 'allow',
                    viewport={'width':width,'height':840},permissions=['clipboard-write','clipboard-read'])
                ui.p=ctx.new_page()
                ui.p.bring_to_front()
                if stage=='seed' and (previous:=os.getenv('SC09_HTML')):
                    ui.p.route(url,lambda r:r.fulfill(path=previous,content_type='text/html'))
                reply=ui.p.goto(url)
                ready(ui.p)
                if stage=='seed':
                    ui.p.evaluate('args=>flowHost.saveQuick(...args)',[dict(version=2,sides=[A,B]),STOCK])
                    saved()
                    original=snapshot()
                    assert original['quickPacked']==STOCK
                else:
                    if stage=='online':
                        expect(loc('#offlineState')).to_have_text('Klar til offlinebrug',timeout=20000)
                    else:
                        assert reply.from_service_worker and not ui.p.evaluate('navigator.onLine')
                    assert snapshot()==original
                    check_counts()
                    assert snapshot()==original
                    if stage=='offline':
                        edit_and_undo(original)
                        ok(f'{width}px · offline browser restart')
                assert not ui.errors,ui.errors
                ctx.close()
