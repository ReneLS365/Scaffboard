"""One legacy side, independent copies, case-wide totals and offline restart."""
from copy import deepcopy
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import mobile as ui
from mobile import (eng, expect, layout, loc, ok, ready, saved, sync_playwright,
                    tap, url)
from runtime import CHROMIUM


def legacy_side():
    # The unnamed v1 record predates the side picker. No generated name in storage.
    bays = [dict(id=f'b{i}', length=n) for i, n in enumerate([3000,3000,3000,2000,2000])]
    frames = [dict(id=f'r{i}', start=start, hoist=i==2)
              for i, start in enumerate(['66','80','66','66','80','66'])]
    levels = []
    for i, height in enumerate([1000,3000,5000,7000,9000]):
        parts = [dict(id=f'c{i}-{j}', kind='console', catalogId='company-044', bay=b['id'])
                 for j, b in enumerate(bays)]
        parts.append(dict(id=f'd{i}', kind='brace', bay='b0'))
        parts.append(dict(id=f'l{i}', kind='ladder', bay='b3' if i==4 else 'b2'))
        level = dict(id=f'floor{i}', height=height, role='work', parts=parts)
        if i:
            level['anchors'] = dict(id=f'a{i}', qty=6, catalogId=None)
        else:
            parts.append(dict(id='door', kind='swap', bay='b3'))
        levels.append(level)
    return dict(id='original', version=1, job='facade', target=13000, door=10000,
                bays=bays, frames=frames, levels=levels)


def ids(side):
    result = [side['id']]
    for obj in side['bays'] + side['frames'] + side['levels']:
        result.append(obj['id'])
        result.extend(part['id'] for part in obj.get('parts', []))
        if 'anchors' in obj:
            result.append(obj['anchors']['id'])
    assert len(result)==len(set(result))
    return result


def snapshot():
    return eng('caseEngine.snapshot()')


def revision():
    return ui.p.evaluate("""async()=>{
      const get=req=>new Promise((yes,no)=>{
        req.onsuccess=()=>yes(req.result);req.onerror=()=>no(req.error);
      });
      const db=await get(indexedDB.open('SkitseBraet-v4:'+location.pathname));
      const draft=await get(db.transaction('meta').objectStore('meta').get('draft'));
      db.close();
      return draft.revision;
    }""")


def capture(name):
    layout()
    assert loc('#quickSketch').evaluate('d=>d.scrollWidth<=d.clientWidth')
    assert ui.p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    if shots := os.getenv('SKITSE_SHOTS'):
        ui.p.screenshot(path=str(Path(shots)/f'{name}-{width}.png'))


def menu(n):
    tap('#openQuickSketch')
    expect(ui.p.locator('.q-side')).to_have_count(n)


def action(i, name):
    ui.p.locator('.q-side').nth(i).locator(f'[data-side-action="{name}"]').tap()


def save():
    tap('#qSave')
    expect(loc('#quickSketch')).to_have_count(0)
    saved()


def totals():
    tap('#qMaterials')
    rows = loc('#qLines').evaluate("""e=>Array.from(e.children, row=>[
        row.querySelector('summary span').textContent,
        Number(row.querySelector('summary b').textContent),
        Array.from(row.querySelectorAll('.q-from'),el=>[el.dataset.id,parseInt(el.querySelector('b').textContent)])
    ])""")
    amounts = {}
    for label, qty, contributions in rows:
        assert label not in amounts and sum(n for _, n in contributions)==qty
        amounts[label] = dict(contributions)
        assert len(amounts[label])==len(contributions)
    return amounts


