"""One help source, modal isolation and offline access from the actual quick flow."""
import functools
from http.server import ThreadingHTTPServer
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
from urllib.parse import urlsplit, parse_qs

import mobile as ui
from mobile import eng, expect, layout, loc, ok, sync_playwright, tap
from runtime import CHROMIUM

TOPICS = ['cases','purpose','levels','grid','scope','door','gate','ladder','frame','foundation','anchors','materials','backup']
NORMAL = 'Ny sag → Tilføj side → Vælg formål → Indtast mål → Vælg og lås etagetyper → Tegn og ret → Gem side → Materialeliste.'


class Site(ui.Quiet):
    def end_headers(self):
        self.send_header('Cache-Control','no-store')
        super().end_headers()

    def do_GET(self):
        if 'If-Modified-Since' in self.headers:
            del self.headers['If-Modified-Since']
        super().do_GET()


def shot(name):
    if folder:=os.getenv('SKITSE_SHOTS'):
        ui.p.screenshot(path=str(Path(folder)/f'{width}-{name}.png'))


def button(topic,where=''):
    return loc(f'{where} button[data-quick-help="{topic}"]')


def close_help(opener,escape=False):
    if escape:
        ui.p.keyboard.press('Escape')
    else:
        tap('#qHelpClose')
    expect(loc('#quickHelp')).to_have_count(0)
    expect(opener).to_be_focused()


def verify_help(topic,where='',escape=False):
    opener=button(topic,where)
    opener.scroll_into_view_if_needed()
    box=opener.bounding_box()
    assert box['width']>=44 and box['height']>=44,box
    was=eng('caseEngine.snapshot()')
    state='''()=>Array.from(document.querySelectorAll(
        '#quickSketch, #qDock, #qBoard, #qGateDialog, #qAccessDialog, #qDoorDialog, #qFoundationDialog, #qLevels'
    ),e=>[e.id,e.scrollTop,e.scrollLeft,e.getAttribute('style'),
        Array.from(e.querySelectorAll('[aria-pressed],input,select,#qUndo'),c=>[
            c.id,c.value,c.getAttribute('aria-pressed'),c.disabled])])'''
    interactive=ui.p.evaluate(state)
    opener.tap()
    expect(loc('#quickHelpTitle')).to_have_text(titles[topic])
    expect(loc(f'#quickHelp [data-help-topic="{topic}"]')).to_be_visible()
    assert ui.p.locator('#quickHelp .q-help-content p').all_text_contents()==paragraphs[topic]
    expect(loc('#qHelpClose')).to_be_focused()
    assert loc('#quickHelp').evaluate('d=>d.scrollWidth<=d.clientWidth')
    assert ui.p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    shot(topic)
    close_help(opener,escape)
    assert ui.p.evaluate(state)==interactive,topic
    assert eng('caseEngine.snapshot()')==was,topic


def guide(where='',all_topics=False):
    opener=button('all',where)
    opener.tap()
    expect(loc('#quickHelpTitle')).to_have_text('Sådan bruger du Hurtig skitse')
    expect(loc('.q-help-path')).to_have_text(NORMAL)
    assert ui.p.locator('#quickHelp [data-help-topic]').evaluate_all('els=>els.map(e=>e.dataset.helpTopic)')==TOPICS
    assert loc('#quickHelp').evaluate('d=>d.scrollWidth<=d.clientWidth')
    shot('guide')
    if all_topics:
        for i,k in enumerate(TOPICS):
            detail=loc(f'[data-help-topic="{k}"]')
            summary=detail.locator('summary')
            titles[k]=summary.inner_text()
            if i==0:
                summary.focus()
                ui.p.keyboard.press('Enter')
            else:
                summary.tap()
            expect(detail).to_have_attribute('open','')
            paragraphs[k]=detail.locator('p').all_text_contents()
            assert len(paragraphs[k])>=2
            summary.tap()
            expect(detail).not_to_have_attribute('open','')
    close_help(opener)


def open_page(ctx,address):
    ui.p=ctx.new_page()
    ui.p.on('pageerror',lambda e:ui.errors.append(str(e)))
    reply=ui.p.goto(address)
    ui.p.wait_for_function('!!window.flowHost&&!document.body.inert')
    return reply


def context(pw,profile,offline=False):
    return pw.chromium.launch_persistent_context(profile,executable_path=CHROMIUM,args=['--no-sandbox'],
        has_touch=True,is_mobile=True,offline=offline,viewport=dict(width=width,height=740))


def material_lines():
    tap('#qMaterials')
    counts=loc('#qLines').inner_text()
    tap('#qCloseList')
    expect(loc('#qMaterials')).to_be_visible()
    return counts


def field(col,level=0):
    return f'[data-col="{col}"][data-row="{level}"]'


