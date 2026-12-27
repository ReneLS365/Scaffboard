"""Read-only front projections, stable navigation and aborted touches in the real app."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import mobile as ui
from quick_access_controls import add_ladder
from mobile import eng, expect, layout, loc, ok, ready, saved, sync_playwright, tap, url
from quick_fixture import legacy_side
from runtime import CHROMIUM


def side(key,name,lengths,floors):
    return dict(id=key,version=1,name=name,job='facade',target=sum(lengths),door=None,
                bays=[dict(id=f'{key}-b{i}',length=n) for i,n in enumerate(lengths)],
                levels=[dict(id=f'{key}-l{i}',height=1000+2000*i,role='work',parts=[])
                        for i in range(floors)])


def fixture():
    long = side('east','Langside',[3000]*6+[2500,1500,1250],5)
    long.update(target=23300,margin=dict(mm=150,direction='shorter'))
    high = side('high','Tårn',[3000,1500],15)
    gate = side('yard','Gårdport',[3000]*4,2)
    gate['gates'] = [dict(id='gate',level='yard-l0',bays=['yard-b1','yard-b2'],length=6000)]
    gate['levels'][0]['omitted'] = ['yard-b1','yard-b2']
    gate['frames'] = [dict(id=f'yard-r{i}',hoist=i in (1,3),start='') for i in range(5)]
    old = legacy_side()
    old['name'] = 'Syd'
    more = [side(f'extra{i}',f'Gavl {i}',[2000]*i+[1500],i-3) for i in range(5,11)]
    return [long,high,gate,old,*more]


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


def store(sides):
    ui.p.evaluate('s=>flowHost.saveQuick({version:2,sides:s},[{key:"deck:3000",qty:7,label:"Heldæk 3 m"}])',sides)
    saved()


def materials():
    tap('#openQuickSketch')
    tap('#qMaterials')
    result = loc('#qLines').inner_text()
    assert '6 m aludrager' in result and 'Hejseramme-top' in result
    tap('#qCloseList')
    return result


def capture(name):
    layout()
    for selector in ('#quickSketch','#qOverview','#qGallery'):
        if loc(selector).count():
            assert loc(selector).evaluate('e=>e.scrollWidth<=e.clientWidth'),selector
    assert ui.p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    if shots := os.getenv('SKITSE_SHOTS'):
        ui.p.screenshot(path=str(Path(shots)/f'front-{name}-{width}.png'))


def back():
    tap('#qReturn')
    expect(loc('#qOverview')).to_have_count(0)


def menu_edit(index):
    tap('#openQuickSketch')
    ui.p.locator('.q-side [data-side-action=edit]').nth(index).tap()


def fit(s):
    expect(ui.p.locator('#qOverview [data-level]')).to_have_count(len(s['levels']))
    ui.p.wait_for_function("""()=>{
      const svg=document.querySelector('#qOverview svg');
      return Math.abs(svg.viewBox.baseVal.width-svg.clientWidth)<1 &&
             Math.abs(svg.viewBox.baseVal.height-svg.clientHeight)<1;
    }""")
    # Check rendered geometry including the first deck's different height.
    result = loc('#qOverview .q-front svg').evaluate("""svg=>{
      const view=svg.getBoundingClientRect(),ink=svg.getBBox();
      const bounds=svg.viewBox.baseVal;
      const decks=[...svg.querySelectorAll('.q-decks')].map(e=>e.getBoundingClientRect());
      const base=svg.querySelector('.q-posts').getBoundingClientRect().bottom;
      return {
        inside:view.x>=0&&view.y>=0&&view.right<=innerWidth+.1&&view.bottom<=innerHeight+.1&&
          ink.x>=0&&ink.y>=0&&ink.x+ink.width<=bounds.width&&ink.y+ink.height<=bounds.height,
        levels:decks.map(d=>base-d.top),width:decks.at(-1).width,
        posts:svg.querySelectorAll('.q-posts')[decks.length-1].getAttribute('d')
          .split('M').slice(1).map(x=>parseFloat(x))
      };
    }""")
    assert result['inside'],result
    scale = result['width']/sum(b['length'] for b in s['bays'])
    assert scale>0 and len(result['posts'])==len(s['bays'])+1
    for i,b in enumerate(s['bays']):
        assert abs(result['posts'][i+1]-result['posts'][i]-b['length']*scale)<.1
    for i,l in enumerate(s['levels']):
        assert abs(result['levels'][i]-l['height']*scale)<.1
    return scale


def views(sides):
    for i in (0,1,2,3):
        menu_edit(i)
        tap('#qFull')
        scale = fit(sides[i])
        if i==0:
            capture('long')
            ui.p.set_viewport_size(dict(width=700,height=width))
            assert fit(sides[i])>scale
            capture('wide')
            ui.p.set_viewport_size(dict(width=width,height=700))
            fit(sides[i])
        if i==1:
            capture('high')
        if i==2:
            expect(ui.p.locator('#qOverview [data-top]')).to_have_count(2)
            assert loc('#qOverview svg').evaluate("""svg=>{
              const opening=svg.querySelector('[data-opening] rect').getBoundingClientRect();
              const [low,high]=[...svg.querySelectorAll('.q-decks')];
              const roof=high.getBoundingClientRect();
              const floor=low.getBoundingClientRect();
              return Math.abs(opening.width-roof.width/2)<.1&&
                Math.abs(opening.left-roof.left-roof.width/4)<.1&&
                Math.abs(opening.top-floor.top)<.1&&opening.bottom>floor.top&&
                Math.abs(low.getTotalLength()*2-high.getTotalLength())<.1;
            }""")
            capture('gate')
        if i==3:
            for kind,n in [('brace',5),('swap',1),('ladder',5),('console',25)]:
                expect(ui.p.locator(f'#qOverview [data-symbol={kind}]')).to_have_count(n)
            expect(loc('#qOverview .q-fixed')).to_be_visible()
            capture('parts')
        back()
        tap('#quickCancel')
    ok(f'{width}px · both ends and all decks fit, proportional bays, portrait/landscape, 15 levels, gate at base, two hoists and original marks')


def gallery(sides,shot=None):
    tap('#qAllSides')
    cards = ui.p.locator('#qGallery button')
    expect(ui.p.locator('#qGallery svg')).to_have_count(len(sides))
    expect(loc('#qBoard')).to_have_count(0)
    assert cards.evaluate_all('els=>els.map(e=>e.dataset.id)')==[s['id'] for s in sides]
    assert cards.locator('strong').all_text_contents()==[f"{i+1} · {s['name']}" for i,s in enumerate(sides)]
    assert loc('#qGallery').evaluate("""e=>{
        const area=e.getBoundingClientRect();
        return [...e.children].slice(0,4).every(card=>{
          const b=card.getBoundingClientRect(), svg=card.querySelector('svg').getBoundingClientRect();
          return b.top>=area.top-.1 && b.bottom<=Math.min(area.bottom,innerHeight)+.1 &&
            b.left>=0 && b.right<=innerWidth && svg.height>0 && svg.width>0;
        });
    }""")
    if shot:
        capture(shot)


def scroll_end():
    box = loc('#qGallery').bounding_box()
    cdp = ui.p.context.new_cdp_session(ui.p)
    for _ in range(3):
        if loc('#qGallery').evaluate('e=>e.scrollTop+e.clientHeight>=e.scrollHeight-1'):
            break
        for i in range(9):
            pt = dict(x=box['x']+box['width']*.75,y=box['y']+box['height']*(.92-.1*i))
            cdp.send('Input.dispatchTouchEvent',dict(type='touchMove' if i else 'touchStart',touchPoints=[pt]))
        cdp.send('Input.dispatchTouchEvent',dict(type='touchEnd',touchPoints=[]))
    cdp.detach()
    ui.p.wait_for_function("""()=>{
      const e=document.getElementById('qGallery');
      return e.scrollTop>0 && e.scrollTop+e.clientHeight>=e.scrollHeight-1;
    }""")


def open_last(sides,shot):
    tap('#openQuickSketch')
    gallery(sides)
    scroll_end()
    capture(shot)
    last = sides[-1]
    tap(f'#qGallery [data-id="{last["id"]}"] .q-front')
    expect(loc('#qName')).to_have_value(last['name'])
    expect(loc('#qName')).to_be_visible()
    expect(ui.p.locator('#qBoard [data-row]')).to_have_count(len(last['levels'])*len(last['bays']))
    tap('#quickCancel')


def navigate(sides,offline):
    before,rev,totals = snapshot(),revision(),materials()
    open_last(sides,'ten-offline' if offline else 'ten')
    assert snapshot()==before and revision()==rev and materials()==totals
    if not offline:
        tap('#openQuickSketch')
        tap('.q-side[data-id=high] [data-side-action=delete]')
        saved()
        tap('#quickCancel')
        open_last(sides[:1]+sides[2:],'nine')
        tap('#openQuickSketch')
        tap('#qRestore')
        saved()
        tap('#quickCancel')
        open_last(sides,'restored')
        # Decouple display order from storage to catch index-based navigation.
        tap('#openQuickSketch')
        gallery(sides)
        loc('#qGallery').evaluate('e=>e.prepend(e.lastElementChild)')
        tap('#qGallery button:first-child .q-front')
        expect(loc('#qName')).to_have_value(sides[-1]['name'])
        tap('#quickCancel')
        assert snapshot()==before and materials()==totals
    ok(f'{width}px · scroll to tenth, stable navigation, saved materials unchanged, offline={offline}')


def cell(i,j=0):
    return f'[data-col="{i}"][data-row="{j}"]'


def point(selector,ident):
    box = loc(selector).bounding_box()
    return dict(id=ident,x=box['x']+box['width']/2,y=box['y']+box['height']/2)


def interrupt(multiselect,second):
    loc('#qBoard').evaluate("e=>e.scrollIntoView({block:'center'})")
    cdp = ui.p.context.new_cdp_session(ui.p)
    def send(kind,*points):
        cdp.send('Input.dispatchTouchEvent',dict(type=kind,touchPoints=list(points)))
    start,end = point(cell(0),1),point(cell(2),1)
    send('touchStart',start)
    if not multiselect:
        expect(loc('.q-drag')).to_be_visible()
    send('touchMove',end)
    if multiselect:
        expect(loc('#qCount')).to_have_text('4 valgt')
    else:
        expect(loc('.q-drop')).to_be_visible()
    if second:
        # A second contact outside the grid must cancel the first, too.
        send('touchStart',end,point('#qGridHint',2))
        send('touchEnd')
    else:
        send('touchCancel')
    cdp.detach()
    expect(loc('.q-drag,.q-drop,#qDest')).to_have_count(0)
    if multiselect:
        expect(loc('#qCount')).to_have_text('1 valgt')
        expect(loc(cell(3,1))).to_have_attribute('aria-pressed','true')
    else:
        expect(loc(cell(1))).to_have_attribute('aria-pressed','true')
    expect(ui.p.locator('.q-handle')).to_have_text(['3']*6+['2,5','1,5','1,25'])
    expect(ui.p.locator('#qBoard .brace')).to_have_count(5)
    expect(loc('#qUndo')).to_be_enabled()


def draft(sides):
    menu_edit(0)
    tap('[data-part=brace]')
    loc('#qName').fill('Kladde Nord')
    tap('#qMulti')
    tap(cell(3,1))
    for second in (False,True):
        interrupt(True,second)
    capture('selection')
    tap('#qFull')
    expect(loc('#qOverviewTitle')).to_have_text('Kladde Nord')
    expect(ui.p.locator('#qOverview [data-symbol=brace]')).to_have_count(5)
    fit(sides[0])
    expect(ui.p.locator('#qOverview .q-front-selected')).to_have_count(1)
    assert snapshot()==before and revision()==rev
    capture('draft')
    tap('#qOverview .q-front')
    back()
    expect(loc('#qCount')).to_have_text('1 valgt')
    expect(loc(cell(3,1))).to_have_attribute('aria-pressed','true')
    expect(loc('#qName')).to_have_value('Kladde Nord')
    tap('#qMulti')
    tap(cell(1))
    for second in (True,False):
        interrupt(False,second)
    capture('interrupted')
    tap('#qPlus')
    tap('#qFull')
    fit(sides[0])
    back()
    expect(loc('#qMinus')).to_be_enabled()
    tap('#qMinus')
    add_ladder()
    expect(ui.p.locator('[data-col="1"] .ladder')).to_have_count(5)
    tap('#qUndo')
    expect(loc('#qBoard .ladder')).to_have_count(0)
    expect(ui.p.locator('#qBoard .brace')).to_have_count(5)
    tap('#qUndo')
    expect(loc('#qBoard .brace')).to_have_count(0)
    expect(loc('#qUndo')).to_be_disabled()
    assert snapshot()==before and revision()==rev
    tap('#quickCancel')
    ok(f'{width}px · draft and selection retained, interrupted stroke and drag by cancel and second finger, edit then exactly two undos')


def pinch():
    menu_edit(2)
    tap('#qFull')
    expect(loc('#qOverview svg')).to_be_visible()
    cdp = ui.p.context.new_cdp_session(ui.p)
    for i in range(7):
        pts = [dict(id=k,x=width/2+(2*k-1)*(15+14*i),y=330) for k in (0,1)]
        cdp.send('Input.dispatchTouchEvent',dict(type='touchMove' if i else 'touchStart',touchPoints=pts))
    cdp.send('Input.dispatchTouchEvent',dict(type='touchEnd',touchPoints=[]))
    ui.p.wait_for_function('visualViewport.scale>1')
    cdp.send('Emulation.setPageScaleFactor',dict(pageScaleFactor=1))
    ui.p.wait_for_function('visualViewport.scale===1 && visualViewport.offsetTop===0 && visualViewport.offsetLeft===0')
    cdp.detach()
    back()
    expect(loc('#qUndo')).to_be_disabled()
    expect(ui.p.locator('#qBoard .q-gate')).to_have_count(2)
    expect(loc('#qDest')).to_have_count(0)
    tap('#quickCancel')
    assert snapshot()==final
    ok(f'{width}px · native pinch in offline read view, editor and saved case unchanged')


with sync_playwright() as pw:
    for width in (320,360):
        with TemporaryDirectory() as profile:
            for offline in (False,True):
                ctx = pw.chromium.launch_persistent_context(profile,executable_path=CHROMIUM,
                    args=['--no-sandbox'],offline=offline,has_touch=True,is_mobile=True,
                    viewport={'width':width,'height':700})
                ui.p = ctx.new_page()
                ui.p.bring_to_front()
                reply = ui.p.goto(url)
                ready(ui.p)
                sides = fixture()
                if offline:
                    assert reply.from_service_worker and not ui.p.evaluate('navigator.onLine')
                    assert snapshot()==final
                else:
                    expect(loc('#offlineState')).to_have_text('Klar til offlinebrug',timeout=20000)
                    store(sides[:4])
                    before,rev,totals = snapshot(),revision(),materials()
                    tap('#openQuickSketch')
                    gallery(sides[:4],'four')
                    back()
                    tap('#quickCancel')
                    draft(sides)
                    views(sides)
                    assert snapshot()==before and revision()==rev and materials()==totals
                    store(sides)
                navigate(sides,offline)
                final = snapshot()
                if offline:
                    pinch()
                assert not ui.errors,ui.errors
                ctx.close()
