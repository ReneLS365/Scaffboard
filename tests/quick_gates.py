"""One gesture history for omitted cells and explicitly selected pairs of beams."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import mobile as ui
from mobile import eng, expect, layout, loc, ok, ready, saved, sync_playwright, tap, url
from runtime import CHROMIUM

SIX = '6 m aludrager · 45 cm høj'
EIGHT = '8 m aludrager · 45 cm høj'
REMINDER = 'Skitseåbning · ingen montagegodkendelse'
DECK, RAIL, TOE = 'Heldæk 3 m', 'Udvendigt gelænder 3 m', 'Fodspark 3 m'
GATE = '[data-batch=gate]'


def capture(name):
    layout()
    for selector in ('#quickSketch', '#qGateDialog'):
        if loc(selector).count():
            assert loc(selector).evaluate('e=>e.scrollWidth<=e.clientWidth')
    assert ui.p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    if shots := os.getenv('SKITSE_SHOTS'):
        ui.p.screenshot(path=str(Path(shots)/f'gate-{name}-{width}.png'))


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


def select_middle():
    tap('#qMulti')
    cell(3)
    cell(2)


def gate_panel(bay,level=1):
    if loc('#qMulti').get_attribute('aria-pressed')=='true':
        tap('#qMulti')
    field=loc(f'.q-gate[data-col="{bay-1}"][data-row="{level-1}"]')
    field.tap(position={'x':7,'y':35})
    expect(loc('#qPanel [data-edit-gate]')).to_have_text('Redigér port')
    expect(loc('#qPanel [data-remove-gate]')).to_have_text('Fjern port')


def preview_removal(bay):
    gate_panel(bay)
    tap('#qPanel [data-remove-gate]')
    expect(loc('#qGateTitle')).to_have_text('Fjern port?')


def preview(mm, edit=False):
    if edit:
        gate_panel(2)
        tap('#qPanel [data-edit-gate]')
        expect(ui.p.locator('[data-beam][aria-pressed=true]')).to_have_count(1)
    else:
        tap(GATE)
    expect(loc('#qGateApply')).to_be_disabled()
    expect(ui.p.locator('[data-beam]')).to_have_text([SIX,EIGHT])
    if not edit:
        expect(ui.p.locator('[data-beam][aria-pressed=true]')).to_have_count(0)
        expect(loc('[data-beam]')).to_be_disabled()
        loc('#qGateHeight').select_option(index=1)
        expect(loc('#qGateApply')).to_be_disabled()
    tap(f'[data-beam="{mm}"]')
    expect(loc('#qGatePreview')).to_contain_text('2 × '+(SIX if mm==6000 else EIGHT))
    expect(loc('#qGateDialog')).to_contain_text(REMINDER)


def apply():
    tap('#qGateApply')
    expect(loc('#qGateDialog')).to_have_count(0)
    expect(loc('#qGates')).to_contain_text(REMINDER)


def materials(clipboard=False):
    tap('#openQuickSketch')
    tap('#qMaterials')
    expect(loc('#qPackTools,#qPackView,#qSurplus,[data-mode],#qDeckRest')).to_have_count(0)
    rows = loc('#qLines').evaluate("""e=>Array.from(e.children,r=>[
        r.querySelector('summary span').textContent,+r.querySelector('summary b').textContent])""")
    counts = dict(rows)
    assert len(counts)==len(rows)
    if clipboard:
        tap('#qCopyList')
        expect(loc('#qCopyStatus')).to_have_text('Listen er kopieret.')
        text = ui.p.evaluate('navigator.clipboard.readText()')
        assert REMINDER in text and 'Restliste' not in text
        for label in (SIX,EIGHT):
            if label in counts:
                assert text.count(label)==1 and f'{counts[label]} × {label}' in text
            else:
                assert label not in text
        quick = snapshot()['quick']
        sides = quick.get('sides',[quick])
        line = ui.p.locator('#qLines > details').filter(has_text=SIX)
        line.locator('summary').first.tap()
        for side in sides:
            block = line.locator(f'.q-from[data-id="{side["id"]}"]')
            expect(block).to_contain_text('2 stk.')
            if len(sides)>1:
                block.locator('summary').tap()
                sources = block.locator('li')
            else:
                sources = line.locator('li')
            expect(sources).to_have_count(1)
            assert all('Port 1 · fag 2–3' in s for s in sources.all_inner_texts())
            trace = sources.evaluate_all("els=>els.map(e=>JSON.parse(e.dataset.source))")
            assert all(s['side']==side['id'] and s['gate']==side['gates'][0]['id'] and
                       s['level']==side['levels'][0]['id'] and s['qty']==2 for s in trace)
        if len(sides)==2:
            line.evaluate("e=>e.scrollIntoView({block:'center'})")
            capture('sources')
    tap('#qCloseList')
    return counts


def create():
    tap('#openQuickSketch')
    tap('[data-job=facade]')
    for key,value in [('Length','12'),('Height','3'),('Floors','2')]:
        loc('#quick'+key).fill(value)
    tap('#quickForm button.primary')
    tap('#quickChoose')
    tap('#qLock')
    loc('#qName').fill('Nord')
    save()
    original = snapshot()
    side = original['quick']
    assert [b['length'] for b in side['bays']]==[3000]*4
    before = materials()
    assert before[DECK]==8 and before[RAIL]==16 and before[TOE]==8
    assert SIX not in before and EIGHT not in before
    edit()
    select_middle()
    preview(6000)
    for count,label in [(2,DECK),(4,RAIL),(2,TOE)]:
        expect(loc('#qGatePreview')).to_contain_text(f'{count} × {label}')
    capture('preview')
    tap('#qGateCancel')
    expect(loc('#qCount')).to_have_text('2 valgt')
    expect(loc('#qUndo')).to_be_disabled()
    expect(loc('.q-gate')).to_have_count(0)
    save()
    assert snapshot()==original and materials()==before
    edit()
    select_middle()
    preview(6000)
    apply()
    expect(loc('#qCount')).to_have_text('0 valgt')
    expect(ui.p.locator('.q-gate')).to_have_count(2)
    expect(loc('#qGates')).to_contain_text('Port 1 · fag 2–3 · 6 m')
    capture('grid')
    preview(8000,edit=True)
    expect(loc('#qGatePreview')).to_contain_text('2 × '+SIX)
    apply()
    expect(loc('#qGates')).to_contain_text('8 m')
    tap('#qUndo')
    expect(loc('#qGates')).to_contain_text('6 m')
    tap('#qUndo')
    expect(loc('.q-gate,.q-missing')).to_have_count(0)
    save()
    assert snapshot()==original and materials()==before
    edit()
    select_middle()
    preview(6000)
    apply()
    save()
    first = snapshot()
    gate, = first['quick']['gates']
    assert set(gate)=={'id','level','bays','length','removedParts'} and gate['removedParts']==[]
    assert gate['level']==side['levels'][0]['id'] and gate['length']==6000
    assert gate['bays']==[b['id'] for b in side['bays'][1:3]]
    assert first['quick']['levels'][0]=={**side['levels'][0],'omitted':gate['bays']}
    assert first['quick']['levels'][1]==side['levels'][1]
    expected = {**before,DECK:6,RAIL:12,TOE:6,SIX:2}
    assert materials(clipboard=True)==expected
    edit()
    preview(8000,edit=True)
    apply()
    save()
    assert snapshot()['quick']['gates']==[{**gate,'length':8000}]
    assert materials()=={**before,DECK:6,RAIL:12,TOE:6,EIGHT:2}
    eight=snapshot()
    edit()
    cell(2,2)
    expect(loc('#qPanel [data-edit-gate]')).to_have_count(0)
    gate_panel(3)
    tap('#qPanel [data-edit-gate]')
    expect(loc('[data-beam="8000"]')).to_have_attribute('aria-pressed','true')
    tap('[data-beam="8000"]')
    expect(loc('#qGateApply')).to_be_disabled()
    tap('#qGateCancel')
    preview_removal(3)
    expect(loc('#qGateDialog')).to_contain_text('2 × '+EIGHT)
    expect(loc('#qGateDialog')).to_contain_text('2 × '+DECK)
    capture('remove-preview')
    tap('#qGateCancel')
    expect(loc('#qUndo')).to_be_disabled()
    preview_removal(3)
    tap('#qGateRemove')
    expect(ui.p.locator('.q-gate')).to_have_count(0)
    tap('#qUndo')
    expect(ui.p.locator('.q-gate')).to_have_count(2)
    expect(loc('#qUndo')).to_be_disabled()
    capture('remove-undo')
    save()
    assert snapshot()==eight and materials()=={**before,DECK:6,RAIL:12,TOE:6,EIGHT:2}
    edit()
    preview_removal(2)
    tap('#qGateRemove')
    save()
    assert snapshot()==original and materials()==before
    ui.p.evaluate('s=>flowHost.saveQuick(s)',first['quick'])
    saved()
    assert snapshot()==first and materials()==expected
    ok(f'{width}px · 12 m, cancel, top unchanged, decks 8 → 6, 6/8 m beams 0/0 → 2/0 → 0/2 → 2/0, both undo paths')
    return first,expected


def rejects(first,expected):
    edit()
    tap('#qMulti')
    for cells,message in [([(1,1),(4,1)],'sammenhængende'), ([(1,1),(1,2)],'nederste'),
                          ([(1,1),(2,1)],'overlapper')]:
        for pos in cells:
            cell(*pos)
        tap(GATE)
        expect(loc('#qSkipped')).to_contain_text(message)
        expect(loc('#qGateDialog')).to_have_count(0)
        expect(loc('#qCount')).to_have_text('2 valgt')
        tap('#qClear')
    cell(3)
    tap('[data-batch=restore]')
    expect(loc('#qSkipped')).to_contain_text('kan ikke genskabes separat')
    tap('#qClear')
    cell(2,2)
    tap('[data-batch=remove]')
    expect(loc('#qSkipped')).to_contain_text('ligger over en port')
    tap('#qMulti')
    cell(2)
    expect(loc('#qReinstate')).to_have_count(0)
    expect(loc('#qPanel [data-remove-gate]')).to_be_visible()
    tap('#qMove')
    loc('#qDest').select_option('0')
    expect(loc('#qAccept')).to_be_disabled()
    expect(loc('#qPanel')).to_contain_text('splitte Port 1')
    tap('#qBack')
    expect(loc('#qUndo')).to_be_disabled()
    save()
    assert snapshot()==first and materials()==expected
    edit()
    cell(1)
    tap('#qMove')
    loc('#qDest').select_option('3')
    tap('#qAccept')
    expect(loc('#qGates')).to_contain_text('fag 1–2')
    save()
    assert snapshot()['quick']['gates']==first['quick']['gates']
    tap('#openQuickSketch')
    tap('#qRevert')
    expect(loc('#qRevert')).to_have_count(0)
    tap('#quickCancel')
    assert snapshot()==first and materials()==expected
    ok(f'{width}px · spread, mixed levels, overlap, restore, split rejected unchanged, legal reorder follows IDs')


def copy_side(first,expected):
    tap('#openQuickSketch')
    tap('[data-side-action=copy]')
    save()
    a,b = snapshot()['quick']['sides']
    assert a==first['quick']
    ga,gb = a['gates'][0],b['gates'][0]
    assert ga['id']!=gb['id'] and ga['level']!=gb['level']==b['levels'][0]['id']
    assert set(ga['bays']).isdisjoint(gb['bays'])
    assert gb['bays']==b['levels'][0]['omitted']==[x['id'] for x in b['bays'][1:3]]
    double = {k:v*2 for k,v in expected.items()}
    assert materials(clipboard=True)==double
    edit(1)
    preview(8000,edit=True)
    apply()
    save()
    assert snapshot()['quick']['sides']==[a,{**b,'gates':[{**gb,'length':8000}]}]
    totals = {**double,SIX:2,EIGHT:2}
    assert materials()==totals
    ok(f'{width}px · copy 4 × 6 m, 2 per side, distinct IDs, edit copy only 2 × 6 m + 2 × 8 m, traced and copied')
    return snapshot(),totals

def invalid_records():
    # Exercise the app's shared save and import validators, never writing a bad record.
    assert eng("""() => {
        const original=caseEngine.snapshot();
        for(const modify of [
          (s,g)=>g.id=s.id,
          (s,g)=>g.level=s.levels[1].id,
          (s,g)=>g.length=7000,
          (s,g)=>g.bays=[],
          (s,g)=>g.above=s.levels[0].id,
          (s,g)=>g.above='unknown-level',
          (s,g)=>g.removedParts=[{id:'p',bay:g.bays[0],level:s.levels[1].id,kind:'brace'}],
          (s,g)=>g.removedParts=[{id:'p',bay:'absent',kind:'brace'}],
          (s,g)=>g.removedParts=[{id:g.id,bay:g.bays[0],kind:'brace'}],
          (s,g)=>g.bays[0]='absent',
          (s,g)=>g.bays[0]=g.bays[1],
          (s,g)=>s.levels[0].omitted.pop(),
          (s,g)=>s.levels[1].omitted=[g.bays[0]],
          (s,g)=>s.levels.pop(),
          (s,g)=>s.gates.push({...g,id:'overlap'}),
          (s,g)=>s.bays.splice(2,0,s.bays.pop())
        ]){
          const bad=structuredClone(original);
          modify(bad.quick,bad.quick.gates[0]);
          try{caseEngine.validateCase(bad);return false;}catch{}
          try{caseEngine.quickWrite(bad.quick);return false;}catch{}
        }
        return JSON.stringify(caseEngine.snapshot())===JSON.stringify(original);
    }""")


def old_side():
    # PR #26 shape, including a previous omission and two independent hoists.
    parts = [dict(id=f'c{i}', kind='console', catalogId='company-044', bay=f'b{i}') for i in (2,3)]
    parts.append(dict(id='ladder',kind='ladder',bay='b4'))
    return dict(id='old',version=1,job='facade',target=24000,door=None,
                bays=[dict(id=f'b{i}',length=3000) for i in range(8)],
                frames=[dict(id=f'r{i}',start='66',hoist=i in (1,3)) for i in range(9)],
                levels=[dict(id='low',height=1000,role='work',parts=parts,omitted=['b0']),
                        dict(id='high',height=3000,role='work',parts=[])])


def door():
    edit()
    cell(5)
    expect(loc('#qDoorStart')).to_have_count(0)
    expect(loc('#qPanel')).to_contain_text('Konflikt med stigeopgang')
    cell(4)
    tap('#qDoorStart')
    tap('#qSwap')
    tap('#qKeep')
    tap('#qDoorApply')
    save()


def interaction():
    stock = [dict(key='deck:3000',qty=7,label='Heldæk 3 m')]
    side = old_side()
    ui.p.evaluate('args=>flowHost.saveQuick(...args)',[side,stock])
    saved()
    original = snapshot()
    initial = materials()
    assert initial[DECK]==16 and initial['Konsol 70 cm']==3
    assert initial['Hejseramme-top 2 m']==2 and initial['Lemdæk 3 m']==1
    edit()
    tap('#qMulti')
    cell(1)
    cell(2)
    tap(GATE)
    expect(loc('#qSkipped')).to_contain_text('allerede fjernet')
    expect(loc('#qUndo')).to_be_disabled()
    tap('#qClear')
    cell(2)
    cell(3)
    preview(6000)
    expect(loc('#qGatePreview')).to_contain_text('1 × Konsol 70 cm')
    apply()
    tap('#qUndo')
    expect(ui.p.locator('.q-missing')).to_have_count(1)
    save()
    assert snapshot()==original and materials()==initial
    door()
    assert materials()=={**initial,DECK:15,RAIL:29,TOE:14,'Klo-dæk 3 m':1}
    tap('#openQuickSketch')
    tap('#qRevert')
    expect(loc('#qRevert')).to_have_count(0)
    tap('#quickCancel')
    assert snapshot()==original
    edit()
    select_middle()
    preview(6000)
    apply()
    save()
    with_gate = {**initial,DECK:13,RAIL:26,TOE:13,'Konsol 70 cm':2,SIX:2}
    assert materials()==with_gate
    door()
    with_door = {**with_gate,DECK:12,RAIL:25,TOE:12,'Klo-dæk 3 m':1}
    assert materials()==with_door
    edit()
    tap('#qMulti')
    for bay,reason in [(4,'Dørudskiftning'),(5,'Stigeopgang')]:
        cell(bay)
        tap(GATE)
        expect(loc('#qSkipped')).to_contain_text(reason)
        tap('#qClear')
    cell(6)
    cell(7)
    preview(6000)
    apply()
    save()
    assert materials()=={**with_door,DECK:10,RAIL:21,TOE:10,SIX:4}
    current = snapshot()
    assert current['quickPacked']==stock
    assert len({g['id'] for g in current['quick']['gates']})==2
    assert current['quick']['levels'][0]['omitted']==['b0','b1','b2','b5','b6']
    assert current['quick']['levels'][1]==side['levels'][1]
    ok(f'{width}px · PR #26 omission preserved, shared support 3 → 2, same door delta, ladder protected, two gates = four beams')
    edit()
    gate_panel(3)
    assert loc('#qPanel [data-edit-gate]').get_attribute('data-edit-gate')==current['quick']['gates'][0]['id']
    preview_removal(3)
    tap('#qGateRemove')
    save()
    only_second=snapshot()
    remaining=only_second['quick']
    assert remaining['gates']==current['quick']['gates'][1:]
    assert remaining['levels'][0]['omitted']==['b0','b5','b6']
    assert remaining['levels'][1]==side['levels'][1]
    assert set(p['id'] for p in remaining['levels'][0]['parts'])>=set(['c2','c3','ladder'])
    restored_counts={**with_door,DECK:13,RAIL:25,TOE:12,'Konsol 70 cm':3}
    assert materials()==restored_counts
    ui.p.evaluate('s=>flowHost.saveQuick(s)',current['quick'])
    saved()
    tap('#openQuickSketch')
    tap('[data-side-action=copy]')
    save()
    a,b=snapshot()['quick']['sides']
    ag,bg=a['gates'][0],b['gates'][0]
    assert len(ag['removedParts'])==len(bg['removedParts'])==1
    assert ag['removedParts'][0]['id']!=bg['removedParts'][0]['id']
    assert bg['removedParts'][0]['bay'] in bg['bays']
    edit(1)
    preview_removal(2)
    tap('#qGateRemove')
    save()
    assert snapshot()['quick']['sides'][0]==a
    old=current['quick']
    del old['gates'][0]['removedParts']
    ui.p.evaluate('s=>flowHost.saveQuick(s)',old)
    saved()
    edit()
    gate_panel(2)
    tap('#qPanel [data-edit-gate]')
    expect(loc('#qGateHeight')).to_be_disabled()
    tap('#qGateCancel')
    tap('#qPanel [data-remove-gate]')
    expect(loc('#qSkipped')).to_contain_text('ingen oversigt over fjernede delvalg')
    expect(loc('#qUndo')).to_be_disabled()
    save()
    assert snapshot()['quick']==old
    ok(f'{width}px · removed only chosen port, restored its console, copy isolated, prior omission retained, old unknown removal blocked')
    single = old_side()
    single['levels'].pop()
    ui.p.evaluate('s=>flowHost.saveQuick(s)',single)
    saved()
    edit()
    select_middle()
    tap(GATE)
    expect(loc('#qSkipped')).to_contain_text('kræver en etage over')
    expect(loc('#qUndo')).to_be_disabled()
    tap('#quickCancel')
    assert snapshot()['quick']==single


def three_levels(with_parts=False):
    if with_parts:
        side=old_side()
        low,mid=side['levels']
        mid['omitted']=['b0']
        mid['parts']=[dict(id='saved-console',kind='console',catalogId='company-044',bay='b2'),
                      dict(id='neighbour-console',kind='console',catalogId='company-044',bay='b3'),
                      dict(id='conflicting-ladder',kind='ladder',bay='b5')]
    else:
        side=dict(id='tall',name='Høj port',version=1,job='facade',target=12000,door=None,
                  bays=[dict(id=f'b{i}',length=3000) for i in range(4)],
                  levels=[dict(id='low',height=1000,role='work',parts=[]),
                          dict(id='mid',height=3000,role='work',parts=[])])
    side['levels'].append(dict(id='top',height=5000,role='work',parts=[]))
    return side


def counts_are(decks,six):
    counts=materials()
    assert [counts.get(key,0) for key in (DECK,SIX,EIGHT)]==[decks,six,0],counts


def change_height(label,bay=2,level=1):
    gate_panel(bay,level)
    tap('#qPanel [data-edit-gate]')
    expect(loc('[data-beam="6000"]')).to_have_attribute('aria-pressed','true')
    loc('#qGateHeight').select_option(label=label)


def outline(svg,level):
    expect(svg.locator('[data-opening]')).to_have_count(1)
    assert svg.evaluate("""(svg,id)=>{
        const gate=svg.querySelector('[data-opening] rect').getBoundingClientRect();
        const edge=svg.querySelector('[data-level="'+id+'"] .q-decks').getBoundingClientRect();
        return Math.abs(gate.top-edge.top)<.1;
    }""",level)


def tall_gate():
    side=three_levels()
    ui.p.evaluate('s=>flowHost.saveQuick(s,[])',side)
    saved()
    before=snapshot()
    counts_are(12,0)
    edit()
    select_middle()
    tap(GATE)
    expect(loc('#qGateHeight')).to_have_value('')
    expect(ui.p.locator('#qGateHeight option')).to_have_text([
        'Vælg højde','3,00 m · etage 2 bevares','5,00 m · etage 3 bevares'])
    loc('#qGateHeight').select_option('top')
    expect(loc('#qGateArea')).to_contain_text('Etage 3 · 5,00 m bliver liggende over porten')
    outline(loc('#qGateArea svg'),'mid')
    expect(loc('#qGateApply')).to_be_disabled()
    tap('[data-beam="6000"]')
    expect(loc('#qGatePreview')).to_contain_text('4 × '+DECK)
    expect(loc('#qGatePreview')).to_contain_text('2 × '+SIX)
    capture('two-level-preview')
    tap('#qGateCancel')
    expect(loc('#qUndo')).to_be_disabled()
    expect(ui.p.locator('.q-gate')).to_have_count(0)
    tap(GATE)
    loc('#qGateHeight').select_option('top')
    tap('[data-beam="6000"]')
    apply()
    expect(ui.p.locator('.q-gate')).to_have_count(4)
    gate_panel(2,2)
    expect(ui.p.locator('.q-gate[aria-pressed=true]')).to_have_count(4)
    capture('two-level-grid')
    tap('#qFull')
    outline(loc('#qOverview svg'),'mid')
    capture('two-level-full')
    tap('#qReturn')
    save()
    tall=snapshot()
    gate,=tall['quick']['gates']
    assert gate['level']=='low' and gate['above']=='top' and gate['bays']==['b1','b2']
    assert [l['omitted'] for l in tall['quick']['levels'][:2]]==[gate['bays']]*2
    assert tall['quick']['levels'][2]==side['levels'][2]
    assert eng("""()=>{
      const saved=caseEngine.snapshot();
      for(const mutate of [
        s=>delete s.gates[0].removedParts,
        s=>s.levels[1].omitted.pop(),
        s=>s.gates[0].removedParts=[{id:'p',bay:'b1',level:'top',kind:'brace'}]
      ]){
        const bad=structuredClone(saved);
        mutate(bad.quick);
        try{caseEngine.validateCase(bad);return false;}catch{}
      }
      return true;
    }""")
    counts_are(8,2)
    edit()
    tap('#qMulti')
    cell(2,3)
    tap('[data-batch=remove]')
    expect(loc('#qSkipped')).to_contain_text('ligger over en port')
    tap('#qClear')
    cell(2,2)
    tap('[data-batch=restore]')
    expect(loc('#qSkipped')).to_contain_text('kan ikke genskabes separat')
    expect(loc('#qUndo')).to_be_disabled()
    tap('#qMulti')
    change_height('3,00 m · etage 2 bevares',2,2)
    expect(loc('#qGatePreview')).to_contain_text('2 × '+DECK)
    expect(loc('#qGatePreview')).not_to_contain_text(SIX)
    capture('lower-preview')
    apply()
    expect(ui.p.locator('.q-gate')).to_have_count(2)
    tap('#qUndo')
    expect(ui.p.locator('.q-gate')).to_have_count(4)
    expect(loc('#qUndo')).to_be_disabled()
    save()
    assert snapshot()==tall
    counts_are(8,2)
    edit()
    change_height('3,00 m · etage 2 bevares')
    apply()
    save()
    short=snapshot()['quick']
    assert short['gates']==[{k:v for k,v in gate.items() if k!='above'}]
    assert short['levels'][1:]==side['levels'][1:]
    counts_are(10,2)
    edit()
    change_height('5,00 m · etage 3 bevares')
    apply()
    save()
    assert snapshot()==tall
    edit()
    preview_removal(2)
    expect(loc('#qGateDialog')).to_contain_text('4 × '+DECK)
    expect(loc('#qGateDialog')).to_contain_text('2 × '+SIX)
    capture('two-level-remove')
    tap('#qGateRemove')
    expect(ui.p.locator('.q-gate')).to_have_count(0)
    tap('#qUndo')
    expect(ui.p.locator('.q-gate')).to_have_count(4)
    capture('two-level-undo')
    save()
    assert snapshot()==tall
    counts_are(8,2)
    edit()
    preview_removal(2)
    tap('#qGateRemove')
    save()
    assert snapshot()==before
    counts_are(12,0)
    ui.p.evaluate('s=>flowHost.saveQuick(s)',tall['quick'])
    saved()
    tap('#openQuickSketch')
    tap('[data-side-action=copy]')
    save()
    a,b=snapshot()['quick']['sides']
    assert a==tall['quick'] and b['gates'][0]['id']!=gate['id']
    assert b['gates'][0]['level']==b['levels'][0]['id'] and b['gates'][0]['above']==b['levels'][2]['id']
    counts_are(16,4)
    tap('#openQuickSketch')
    tap('#qAllSides')
    expect(ui.p.locator('#qGallery svg')).to_have_count(2)
    for s,svg in zip((a,b),ui.p.locator('#qGallery svg').all()):
        outline(svg,s['levels'][1]['id'])
    capture('two-level-gallery')
    tap('#qReturn')
    tap('#quickCancel')
    ok(f'{width}px · 12→8→10→8→12→8 heldæk, 2 beams, fixed top, saved height edit, grid/full/gallery and copy')
    return snapshot(),materials()


def tall_neighbours():
    side=three_levels(with_parts=True)
    ui.p.evaluate('s=>flowHost.saveQuick(s,[])',side)
    saved()
    edit()
    tap('#qMulti')
    cell(6)
    cell(7)
    tap(GATE)
    loc('#qGateHeight').select_option('top')
    expect(loc('#qGatePreview')).to_contain_text('Fag 6 · Etage 2 · Stigeopgang')
    expect(loc('#qGateApply')).to_be_disabled()
    expect(ui.p.locator('.q-gate')).to_have_count(0)
    tap('#qGateCancel')
    expect(loc('#qUndo')).to_be_disabled()
    preview(6000)
    apply()
    cell(2)
    cell(3)
    tap(GATE)
    loc('#qGateHeight').select_option('top')
    tap('[data-beam="6000"]')
    apply()
    save()
    tall=snapshot()['quick']
    assert len(tall['gates'])==2 and tall['gates'][0]['bays']==['b5','b6']
    assert tall['levels'][0]['omitted']==['b0','b5','b6','b1','b2']
    assert tall['levels'][1]['omitted']==['b0','b1','b2']
    assert tall['levels'][2]==side['levels'][2]
    assert tall['gates'][1]['removedParts']==[side['levels'][0]['parts'][0],
                                            dict(side['levels'][1]['parts'][0],level=side['levels'][1]['id'])]
    before=materials()
    assert before[SIX]==4 and before['Konsol 70 cm']==4
    tap('#openQuickSketch')
    tap('[data-side-action=copy]')
    save()
    a,b=snapshot()['quick']['sides']
    copied=b['gates'][1]['removedParts'][1]
    assert copied['level']==b['levels'][1]['id'] and copied['id']!='saved-console'
    assert copied['bay']==b['bays'][2]['id']
    edit(1)
    change_height('3,00 m · etage 2 bevares',2,2)
    apply()
    save()
    a2,b2=snapshot()['quick']['sides']
    assert a2==a and b2['gates'][0]==b['gates'][0]
    assert b2['levels'][0]==b['levels'][0] and b2['levels'][2]==b['levels'][2]
    assert {k:v for k,v in copied.items() if k!='level'} in b2['levels'][1]['parts']
    assert b2['levels'][1]['parts'][:-1]==b['levels'][1]['parts']
    assert b2['levels'][1]['omitted']==[b2['bays'][0]['id']]
    counts=materials()
    assert counts[SIX]==8 and counts['Konsol 70 cm']==9
    ok(f'{width}px · conflict on upper level rejected, second port and prior omission kept, copy remaps and restores upper console and shared support')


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
            first,expected = create()
            invalid_records()
            rejects(first,expected)
            copy_side(first,expected)
            final,totals = tall_gate()
            assert not ui.errors,ui.errors
            ctx.close()
            ctx = launch(pw,profile,True)
            assert snapshot()==final and materials()==totals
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
            assert snapshot()['quick']==final['quick'] and materials()==totals
            edit(1)
            preview_removal(2)
            tap('#qGateRemove')
            tap('#qUndo')
            expect(loc('#qUndo')).to_be_disabled()
            save()
            assert snapshot()['quick']==final['quick']
            ok(f'{width}px · offline restart and editable HTML imported offline in fresh profile, 2 sides, 2 gates')
            interaction()
            tall_neighbours()
            assert not ui.errors,ui.errors
            ctx.close()