def exercise(original, rev, previous_counts):
    base = original['quick']
    menu(1)
    first = totals()
    assert len(first)==27
    assert {k:v[base['id']] for k,v in first.items()}==previous_counts
    tap('#qCloseList')
    menu(1)
    action(0, 'edit')
    expect(loc('#qName')).to_have_value('Side 1')
    loc('#qName').fill('Ugemt')
    tap('[data-part=brace]')
    tap('#quickCancel')
    assert snapshot()==original and revision()==rev
    ok(f'{width}px · unchanged legacy case and revision, 27 lines, cancel')

    menu(1)
    action(0, 'copy')
    expect(loc('#qName')).to_have_value('Side 1 · kopi 1')
    loc('#qName').fill('Gård')
    capture('copy')
    save()
    pair = snapshot()['quick']['sides']
    assert pair[0]==base
    copy = pair[1]
    assert copy['name']=='Gård' and set(ids(base)).isdisjoint(ids(copy))
    # Reverse only the identity mapping. Every saved selection and reference must match.
    mapping = dict(zip(ids(copy), ids(base), strict=True))
    def normalize(obj):
        if isinstance(obj, list):
            return [normalize(o) for o in obj]
        if isinstance(obj, dict):
            return {k:normalize(v) for k,v in obj.items() if k!='name'}
        return mapping.get(obj, obj)
    assert normalize(copy)==base
    menu(2)
    capture('pair')
    both = totals()
    assert both=={k:{base['id']:v['original'],copy['id']:v['original']} for k,v in first.items()}
    for key, n in [('Heldæk 3 m',52),('Heldæk 2 m',34),('Konsol 70',60)]:
        assert sum(both[key].values())==n
    line = ui.p.locator('#qLines > details', has_text='Heldæk 3 m')
    line.locator(':scope > summary').tap()
    source = line.locator('.q-from').nth(1)
    source.locator('summary').tap()
    expect(source.locator('li')).to_have_count(26)
    assert source.locator('li').evaluate_all("""(items,id)=>items.every(
        el=>JSON.parse(el.dataset.source).side===id)""", copy['id'])
    line.evaluate("el=>el.scrollIntoView()")
    capture('contributions')
    tap('#qCloseList')
    ok(f'{width}px · all IDs remapped, double hand counts including 52, 34 and 60, per-side trace')

    menu(2)
    action(1, 'edit')
    tap('#qExtras summary')
    tap('[data-col="1"][data-row="1"]')
    loc('#qAnchorType').select_option('company-075')
    save()
    changed = snapshot()
    assert changed['quick']['sides'][0]==base
    expected = deepcopy(copy)
    expected['levels'][1]['anchors']['catalogId']='company-075'
    assert changed['quick']['sides'][1]==expected
    menu(2)
    altered = totals()
    unknown = 'Røranker · variant uafklaret'
    both[unknown][copy['id']]=18
    both['Rør anker alu']={copy['id']:6}
    assert altered==both
    unresolved = ui.p.locator('#qLines > details', has_text=unknown)
    unresolved.locator(':scope > summary').tap()
    expect(unresolved).to_contain_text('1 · Side 1')
    expect(unresolved).to_contain_text('2 · Gård')
    unresolved.evaluate("el=>el.scrollIntoView({block:'center'})")
    capture('variant')
    tap('#qCloseList')
    menu(2)
    action(0,'delete')
    expect(ui.p.locator('.q-side')).to_have_count(1)
    assert snapshot()['quick']==expected
    tap('#qRestore')
    expect(ui.p.locator('.q-side')).to_have_count(2)
    assert snapshot()==changed
    # A cross-side ID collision and a reference into the other side must both fail validation.
    assert eng('''() => {
        for(const key of ['id','bay']){
            const bad=caseEngine.snapshot(), [a,b]=bad.quick.sides;
            b.levels[0].parts[0][key]=a.levels[0].parts[0][key];
            try { caseEngine.validateCase(bad); return false; } catch {}
        }
        return true;
    }''')
    ok(f'{width}px · copy-only edit, 24 + 18 unresolved and 6 aluminium, delete and restore')

    tap('#qAdd')
    for key,val in [('Length','7'), ('Height','3'), ('Floors','2')]:
        loc('#quick'+key).fill(val)
    tap('#quickForm button')
    tap('#quickChoose')
    loc('#qName').fill('Port')
    save()
    for n in range(3,10):
        menu(n)
        action(2,'copy')
        expect(loc('#qName')).to_be_visible()
        tap('#quickCancel')
    final = snapshot()
    sides = final['quick']['sides']
    assert len(sides)==10 and sides[:2]==[base,expected]
    assert all(s['target']==7000 and len(s['levels'])==2 for s in sides[2:])
    assert len({s['id'] for s in sides})==10
    menu(10)
    capture('limit')
    rev = revision()
    tap('#qAdd')
    expect(loc('#qSideError')).to_contain_text('10 sider')
    tap('#quickCancel')
    menu(10)
    action(9,'copy')
    expect(loc('#qSideError')).to_contain_text('10 sider')
    assert snapshot()==final and revision()==rev
    assert {k:v for k,v in final.items() if k!='quick'}=={k:v for k,v in original.items() if k!='quick'}
    tap('#quickCancel')
    menu(10)
    counts=totals()
    assert counts['Konsol 70']==both['Konsol 70']
    assert len(counts['Spindelfod'])==10
    ok(f'{width}px · 10 sides, add/copy rejected at limit without writes')
    return final,counts


with sync_playwright() as pw:
    for width in (320,360):
        with TemporaryDirectory() as profile:
            for stage in ('seed','edit','offline'):
                ctx=pw.chromium.launch_persistent_context(
                    profile, executable_path=CHROMIUM, args=['--no-sandbox'], offline=stage=='offline',
                    service_workers='block' if stage=='seed' else 'allow',
                    is_mobile=True,has_touch=True,viewport={'width':width,'height':850})
                ui.p=ctx.new_page()
                ui.p.bring_to_front()
                if stage=='seed' and (previous:=os.getenv('SC03_HTML')):
                    ui.p.route(url,lambda r:r.fulfill(path=previous,content_type='text/html'))
                reply=ui.p.goto(url)
                ready(ui.p)
                if stage=='seed':
                    ui.fill(name='Prøve',length=12,depth=8)
                    ui.p.evaluate('side=>flowHost.saveQuick(side)',legacy_side())
                    saved()
                    original=snapshot()
                    assert original['quick']==legacy_side()
                    tap('#openQuickSketch')
                    tap('#qMaterials')
                    previous_counts=loc('#qLines').evaluate("""e=>Object.fromEntries(
                        Array.from(e.children, row=>[row.querySelector('summary span').textContent,
                        Number(row.querySelector('summary b').textContent)]))""")
                    tap('#qCloseList')
                    rev=revision()
                elif stage=='edit':
                    expect(loc('#offlineState')).to_have_text('Klar til offlinebrug',timeout=20000)
                    assert snapshot()==original
                    ui.p.context.set_offline(True)
                    final,counts=exercise(original,rev,previous_counts)
                else:
                    assert reply.from_service_worker and not ui.p.evaluate('navigator.onLine')
                    assert snapshot()==final
                    menu(10)
                    assert totals()==counts
                    capture('offline')
                    ok(f'{width}px · full offline browser restart with 10 sides and same totals')
                assert not ui.errors,ui.errors
                ctx.close()
