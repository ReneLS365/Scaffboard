"""Release checks against the extracted app and original apps on a local HTTP server."""
from base64 import b64encode
from functools import partial
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event, Thread
from zipfile import ZipFile
import json
import re
import subprocess
import sys

from PIL import Image
from playwright.sync_api import TimeoutError as PlaywrightTimeout, expect, sync_playwright
from baseline import (ROOT, FIXTURES, RESULTS, ThreadingHTTPServer, click, draft, draw, open_board,
                      open_portable, record, save_json, saved_download, seed, tool, restore_fixtures)
from phase1 import ReleaseHandler, TRACE_2D, frame, responsive, with_viewport
from phase2 import import_file, read
from phase4 import PLAN
from case_navigation import case_navigation


PWA_FILES = ('index.html', 'install.js', 'sw.js', 'manifest.webmanifest',
             'icon-192.png', 'icon-512.png', 'icon-512-maskable.png')


class Phase5Handler(ReleaseHandler):
    def do_GET(self):
        if self.path.startswith('/handoff/'):
            if self.server.disconnected:
                # Even a worker fetch outside Playwright's emulated tab network fails.
                self.connection.close()
                return
            if self.server.interrupted and self.path.endswith('/icon-512-maskable.png'):
                self.send_error(503)
                return
            self.path = self.path.replace('/handoff/', '/' + self.server.handoff + '/', 1)
        super().do_GET()


def phase4_handoff(browser, server, url, path, prior='phase4', old_shell='6'):
    address = url + '/handoff/'
    database = 'SkitseBraet-v4:/handoff/'
    for interrupted in (False, True):
        server.handoff = prior
        server.disconnected = server.interrupted = False
        context = browser.new_context(viewport={'width': 900, 'height': 900})
        page = context.new_page()
        open_board(page, address)
        page.wait_for_function(f"sessionStorage.getItem('skitsebraet.reloaded.skitsebraet-shell-{old_shell}')==='1'")
        expect(page.locator('body')).not_to_have_attribute('inert', '')
        draw(page, (255, 245), (360, 275))
        original = read(page, database, cursor=0)

        server.handoff = 'app'
        server.interrupted = interrupted
        if interrupted:
            result = page.evaluate("""async () => {
                const reg = await navigator.serviceWorker.ready;
                const result = new Promise((resolve, reject) => {
                    const timer = setTimeout(() => reject(Error('Opdatering afventes')), 16000);
                    reg.addEventListener('updatefound', () => {
                        const worker = reg.installing;
                        worker.addEventListener('statechange', () => {
                            if (['redundant', 'activated'].includes(worker.state)) {
                                clearTimeout(timer);
                                resolve(worker.state);
                            }
                        });
                    }, {once: true});
                });
                await reg.update();
                return result;
            }""")
            assert result == 'redundant' and page.evaluate('caches.keys()') == ['skitsebraet-shell-' + old_shell]
        else:
            page.reload()
            expect(page.locator('meta[name=skitsebraet-shell]')).to_have_attribute('content', 'skitsebraet-shell-9')
            expect(page.locator('#offlineState')).to_have_text('Klar til offlinebrug', timeout=20000)

        for tab in context.pages:
            tab.close()
        server.disconnected = True
        context.set_offline(True)
        cold = context.new_page()
        navigations = []
        cold.on('framenavigated', lambda f: navigations.append(f.url) if f == cold.main_frame else None)
        response = cold.goto(address)
        build = prior if interrupted else 'app'
        assert response.from_service_worker and response.body() == (path/build/'index.html').read_bytes(), build
        assert read(cold, database, cursor=0) == original
        if not interrupted:
            expect(cold.locator('#offlineState')).to_have_text('Klar til offlinebrug')
        assert navigations == [address], navigations
        context.close()
        if interrupted:
            record('opdatering-afbrudt-' + old_shell, 'PASS', 'Sidste ikon fik HTTP 503. Den forrige version åbnede offline på første navigation med den oprindelige kladde.')
        else:
            record('opdatering-første-åbning-' + old_shell, 'PASS', 'Fra shell-' + old_shell + ' til den nye onlineversion. Efter klarstatus og lukning af alle faner kom hele den nye HTML fra service workeren på første navigation uden net. Kladden var identisk.')


