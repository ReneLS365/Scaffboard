"""Embed the frozen StilladsSkitse engine and a case-scoped storage adapter in the standalone app."""
from base64 import b64encode
from hashlib import sha256
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
def engine_html():
    source = (ROOT / 'baseline/StilladsSkitse-v3.html').read_text()
    def replace_once(old, new):
        nonlocal source
        if source.count(old) != 1:
            raise ValueError(f'Engine entry point changed: {old[:60]}')
        source = source.replace(old,new)
    # The iframe's storage is a synchronous case-local facade for the native editor.
    # Persistence is owned by the host's revision-checked IndexedDB transaction.
    replace_once('<script id="sketchCode">', '<script id="sketchCode">\n' +
                 (ROOT / 'integration/engine_storage.js').read_text())
    replace_once("  const seed=getProject($('sketchSeed')?.textContent);", 
                 (ROOT / 'integration/engine_bridge.js').read_text()+"\n  const seed=null;")
    replace_once("}else boot();", "}else { p=M.makeProject('blank','Ny fagplan'); }")
    replace_once("case 'portable':portable();break;", "case 'portable':closeDialog();parent.scaffboard.exportCase();break;")
    replace_once("const loaded=planner.restore(JSON.parse(await file.text()))", "const loaded=validateCaseProject(JSON.parse(await file.text()))")
    replace_once("SketchRelease.watch({portable:true,busy:()=>!!document.querySelector('dialog[open]')||desk.busy()||!!interaction||!!draft||!stored});",
                 "document.getElementById('buildState').textContent='00b112105119';")
    replace_once("  function updateSave(){", "  function updateSave(){\n    if(parent.scaffboard?.status){$('saveState').textContent=parent.scaffboard.status();return;}")
    # Only this exact, build-time script can execute in the frame.
    code=re.search(r'<script id="sketchCode">(.*?)</script>',source,re.S)[1]
    digest=b64encode(sha256(code.encode()).digest()).decode()
    policy=f"default-src 'none'; script-src 'sha256-{digest}'; style-src 'unsafe-inline'; img-src data: blob:; form-action 'none'; base-uri 'none'"
    return source.replace('<head>',f'<head>\n<meta http-equiv="Content-Security-Policy" content="{policy}">',1)

if __name__ == '__main__':
    target=ROOT/'app/index.html'
    html,n=re.subn(r'(<script id="scaffoldSource" type="application/octet-stream">).*?(</script>)',
                  lambda m:m[1]+b64encode(engine_html().encode()).decode()+m[2],target.read_text(),count=1,flags=re.S)
    assert n==1
    target.write_text(html)
