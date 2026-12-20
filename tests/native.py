"""Parity of the embedded native editor and end-to-end combined case checks."""
from runtime import CHROMIUM
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import json
import sys
import re
from playwright.sync_api import sync_playwright, expect
from drawing_helpers import (ROOT,FIXTURES,RESULTS,LocalHandler,ThreadingHTTPServer,model_summary,record,
                      click,saved_download,open_board,open_portable,seed,show_drawing)
sys.path.insert(0,str(ROOT/'integration'))
from build_engine import engine_html

SOURCE=FIXTURES/'stilladsskitse'
PLAN=json.loads((SOURCE/'project.skitse.json').read_text())
def parity(browser,url,scratch):
    ctx=browser.new_context(viewport={'width':1280,'height':960},device_scale_factor=1)
    original=ctx.new_page()
    # Normalize only the product label in the frozen PNG oracle. Everything
    # else, including the rendered position and a new label in the app, must match.
    original.add_init_script("""(() => {
        const fill = CanvasRenderingContext2D.prototype.fillText;
        CanvasRenderingContext2D.prototype.fillText = function(text, x, y, ...rest) {
            if (text === 'StilladsSkitse' && x === 27 && y === 28) text = 'Scaffboard';
            return fill.call(this, text, x, y, ...rest);
        };
    })()""")
    original.goto(url+'/baseline/StilladsSkitse-v3.html')
    ls=json.loads((SOURCE/'localstorage.json').read_text())
    original.evaluate('s=>Object.entries(s).forEach(([k,v])=>localStorage.setItem(k,v))',ls)
    original.reload()
    p=json.loads(ls['stilladsskitse.v1.project.'+ls['stilladsskitse.v1.active']])
    host=ctx.new_page()
    host.goto(url+'/baseline/')
    host.set_content('<style>*{margin:0} iframe{border:0;width:100vw;height:100vh}</style><iframe></iframe>')
    host.evaluate("html=>{window.scaffboard={changed(){}};document.querySelector('iframe').srcdoc=html}",engine_html())
    frame=host.frames[1]
    frame.wait_for_function('!!window.caseEngine')
    frame.evaluate("s=>caseEngine.loadCase(caseEngine.validateCase(s))",dict(version=1,active=p['id'],projects=[p],prefs=json.loads(ls['stilladsskitse.v1.prefs']),drafts=[]))
    restored=frame.evaluate('caseEngine.active()')
    oracle=json.loads((SOURCE/'model-reference.json').read_text())
    assert model_summary(frame,restored)==model_summary(original,p)==oracle
    for v in ['plan','front','iso']:
        for editor in [original,frame]:
            click(editor,'[data-view="'+v+'"]')
            click(editor,'[data-act="share"]')
        images=[e.locator('.sheet-thumb').get_attribute('src') for e in [original,frame]]
        assert images[0]==images[1],v
        for e in [original,frame]:click(e,'#dialog [data-act="close"]')
    record('F4-01','PASS','Identisk fagmodel, hjørner, fag, højdeprofiler, åbninger, noter og pakkeliste. Originalens og adapterens PNG-forhåndsvisning matchede pixel for pixel i plan, facade og 3D.')
    ctx.close()