def upgrade_and_rollback(browser,server,url):
    context=browser.new_context(viewport={'width':900,'height':900})
    page=context.new_page()
    address=url+'/upgrade/'
    open_board(page,address)
    page.wait_for_function('!!navigator.serviceWorker.controller')
    draw(page,(260,230),(350,250))
    before=draft(page,0)
    page.evaluate("""() => {
        const sw=navigator.serviceWorker;
        sw.addEventListener('message',e=>{
            if(e.source===sw.controller)window.installedVersion=e.data?.version;
        });
        sw.addEventListener('controllerchange',()=>sw.controller?.postMessage({type:'skitsebraet-shell-version'}));
    }""")
    server.release='app'
    server.asset_gate.set()
    page.evaluate('async()=>{const r=await navigator.serviceWorker.ready;await r.update()}')
    page.wait_for_function("""async()=>{
        const r=await navigator.serviceWorker.getRegistration();
        const keys=await caches.keys();
        return r?.active?.state==='activated' && keys.includes('skitsebraet-shell-9') && !keys.includes('skitsebraet-shell-2');
    }""")
    page.wait_for_function("window.installedVersion==='skitsebraet-shell-9'")
    context.set_offline(True)
    page.close()
    page=context.new_page()
    open_board(page,address)
    expect(page.locator('#draftMessage')).to_have_text('Gemt på enheden')
    expect(page.locator("meta[name=skitsebraet-shell]")).to_have_attribute("content","skitsebraet-shell-9")
    state=read(page,'SkitseBraet-v4:/upgrade/',cursor=0)
    assert state['steps'][0]['object']['points']==before['steps'][0]['points']
    click(page,'#caseButton');click(page,'#caseScaffold')
    expect(page.frame_locator('#scaffoldFrame').locator('#title')).to_have_text('Ny fagplan')
    # Roll back the served app and its worker registration in this disposable profile only.
    context.set_offline(False)
    server.release='baseline'
    page.evaluate('async()=>await (await navigator.serviceWorker.ready).unregister()')
    page.close()
    restored=context.new_page()
    open_board(restored,address)
    assert restored.locator('meta[name=skitsebraet-shell]').count()==0
    assert draft(restored)==before
    click(restored,'#undoBtn')
    assert draft(restored,-1)['steps']==before['steps']
    click(restored,'#redoBtn')
    assert draft(restored,0)['steps']==before['steps']
    context.close()
    record('F5-opgradering','PASS','Shell-2 til shell-9, kold offline-start i begge visninger og tilbageførsel på samme adresse. Originalen kunne åbne, fortryde og gendanne sin oprindelige kladde.')


def combined_backup(browser,url,path):
    ctx=browser.new_context(service_workers='block',viewport={'width':1000,'height':900})
    p=ctx.new_page();open_board(p,url+'/app/')
    example=json.loads((FIXTURES/'skitsebraet/indexeddb-v1.json').read_text())['steps']
    dimension={**example[1],'scaleDenom':50,'exact':True,'start':{'x':180,'y':500},'end':{'x':340,'y':500}}
    note={'kind':'text','text':'Målt ved facade Ø','start':{'x':200,'y':560},'mm':4,'color':'#113344','plate':True}
    img=BytesIO();Image.new('RGB',(320,160),'#61833c').save(img,'JPEG')
    photo={'id':'foto','x':180,'y':500,'width':320,'height':160,'opacity':.7,'visible':True,'locked':True,'includeInExport':True}
    steps=[example[0],{'kind':'photo','photo':photo},{'kind':'add','id':'note','object':note},{'kind':'add','id':'measure','object':dimension}]
    source={'version':2,'id':'fase5-restore','steps':steps,'cursor':3,
        'photos':{'foto':'data:image/jpeg;base64,'+b64encode(img.getvalue()).decode()},
        'scaffold':{'version':1,'active':PLAN['id'],'projects':[PLAN],'drafts':[],'prefs':{}}}
    import_file(p,'mixed.json',json.dumps(source).encode())
    p.wait_for_url('**/?skitse=fase5-restore')
    expect(p.locator('#draftMessage')).to_have_text('Gemt på enheden')
    click(p,'#caseButton');click(p,'#caseScaffold')
    editor=p.frames[1]
    click(editor,'[data-act=share]')
    out=path/'sag.html'
    with p.expect_download() as downloaded: click(editor,'[data-act=portable]')
    downloaded.value.save_as(out)
    backup=seed(out,'skitseData')
    assert backup['scaffold']['active']==PLAN['id'] and backup['photos']==source['photos']
    assert backup['cursor']==3 and backup['steps'][1]['photo']==photo
    fresh=browser.new_context(service_workers='block',viewport={'width':1000,'height':900})
    fresh.set_offline(True)
    restored,requests,_=open_portable(fresh,out,'F5-fil')
    expect(restored.locator('#draftMessage')).to_have_text('Gemt på enheden')
    click(restored,'#saveBtn')
    pdf=path/'restored.pdf'
    data=saved_download(restored,'#exportPdf',pdf)
    labels=subprocess.check_output(['pdftotext','-layout',str(pdf),'-']).decode()
    assert b'/DCTDecode' in data and '2,00 m' in labels and 'Målt ved facade Ø' in labels
    click(restored,'#caseButton');click(restored,'#caseScaffold')
    assert restored.frames[1].evaluate('caseEngine.active().id')==PLAN['id']
    assert not requests
    fresh.close();ctx.close()
    record('F5-backup','PASS','Hele sagen hentet fra Stillads-menuen og gendannet offline i en frisk profil med JPEG, note, fagplan og 160 px mållinje ved 1:50. PDF-teksten angav 2,00 m.')