def scenario(address):
    tap('#quickCases')
    tap('.quick-cases .q-help-menu summary')
    guide(all_topics=True)
    verify_help('backup','.quick-cases')
    tap('#createCase')
    tap('#qSides .q-help-menu summary')
    guide('#qSides')
    verify_help('backup','#qSides')
    tap('#qAdd')
    verify_help('purpose',escape=True)
    tap('[data-job=facade]')
    for k,v in [('Length','12'),('Height','5'),('Floors','3')]:
        loc('#quick'+k).fill(v)
    tap('#quickForm button.primary')
    expect(loc('#quickChoose')).to_have_text('Redigér i gitteret')
    tap('#quickChoose')
    verify_help('levels')
    tap('#qLock')
    expect(loc('#qUndo')).to_be_disabled()
    tap('#qSave')
    expect(loc('#qMaterials')).to_be_visible()
    side_address=ui.p.url
    baseline=eng('caseEngine.quickRead()')
    original=material_lines()
    tap('#quickResume')
    loc('#qScope').select_option('cell')
    tap('[data-part=brace]')
    expect(loc('#qUndo')).to_be_enabled()
    tap('#qPlus')
    verify_help('scope')
    tap('#qPoint summary')
    guide('#qPoint')
    expect(loc('#qPoint')).to_have_attribute('open','')
    tap('#qPoint summary')
    tap('#qMinus')
    tap('#qMulti')
    for col in (1,2):
        for level in (0,1):
            tap(field(col,level))
    verify_help('grid')
    tap('[data-batch=gate]')
    tap('[data-beam="6000"]')
    verify_help('gate',escape=True)
    expect(loc('#qGateApply')).to_be_enabled()
    tap('#qGateCancel')
    expect(loc('#qCount')).to_have_text('4 valgt')
    tap('#qMulti')
    tap(field(0))
    tap('#qDoorStart')
    verify_help('door')
    tap('#qDoorCancel')
    tap('[data-part=ladder]')
    verify_help('ladder')
    tap('#qAccessCancel')
    tap('#qExtras summary')
    verify_help('anchors')
    tap('#qSuggestStarts')
    verify_help('foundation')
    tap('#qFoundationCancel')
    expect(loc('#qBoard .brace')).to_have_count(1)
    layout()
    expect(loc('#qFoundationDialog')).to_have_count(0)
    tap('#qUndo')
    expect(loc('#qBoard .brace')).to_have_count(0)
    expect(loc('#qUndo')).to_be_disabled()
    tap('#qSave')
    expect(loc('#qMaterials')).to_be_visible()
    assert eng('caseEngine.quickRead()')==baseline and material_lines()==original
    layout()
    # Follow the documented ordinary case list and the same case ID to its export.
    ui.p.goto(address)
    ui.ready(ui.p)
    tap('[data-action=cases]')
    key=parse_qs(urlsplit(side_address).query)['skitse'][0]
    tap(f'#caseRows a[href*="{key}"]')
    expect(loc('[data-action=export]')).to_be_visible()
    assert eng('caseEngine.quickRead()')==baseline
    html=ui.download()
    ok(f'{width}px · all {len(TOPICS)} guide topics and 11 context placements, focus and draft/history/materials')
    return side_address,html,baseline,original


def import_copy(html,baseline,original):
    ui.ready(ui.p)
    tap('[data-action=cases]')
    tap('[data-action=files]')
    with ui.p.expect_file_chooser() as picker:
        tap('#importSketch')
    picker.value.set_files(dict(name='sag.html',mimeType='text/html',buffer=html))
    ui.p.wait_for_url('**/?skitse=*')
    expect(loc('#openQuickSketch')).to_be_visible()
    assert eng('caseEngine.quickRead()')==baseline
    quick=ui.p.url+'&vis=skitse'
    ui.p.goto(quick)
    expect(loc('#qMaterials')).to_be_visible()
    assert material_lines()==original
    tap('#qSides .q-help-menu summary')
    guide('#qSides')


with sync_playwright() as pw:
    for width in (320,360):
        titles,paragraphs={},{}
        with TemporaryDirectory() as profile,TemporaryDirectory() as fresh:
            server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Site,directory=str(ui.APP)))
            threading.Thread(target=server.serve_forever,daemon=True).start()
            address=f'http://127.0.0.1:{server.server_port}/'
            ctx=context(pw,profile)
            open_page(ctx,address)
            side_address,html,baseline,original=scenario(address)
            expect(loc('#offlineState')).to_have_text('Klar til offlinebrug',timeout=20000)
            ctx.close()
            ctx=context(pw,fresh)
            open_page(ctx,address)
            import_copy(html,baseline,original)
            ctx.close()
            server.shutdown()
            server.server_close()
            ctx=context(pw,profile,True)
            reply=open_page(ctx,side_address)
            assert reply.from_service_worker and not ui.p.evaluate('navigator.onLine')
            assert eng('caseEngine.quickRead()')==baseline and material_lines()==original
            tap('#qSides .q-help-menu summary')
            guide('#qSides')
            shot('offline')
            verify_help('backup','#qSides')
            assert not ui.errors,ui.errors
            ctx.close()
            ok(f'{width}px · editable HTML imported in fresh profile, help and materials with server stopped')