def combined(browser,url,scratch):
    from journal import read, NEW, export_file, import_file
    from drawing_helpers import draw
    ctx=browser.new_context(viewport={'width':1000,'height':900},service_workers='block',reduced_motion='reduce')
    page=ctx.new_page()
    errors=[];remote=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    page.on('request',lambda r:remote.append(r.url) if 'untrusted.invalid' in r.url else None)
    board=url+'/app-flow/'
    open_board(page,board)
    expect(page.locator('#draftMessage')).to_have_text('Ny kladde')
    draw(page,(260,350),(330,370))
    read(page,cursor=0)
    click(page,'#caseButton')
    probe_html='<script>parent.executed=true</script><img src="https://untrusted.invalid/test"><script id="sketchSeed" type="application/json">'+json.dumps(PLAN)+'</script>'
    file={'name':'native.html','mimeType':'text/html','buffer':probe_html.encode()}
    page.locator('#casePlanFile').set_input_files(file)
    page.wait_for_function("() => document.querySelector('#scaffoldFrame').contentWindow.caseEngine.snapshot()?.projects.length===1")
    click(page,'#caseScaffold')
    native=page.frames[1]
    expected=model_summary(native,native.evaluate('caseEngine.active()'))
    assert expected==model_summary(native,PLAN)
    # Native wizard draft and revision-checked cross-view storage.
    click(native,'[data-act="quickHouse"]')
    native.locator('[data-allside="0"][data-k="h0"]').fill('3,67')
    click(native,'[data-pcmd="savedraft"]')
    click(native,'[data-view="front"]')
    click(page,'#insertReference')
    page.mouse.click(410,450)
    steps=read(page,cursor=1)['steps']
    ref=steps[-1]['object']
    assert ref['kind']=='planRef' and ref['planId']==PLAN['id'] and ref['runId']==PLAN['selected']
    click(page,'#moveObject');page.mouse.click(450,480)
    moved=read(page,cursor=2)['steps'][-1]
    assert moved['object']['start']!=ref['start'] and moved['object']['planId']==ref['planId']
    click(page,'#copyObject');read(page,cursor=3)
    click(page,'#objectTools');click(page,'#summaryMode')
    expect(page.locator('#summaryBody')).to_contain_text('Referencer til Stillads (1)')
    click(page,'#summaryDialog [data-close]')
    page.reload();show_drawing(page);expect(page.locator('body')).not_to_have_attribute('inert','')
    click(page,'#caseButton');click(page,'#caseScaffold');native=page.frames[1]
    assert expected==model_summary(native,native.evaluate('caseEngine.active()'))
    click(native,'[data-act="quickHouse"]')
    assert native.locator('[data-allside="0"][data-k="h0"]').input_value()=='3,67'
    click(native,'#dialog [data-act="close"]')
    click(page,'#backToDrawing')
    out=scratch/'case.html'
    payload=export_file(page,out)
    assert payload['scaffold']['projects'][0]['id']==PLAN['id'] and payload['scaffold']['drafts'] and len(payload['steps'])==4
    offline=browser.new_context(viewport={'width':1000,'height':900},service_workers='block')
    offline.set_offline(True)
    reopened,calls,mode=open_portable(offline,out,'F4-fil')
    expect(reopened.locator('#draftMessage')).to_have_text('Gemt på enheden')
    click(reopened,'#caseButton');click(reopened,'#caseScaffold')
    existing=reopened.frames[1]
    assert model_summary(existing,existing.evaluate('caseEngine.active()'))==expected
    assert not calls and not errors and not remote and not page.evaluate('window.executed || false'),(calls,errors,remote)
    assert page.evaluate("Object.keys(window.localStorage).filter(k=>k.startsWith('stilladsskitse.'))")==[]
    record('F4-02','PASS','Fritegning og fagplan genåbnet sammen fra IndexedDB og offline HTML. Målkladde og manuel pakkeliste bevaret. Flyttet og duplikeret facadereference talte én gang og ændrede ingen husmål.')
    offline.close()
    # Invalid native input cannot overwrite the drawing or run supplied HTML.
    before=read(page)
    click(page,'#caseButton')
    page.locator('#casePlanFile').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{"schema":1,"runs":[]}'})
    expect(page.locator('#caseError')).to_contain_text('kunne ikke')
    assert read(page)==before
    click(page,'#caseDrawing')
    import_file(page,'original.skitse.json',json.dumps(PLAN).encode())
    page.wait_for_url(re.compile(r'.*\?skitse=plan-.*'))
    expect(page.locator('body')).not_to_have_attribute('inert','')
    native=page.frames[1]
    assert model_summary(native,native.evaluate('caseEngine.active()'))==expected
    assert read(page,NEW)==before
    record('F4-03','PASS','Både native JSON og HTML-seed importeret som data. Ugyldig import bevarede kladden, og browseren udførte ingen scripts eller billedkald fra importfilen.')
    ctx.close()

def main():
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(LocalHandler,directory=str(ROOT)))
    with server,TemporaryDirectory() as dest,sync_playwright() as pw:
        Thread(target=server.serve_forever,daemon=True).start()
        browser=pw.chromium.launch(executable_path=CHROMIUM)
        base=f'http://127.0.0.1:{server.server_port}'
        if "--combined" not in sys.argv: parity(browser,base,Path(dest))
        combined(browser,base,Path(dest))

        browser.close();server.shutdown()

if __name__=='__main__':main()