def loupe_edges(browser,url):
    ctx=with_viewport(browser,390,720,touch=True);ctx.add_init_script(TRACE_2D)
    p=ctx.new_page();open_board(p,url+'/app/')
    tool(p,'shapes','[data-shape="line"]')
    draw(p,(145,315),(240,340))
    for _ in range(4):click(p,'#zoomInBtn')
    click(p,'#hideUiBtn')
    session=ctx.new_cdp_session(p)
    for x,y in [(18,30),(372,96),(18,701),(372,701)]:
        p.evaluate('loupeTrace.arcs.length=0')
        session.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y,'id':1}]})
        session.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x+6,'y':y+6,'id':1}]})
        frame(p)
        cx,cy,r=p.evaluate('loupeTrace.arcs.at(-1)')
        assert r<=cx<=390-r and r<=cy<=720-r and p.evaluate('loupeTrace.screenCopies')==0
        session.send('Input.dispatchTouchEvent',{'type':'touchCancel','touchPoints':[]})
    ctx.close()
    record('F5-lup','PASS','Fire hjørner med touch, kantklip og vektorlup uden kopiering af viewport.')


def paper_sizes(browser, url, path):
    sizes = {'A4': (210, 297), 'A3': (297, 420), 'A2': (420, 594),
             'A1': (594, 841), 'A0': (841, 1189), 'XL': (1400, 2000)}
    context = browser.new_context(service_workers='block', viewport={'width': 1000, 'height': 900})
    page = context.new_page()
    open_board(page, url + '/app/')
    for size, (short, long) in sizes.items():
        for orientation, width, height in [('Portrait', short, long), ('Landscape', long, short)]:
            click(page, '#paperBtn')
            click(page, f'[data-paper="{size}"]')
            click(page, '#orient' + orientation + 'Btn')
            click(page, '#applyPaperKeepBtn')
            click(page, '#saveBtn')
            data = saved_download(page, '#exportPdf', path/'format.pdf')
            box = re.search(rb'/MediaBox \[0 0 ([\d.]+) ([\d.]+)\]', data)
            assert box and abs(float(box[1]) - width * 72 / 25.4) < 0.00001
            assert abs(float(box[2]) - height * 72 / 25.4) < 0.00001
            y = height * 4 - 12
            assert f'20 {y} m\n420 {y} l'.encode() in data
            matrix = re.search(rb'([\d.]+) 0 0 (-[\d.]+) 0 [\d.]+ cm', data)
            assert matrix and abs(float(matrix[1]) * 400 * 25.4 / 72 - 100) < 0.00001
            assert float(matrix[1]) == -float(matrix[2])
    context.close()
    record('F5-papir', 'PASS', 'A4, A3, A2, A1, A0 og Kæmpe eksporteret stående og liggende. Alle 12 PDF-filer havde de forventede fysiske sidemål og en vektorstreg på 100 mm.')


