from runtime import CHROMIUM
import mobile as ui
from mobile import (Path, Quiet, ROOT, ThreadingHTTPServer, act, cell, download, errors, expect, field, fill, functools, generate, loc, ok, ready, review, runs, saved, step, sync_playwright, tap, threading)
import tempfile, shutil, base64, json, subprocess, sys, re, io, zipfile
ui.server.shutdown();ui.server.server_close()

def item(i):
    name=f'Syntetisk prøve {i}'
    def measure(mm=None):
        return dict(valueMm=mm,status='Test',sourceId='test')
    dimensions={key:dict(height=measure(),width=measure(),length=measure(mm))
                for key,mm in [('designation',3000),('physical',None),('effective',None)]}
    return dict(id=f'test-{i}',label=name,displayName=name,aliases=[],group='Test',dimensions=dimensions,
                verification='Syntetisk',designationCodes={},insertionLength=measure(),physicalWidthReference='Test')

def scan(d):
    assert not re.search(rb'company-\d{3}|BOSTA_COMPANY_CATALOG|companyBracingChoices|Bosta 2024|company-catalog\.json|Ren\xc3\xa9|Kipfingerkobling|Diagonaler 203|B\xc3\xb8jleanker|R\xc3\xb8r anker alu|R\xc3\xb8r anker st\xc3\xa5l',d,re.I)
    if d.startswith(b'PK\x03\x04'):
        with zipfile.ZipFile(io.BytesIO(d)) as z:
            for n in z.namelist():scan(z.read(n))
    if b'<script id="scaffoldSource"' in d:
        e=base64.b64decode(re.search(rb'<script id="scaffoldSource"[^>]*>([^<]+)',d)[1])
        scan(e)
        assert b'SYNTETISK TEST' in d and b'test-1' in e
        pattern=rb'const profile=(\{[^\n]+\});\n'
        assert re.search(pattern,e)[1]==re.search(pattern,d)[1]

def build(dest,items):
    (tree/'items.json').write_text(json.dumps(dict(items=items,measurementSources={'test':{'title':'Test'}})))
    subprocess.run(command+['--profile','test.json','--out',dest],cwd=tree,check=True)
    for f in dest.iterdir():scan(f.read_bytes())

def choose(i,n):
    loc('#assemblyPart').select_option('test-'+str(i));loc('#assemblyQty').fill(str(n));act('add')

with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pw:
    tree=Path(tmp)
    for path in ['app','integration/flow']:
        shutil.copytree(ROOT/path,tree/path)
    for path in ['baseline/StilladsSkitse-v3.html','integration/build_flow.py','integration/build_engine.py',
                 'integration/engine_storage.js','integration/engine_bridge.js','integration/flow_profile.py']:
        (tree/path).parent.mkdir(exist_ok=True)
        shutil.copyfile(ROOT/path,tree/path)
    command=[sys.executable,'-B','integration/build_flow.py']
    for args in [[],['--profile','missing.json']]:
        assert subprocess.run(command+args,cwd=tree,capture_output=True).returncode!=0
    assert not (tree/'app-flow').exists() and not (tree/'evidence').exists()
    (tree/'test.json').write_text(json.dumps(dict(system='BOSTA 70',synthetic=True,heading='SYNTETISK TEST',
        origin='SYNTETISK TEST',initial='test-1',anchors=[],deckGroup='Test',catalogFile='items.json')))
    v1=tree/'one';v2=tree/'two'
    build(v1,[item(i) for i in range(1,5)])
    build(v2,[dict(item(1),label='Ny testtitel',displayName='Ny testtitel'),dict(item(2),discontinued=True),item(4)])
    template = tree/'app/index.template.html'
    template.write_text(template.read_text().replace('@@ENGINE@@',''))
    result = subprocess.run(command+['--profile','test.json','--out',tree/'broken'],cwd=tree,capture_output=True)
    assert result.returncode and b'@@ENGINE@@' in result.stderr and not (tree/'broken').exists()
    ok('explicit profile required, isolated synthetic builds and decoded engine scan')
    server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(v1)))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}/'
    b=pw.chromium.launch(executable_path=CHROMIUM,args=['--no-sandbox'])
    c=b.new_context(has_touch=True,viewport={'width':390,'height':820},service_workers='block',permissions=['clipboard-write','clipboard-read'])
    ui.p=c.new_page();ui.p.goto(url);ready(ui.p)
    field('job').select_option('facade');fill(length=12,depth=8,eave=4,overhang=0)
    step(1);fill(work=4);generate()
    for i in [1,2,3]:choose(i,i)
    cell(2,1);choose(3,8);tap('#assemblyPanel details > summary');act('deleteBay');saved()
    before=runs();pending=review()
    rows=before[0]['bays'][0]['parts']['0']['added']
    assert len(pending)==1 and len(rows)==3 and all(r['profileRevision'].startswith('sha256:') for r in rows)
    # Fetch new compiled data at the same origin, leaving IndexedDB intact.
    ui.p.route(url,lambda r:r.fulfill(body=(v2/'index.html').read_bytes(),content_type='text/html'))
    ui.p.reload();ui.p.wait_for_function('!!window.flowHost&&!document.body.inert')
    assert runs()==before and review()==pending
    step(2);expect(loc('#packTotal')).to_have_text('6 stk.')
    tap('[data-pack-copy]');expect(loc('#packFeedback')).to_have_text('Pakkelisten er kopieret.')
    text=ui.p.evaluate('navigator.clipboard.readText()')
    for s in ['Syntetisk prøve 1','Udgået del','Ukendt del-ID','ikke komplet','8 ×']:
        assert s in text
    assert 'Ny testtitel' not in text
    step(1);cell(1,1);choose(4,4);saved()
    changed=runs()[0]['bays'][0]['parts']['0']['added']
    assert changed[:3]==rows and changed[-1]['profileRevision']!=rows[0]['profileRevision']
    act('edit');loc('#assemblyQty').fill('5');act('add');saved()
    changed=runs()[0]['bays'][0]['parts']['0']['added']
    assert changed[0]['name']==rows[0]['name'] and changed[0]['qty']==5
    assert changed[0]['profileRevision']==changed[-1]['profileRevision'] and changed[1:3]==rows[1:]
    assert review()==pending
    step(2);expect(loc('#packTotal')).to_have_text('14 stk.');scan(download())
    assert not errors,errors
    ok('renamed, discontinued and missing IDs, exact old rows, revision on edits, pending, totals and portable scan')
    b.close();server.shutdown()
