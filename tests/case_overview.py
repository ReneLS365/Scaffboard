"""Touch journeys with persisted per-case packing and stale IndexedDB connections."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlparse
from uuid import UUID

import mobile as ui
from mobile import expect, layout, loc, ok, saved, sync_playwright, tap, url
from runtime import CHROMIUM, HISTORY


def capture(name):
    layout()
    assert ui.p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    if loc('#quickSketch').count():
        assert loc('#quickSketch').evaluate('e=>e.scrollWidth<=e.clientWidth')
    if shots := os.getenv('SKITSE_SHOTS'):
        ui.p.screenshot(path=str(Path(shots)/f'{name}-{width}.png'))


def page(ctx, address):
    p = ctx.new_page()
    p.on('pageerror',lambda e: ui.errors.append(str(e)))
    reply = p.goto(address)
    if offline:
        assert reply.from_service_worker and not p.evaluate('navigator.onLine')
    return p


def key():
    return str(UUID(parse_qs(urlparse(ui.p.url).query)['skitse'][0]))


def stored(id):
    return ui.p.evaluate("""async id=>{
        const get=r=>new Promise((resolve,reject)=>{
            r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error);
        });
        const db=await get(indexedDB.open('SkitseBraet-v4:seed:'+id));
        try{
            const tx=db.transaction(['meta','steps']);
            const m=tx.objectStore('meta');
            return await Promise.all([get(m.get('draft')),get(m.get('scaffold')),
                get(m.getAllKeys()),get(tx.objectStore('steps').getAll())]);
        }finally{db.close();}
    }""", id)


def home(n):
    expect(loc('#planBuilding strong')).to_have_text('Planlæg ud fra bygningen')
    expect(loc('#quickCases strong')).to_have_text('Hurtig skitse')
    expect(loc('[data-field]')).to_have_count(0)
    expect(loc('#quickSketch')).to_have_count(0)
    capture('home')
    tap('#quickCases')
    overview(n)


def overview(n):
    expect(loc('#flowRoot h1')).to_have_text('Dine sager')
    expect(loc('#caseRows')).not_to_contain_text('Henter sager')
    expect(ui.p.locator('.case-row')).to_have_count(n)


def back(n):
    tap('#quickCancel')
    overview(n)


def create(title):
    tap('#createCase')
    expect(loc('#quickLength')).to_be_visible()
    id = key()
    assert stored(id)[1] is None
    assert ui.eng('caseEngine.quickPackedRead()')==[]
    loc('#quickCaseName').fill(title)
    loc('#quickLength').tap()
    saved()
    return id, ui.p.url


def side(size):
    for k,v in [('Length','21'),('Height','9'),('Floors','5')]:
        loc('#quick'+k).fill(v)
    tap('#quickForm button')
    tap('#quickChoose')
    loc('#qJob').select_option('facade')
    loc('#qScope').select_option('side')
    loc('#qConsole').select_option(label=f'Konsol {size} cm')
    tap('#qApply')
    tap('#qSave')
    expect(loc('#qMaterials')).to_be_visible()
    saved()


def materials():
    tap('#qMaterials')
    return loc('#qLines').evaluate("""e=>Object.fromEntries(Array.from(e.children,r=>
        [r.querySelector('summary span').textContent,+r.querySelector('summary b').textContent]))""")


def pack(size,qty,need):
    lines=materials()
    assert lines[f'Konsol {size} cm']==need
    expect(loc('#qSurplus')).to_be_empty()
    expect(loc('[data-mode=pack]')).to_have_text('Start pakning')
    assert not stored(key())[1].get('quickPacked')
    tap('[data-mode=pack]')
    row=ui.p.locator('#qPackView article').filter(has_text=f'Konsol {size} cm')
    expect(row.locator('dd')).to_have_text([str(need),'0',str(need)])
    row.locator('input').fill(str(qty))
    row.locator('[type=submit]').tap()
    expect(row.locator('[role=status]')).to_have_text('Gemt på enheden')
    expect(row.locator('dd')).to_have_text([str(need),str(qty),str(need-qty)])
    tap('#qCloseList')
    expect(loc('#qMaterials')).to_be_visible()
    return lines


def row(title):
    return ui.p.locator('.case-row').filter(has_text=title)


def confirm(title):
    row(title).locator('button').tap()
    dialog=loc('.delete-case')
    expect(dialog).to_contain_text(title)
    expect(dialog).to_contain_text('Hele sagen med alle sider')
    expect(dialog).to_contain_text('pakkestatus fjernes fra enheden')


def online(ctx):
    ui.p=page(ctx,url)
    expect(loc('#offlineState')).to_have_text('Klar til offlinebrug',timeout=20000)
    home(0)
    assert ui.p.evaluate("async()=>!(await indexedDB.databases()).some(x=>x.name.startsWith('SkitseBraet-v4:'))")
    a,old=create('Lager A')
    side(70)
    tap('#qAdd')
    side(70)
    capture('sides')
    pack(70,40,80)
    original=stored(a)
    assert len(original[1]['quick']['sides'])==2 and original[1]['quickPacked'][0]['qty']==40
    back(1)
    b,_=create('Lager B')
    assert a!=b
    side(100)
    lines=pack(100,9,40)
    kept=stored(b)
    tap('[data-side-action=delete]')
    expect(loc('#qRestore')).to_be_visible()
    materials()
    expect(loc('#qSurplus')).to_contain_text('9 × Konsol 100 cm · behov 0')
    tap('#qCloseList')
    tap('#qRestore')
    expect(loc('.q-side')).to_be_visible()
    assert stored(b)[1]==kept[1]
    tap('#qAdd')
    side(100)
    assert materials()['Konsol 100 cm']==80
    expect(loc('#qSurplus')).to_be_empty()
    tap('#qCloseList')
    ui.p.locator('[data-side-action=delete]').last.tap()
    expect(ui.p.locator('.q-side')).to_have_count(1)
    kept=stored(b)
    assert kept[1]['quickPacked'][0]['qty']==9
    back(2)
    capture('cases')
    confirm('Lager A')
    capture('confirm')
    ui.p.get_by_role('button',name='Annullér',exact=True).tap()
    expect(loc('.delete-case')).to_have_count(0)
    assert stored(a)==original and stored(b)==kept
    ok(f'{width}px · two IDs, A 40/80, B 0 then 9/40, add, last side, undo and cancellation')

    # A legacy direct link opens the original plan. Keep a second tab without
    # notifications so a real stale writer must pass the storage revision check.
    direct=url+'?skitse='+a
    stale=ctx.new_page()
    stale.add_init_script('window.BroadcastChannel=undefined')
    stale.goto(direct)
    expect(stale.locator('[data-field=name]')).to_have_value('Lager A')
    with stale.expect_download() as downloaded:
        stale.locator('[data-action=export]').tap()
    backup=downloaded.value.path()
    content=backup.read_bytes()
    assert b'"quickPacked":[' in content
    watched=page(ctx,old)
    expect(watched.locator('.q-side')).to_have_count(2)
    ui.p.bring_to_front()
    confirm('Lager A')
    stale.locator('[data-field=name]').fill('Ændret A')
    expect(stale.locator('#draftMessage')).to_have_text('Gemt på enheden')
    ui.p.wait_for_function("""async id=>{
        const db=await new Promise(r=>{const q=indexedDB.open('SkitseBraet-v4:seed:'+id);q.onsuccess=()=>r(q.result)});
        const read=db.transaction('meta').objectStore('meta').get('scaffold');db.close();
        return new Promise(r=>read.onsuccess=()=>r(read.result.workflow.input.name==='Ændret A'));
    }""",arg=a)
    tap('#confirmDelete')
    expect(loc('#caseListError')).to_contain_text('ændret')
    assert stored(a)[1]['quick']==original[1]['quick']
    tap('#reloadCases')
    confirm('Ændret A')
    tap('#confirmDelete')
    overview(1)
    expect(watched.locator('#caseRows')).to_contain_text('Lager B')
    stale.locator('[data-field=name]').fill('Gammel fane')
    expect(stale.locator('#draftMessage')).to_contain_text('anden fane')
    stale.locator('.back-home').tap()
    expect(stale.locator('#flowError')).to_contain_text('Gem HTML-kopi')
    expect(stale.locator('[data-field=name]')).to_have_value('Gammel fane')
    with stale.expect_download() as recovery:
        stale.locator('[data-action=export]').tap()
    assert b'Gammel fane' in recovery.value.path().read_bytes()
    stale.locator('.back-home').tap()
    expect(stale.locator('#planBuilding')).to_be_visible()
    ok(f'{width}px · unsaved edit retained until recovery copy, then home')
    removed=stored(a)
    assert removed[0]['deleted'] and removed[1:]==[None,['draft'],[]]
    assert stored(b)==kept and backup.read_bytes()==content
    ok(f'{width}px · stale confirmation rejected, old writer blocked, open tab notified, backup unchanged')
    return a,old,direct,b,kept,lines,removed


def reopened(ctx,a,old,direct,b,kept,lines,removed):
    ui.p=page(ctx,url)
    home(1)
    row('Lager B').locator('a').tap()
    expect(loc('.q-side')).to_be_visible()
    assert key()==b and stored(b)==kept and materials()==lines
    tap('[data-mode=pack]')
    expect(ui.p.locator('#qPackView article').filter(has_text='Konsol 100 cm').locator('dd')).to_have_text(['40','9','31'])
    for link in (direct,old):
        ui.p=page(ctx,link)
        overview(1)
        expect(loc('#caseListError')).to_contain_text('slettet')
        expect(loc('#quickSketch')).to_have_count(0)
        assert stored(a)==removed and stored(b)==kept
    ok(f'{width}px · offline restart, both deleted links blocked, B unchanged with all lines and 9/40')


def legacy(ctx,previous):
    # The former home address used a path-based case. Named cases used ?skitse=.
    ui.p=ctx.new_page()
    ui.p.route(url+'**',lambda route:route.fulfill(path=previous,content_type='text/html')
               if route.request.is_navigation_request() else route.continue_())
    ui.p.goto(url)
    ui.ready(ui.p)
    ui.fill(name='Tidligere lokal sag',length=13,depth=8)
    saved()
    local=ui.eng('caseEngine.snapshot()')
    tap('[data-action=new]')
    ui.p.wait_for_url('**/?skitse=*')
    ui.fill(name='Tidligere sag',length=21,depth=7)
    saved()
    id,link=key(),ui.p.url
    before=stored(id)
    ui.p.close()
    ui.p=page(ctx,url)
    home(2)
    row('Tidligere lokal sag').locator('a').tap()
    expect(loc('#quickLength')).to_be_visible()
    assert ui.eng('caseEngine.snapshot()')==local
    back(2)
    ui.p.goto(link)
    expect(loc('[data-field=name]')).to_have_value('Tidligere sag')
    assert stored(id)==before
    tap('.back-home')
    home(2)
    confirm('Tidligere lokal sag')
    tap('#confirmDelete')
    overview(1)
    ui.p.goto(url+'?vis=skitse')
    expect(loc('#caseListError')).to_contain_text('slettet')
    overview(1)
    assert stored(id)==before
    ok('Legacy path and direct link preserved, deleted local case cannot reopen')


with sync_playwright() as pw:
    for width in (320,360):
        with TemporaryDirectory() as profile:
            for offline in (False,True):
                ctx=pw.chromium.launch_persistent_context(profile,executable_path=CHROMIUM,
                    args=['--no-sandbox'],has_touch=True,is_mobile=True,offline=offline,
                    viewport={'width':width,'height':840})
                if not offline:
                    result=online(ctx)
                else:
                    reopened(ctx,*result)
                assert not ui.errors,ui.errors
                ctx.close()
    if HISTORY or os.getenv('PREVIOUS_APP_HTML'):
        offline=False
        previous=Path(os.environ['PREVIOUS_APP_HTML']) if os.getenv('PREVIOUS_APP_HTML') else HISTORY/'15'/'index.html'
        browser=pw.chromium.launch(executable_path=CHROMIUM,args=['--no-sandbox'])
        legacy(browser.new_context(has_touch=True,is_mobile=True,service_workers='block',
                                   viewport={'width':360,'height':840}),previous)
        browser.close()