def photo_history(browser,url,path):
    context=browser.new_context(service_workers='block',viewport={'width':900,'height':900})
    p=context.new_page();open_board(p,url+'/app/')
    img=path/'test-photo.jpg'
    Image.new('RGB',(480,320),'#711f35').save(img)
    click(p,'#objectTools');click(p,'#photoMode')
    keys=[]
    for i in range(2):
        p.locator('#galleryFile').set_input_files(img)
        p.wait_for_function("() => !document.body.inert && !document.getElementById('photoControls').disabled")
        keys.append(read(p,cursor=i)['steps'][i]['photo']['id'])
    click(p,'#photoDialog [data-close]');click(p,'#undoBtn')
    read(p,cursor=0)
    def assets():
        return p.evaluate("""async() => {
            const db=await new Promise(ok=>{const r=indexedDB.open('SkitseBraet-v4:/app/');r.onsuccess=()=>ok(r.result);});
            try {
                const keys=await new Promise(ok=>{const r=db.transaction('meta').objectStore('meta').getAllKeys();r.onsuccess=()=>ok(r.result);});
                return keys.filter(k=>k.startsWith('photo:')).map(k=>k.slice(6));
            } finally {db.close();}
        }""")
    assert set(assets())==set(keys)
    draw(p,(250,280),(350,295));read(p,cursor=1)
    assert assets()==[keys[0]]
    click(p,'#undoBtn');read(p,cursor=0);p.reload();expect(p.locator('#photoDataStatus')).to_be_visible()
    context.close()
    record('F5-fotolager','PASS','Et foto med Gendan-reference blev bevaret. Da en ny streg erstattede Gendan-grenen, blev kun det forældede foto fjernet fra IndexedDB.')

def update_gesture(browser,server,url):
    context=browser.new_context(viewport={'width':900,'height':900})
    server.asset_gate.clear()
    page=context.new_page()
    navigations=[]
    page.on('framenavigated',lambda f:navigations.append(f.url) if f==page.main_frame else None)
    open_board(page,url+'/gesture/')
    page.mouse.move(240,250);page.mouse.down();page.mouse.move(350,255,steps=6)
    server.asset_gate.set()
    page.wait_for_function('!!navigator.serviceWorker.controller')
    assert not page.evaluate('skitsebraetCanReload()') and len(navigations)==1
    page.mouse.up()
    page.wait_for_function("sessionStorage.getItem('skitsebraet.reloaded.skitsebraet-shell-9')==='1'")
    expect(page.locator('#draftMessage')).to_have_text('Gemt på enheden')
    assert len(navigations)==2 and len(read(page,'SkitseBraet-v4:/gesture/',cursor=0)['steps'])==1
    context.close()
    record('F5-opdatering','PASS','Aktivering under tegning ventede på pointerup og gemt transaktion. Ét strøg og én genindlæsning.')


def install_signal(pw, url, path):
    # Incognito contexts are ineligible for native installation in Chromium.
    context=pw.chromium.launch_persistent_context(path/'install-profile', executable_path='/usr/bin/chromium',
                                                  viewport={'width':390,'height':720})
    page=context.new_page()
    page.add_init_script("""if(window===top){
        window.promptSeen=0;
        addEventListener('beforeinstallprompt',()=>promptSeen++);
    }""")
    open_board(page,url+'/app/')
    page.wait_for_function("() => sessionStorage.getItem('skitsebraet.reloaded.skitsebraet-shell-9')==='1'")
    click(page,'#caseButton')
    manifest=context.new_cdp_session(page).send('Page.getAppManifest')
    assert not manifest['errors'] and json.loads(manifest['data'])['display']=='standalone'
    try:
        page.wait_for_function('window.promptSeen>0',timeout=7000)
    except PlaywrightTimeout:
        record('F5-installationssignal','IKKE OBSERVERET','Gyldigt manifest og aktiv worker. Headless Chromium afgav intet installationssignal i testvinduet.')
    else:
        expect(page.locator('#installApp')).to_be_visible()
        record('F5-installationssignal','PASS','Chromium afgav beforeinstallprompt, og installationsknappen blev vist i sagsoverblikket.')
    page.evaluate("""() => {
        window.promptCalls = 0;
        const event = new Event('beforeinstallprompt', {cancelable: true});
        event.prompt = async () => { window.promptCalls++; };
        window.dispatchEvent(event);
    }""")
    click(page, '#installApp')
    assert page.evaluate('window.promptCalls') == 1
    expect(page.locator('#installApp')).to_be_hidden()
    record('F5-installationsknap', 'PASS', 'Simuleret installationssignal viste knappen i Sag. Et tryk åbnede prompten én gang.')
    context.close()


