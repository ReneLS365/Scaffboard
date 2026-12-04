"""Parity of the embedded native editor and end-to-end combined case checks."""
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import json
import sys
import re
from playwright.sync_api import sync_playwright, expect
from baseline import (ROOT,FIXTURES,RESULTS,LocalHandler,ThreadingHTTPServer,model_summary,record,
                      click,saved_download,open_board,open_portable,seed,save_json)
sys.path.insert(0,str(ROOT/'integration'))
from build_engine import engine_html

SOURCE=FIXTURES/'stilladsskitse'
PLAN=json.loads((SOURCE/'project.skitse.json').read_text())
def parity(browser,url,scratch):
    ctx=browser.new_context(viewport={'width':1280,'height':960},device_scale_factor=1)
    original=ctx.new_page()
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

def main():
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(LocalHandler,directory=str(ROOT)))
    with server,TemporaryDirectory() as dest,sync_playwright() as pw:
        Thread(target=server.serve_forever,daemon=True).start()
        browser=pw.chromium.launch(executable_path='/usr/bin/chromium')
        base=f'http://127.0.0.1:{server.server_port}'
        parity(browser,base,Path(dest))
        save_json(ROOT/'tests/phase4-run.json',{'chromium':browser.version,'tests':RESULTS})
        browser.close();server.shutdown()

if __name__=='__main__':main()