def standalone_file(pw, path):
    with pw.firefox.launch() as browser:
        context = browser.new_context(offline=True, viewport={'width': 1000, 'height': 900})
        page = context.new_page()
        requests = []
        page.on('request', lambda r: requests.append(r.url) if r.url.startswith(('http:', 'https:')) else None)
        backup = path/'sag.html'
        page.goto(backup.as_uri())
        expect(page.locator('#draftMessage')).to_have_text('Gemt på enheden')
        assert page.locator('[data-pwa], script[src], link[rel=stylesheet]').count() == 0
        click(page, '#caseButton')
        click(page, '#caseScaffold')
        assert page.frames[1].evaluate('caseEngine.active().id') == PLAN['id']
        click(page, '#backToDrawing')
        pdf = path/'standalone.pdf'
        click(page, '#saveBtn')
        contents = saved_download(page, '#exportPdf', pdf)
        labels = subprocess.check_output(['pdftotext', '-layout', str(pdf), '-']).decode()
        assert b'/DCTDecode' in contents and 'Målt ved facade Ø' in labels and '2,00 m' in labels
        original = seed(backup, 'skitseData')
        draw(page, (255, 255), (325, 280))
        revised = read(page, 'SkitseBraet-v4:seed:' + original['id'], cursor=4)
        assert revised['steps'][:4] == original['steps']
        assert not requests, requests
        record('F5-lokal-fil', 'PASS', f'Firefox {browser.version} åbnede selve HTML-filen fra disken i en frisk offlineprofil. Fagplan, foto, note, mållinje og et nyt gemt strøg verificeret. Ingen HTTP-kald.')


def main():
    with TemporaryDirectory() as tmp,sync_playwright() as pw:
        path=Path(tmp);app=path/'app'
        with ZipFile(sys.argv[1]) as archive:
            for name in PWA_FILES:
                archive.extract(name,app)
        for folder, commit in [('phase4', '6207155'), ('phase5previous', '5afac05'), ('house', '5c210d3')]:
            (path/folder).mkdir()
            for name in PWA_FILES:
                (path/folder/name).write_bytes(subprocess.check_output(
                    ['git', 'show', commit + ':app/' + name], cwd=ROOT))
        (path/'baseline').symlink_to(ROOT/'baseline',target_is_directory=True)
        for original in (ROOT/'baseline').iterdir():
            if original.name in ('SkitseBraet','StilladsSkitse-v3.html'):
                (path/original.name).symlink_to(original,target_is_directory=original.is_dir())
        server=ThreadingHTTPServer(('127.0.0.1',0),partial(Phase5Handler,directory=str(path)))
        server.bad_install=False;server.release='baseline';server.requests=[];server.asset_gate=Event()
        Thread(target=server.serve_forever,daemon=True).start()
        url=f'http://127.0.0.1:{server.server_port}'
        browser=pw.chromium.launch(executable_path='/usr/bin/chromium')
        checks = [
            (phase4_handoff, (browser, server, url, path)),
            (phase4_handoff, (browser, server, url, path, 'phase5previous', '7')),
            (phase4_handoff, (browser, server, url, path, 'house', '8')),
            (case_navigation, (browser, url)),
            (responsive, (browser, url)),
            (loupe_edges, (browser, url)),
            (upgrade_and_rollback, (browser, server, url)),
            (combined_backup, (browser, url, path)),
            (standalone_file, (pw, path)),
            (paper_sizes, (browser, url, path)),
            (install_signal, (pw, url, path)),
            (photo_history, (browser, url, path)),
            (update_gesture, (browser, server, url)),
            (restore_fixtures, (browser, url)),
        ]
        for test, args in checks:
            try:test(*args)
            except Exception as error:
                import traceback
                traceback.print_exc()
                record(test.__name__,'TESTFEJL',str(error))
            finally:
                for ctx in browser.contexts:ctx.close()
        save_json(ROOT/'tests/phase5-run.json',{'chromium':browser.version,'tests':RESULTS})
        browser.close();server.shutdown()
        if any(r['status']=='TESTFEJL' for r in RESULTS):raise SystemExit(1)

if __name__=='__main__':main()
