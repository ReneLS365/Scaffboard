"""Regression tests for the Scaffboard drawing journal and non-destructive migration."""
from runtime import CHROMIUM
from functools import partial
from pathlib import Path
from threading import Thread
from tempfile import TemporaryDirectory
import json
import re
import sys
import traceback

from playwright.sync_api import expect, sync_playwright
from drawing_helpers import (
    ROOT, FIXTURES, RESULTS, LocalHandler, ThreadingHTTPServer, change_paper,
    click, digest_canvas, draw, open_board, open_portable, record, show_drawing,
    saved_download, seed, tool,
)


BOARD = "#viewportCanvas"
OLD = "SkitseBraet-v3:/app-flow/"
NEW = "SkitseBraet-v4:/app-flow/"
READ = """async name => {
  const db = await new Promise((ok,fail) => {
    const req = indexedDB.open(name,1);
    req.onupgradeneeded = () => req.transaction.abort();
    req.onsuccess = () => ok(req.result);
    req.onerror = () => fail(req.error);
  });
  const result = await new Promise((ok,fail) => {
    const tx = db.transaction(['meta','steps']);
    const meta = tx.objectStore('meta').get('draft');
    const steps = tx.objectStore('steps').getAll();
    const keys = tx.objectStore('steps').getAllKeys();
    tx.oncomplete = () => ok({meta:meta.result ?? null, steps:steps.result, keys:keys.result});
    tx.onabort = () => fail(tx.error);
  });
  db.close();
  return result;
}"""
WRITE_LEGACY = """async ({backup,name}) => {
  const open = indexedDB.open(name,1);
  open.onupgradeneeded = () => {
    open.result.createObjectStore('meta');
    open.result.createObjectStore('steps');
  };
  const db = await new Promise((ok,fail) => {
    open.onsuccess = () => ok(open.result); open.onerror = () => fail(open.error);
  });
  const tx = db.transaction(['meta','steps'],'readwrite');
  tx.objectStore('meta').put(backup.meta,'draft');
  backup.steps.forEach((s,i) => tx.objectStore('steps').put(s,backup.keys[i]));
  await new Promise((ok,fail) => {tx.oncomplete=ok; tx.onabort=()=>fail(tx.error);});
  db.close();
}"""
PROBE = """window.testDrawing = {
  targets: () => collectTargets(),
  nearest: (p, excludeId) => nearestTarget(p, 14 / state.cam.zoom, excludeId),
  world: (x, y) => screenToWorld(x, y)
};"""


def view(browser):
    return browser.new_context(viewport={"width":900,"height":900},service_workers="block",reduced_motion="reduce")


def ready(page):
    show_drawing(page)
    expect(page.locator("body")).not_to_have_attribute("inert","")


def frame(page):
    page.evaluate("() => new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))")


def install_probe(page, url):
    app = (ROOT/"app-flow"/"index.html").read_text()
    script = app.replace("        start();\n    })();",PROBE+"\n        start();\n    })();",1)
    assert app != script
    page.route(re.compile(re.escape(url)+r"(?:\?.*)?$"),lambda route:route.fulfill(body=script,content_type="text/html; charset=utf-8"))


def read(page, name=NEW, cursor=None):
    if cursor is not None:
        expect(page.locator("#draftMessage")).to_have_text("Gemt på enheden",timeout=5000)
    value = page.evaluate(READ,name)
    if cursor is not None:
        assert value["meta"]["cursor"] == cursor,value["meta"]
    return value


def import_file(page, name, data):
    if not page.locator("#exportDialog").is_visible():
        click(page,"#saveBtn")
    page.locator("#importSketchFile").set_input_files({
        "name":name, "mimeType":"text/html" if name.endswith(".html") else "application/json",
        "buffer":data
    })


def export_file(page, path):
    click(page,"#saveBtn")
    saved_download(page,"#exportEditable",path)
    return seed(path,"skitseData")


def migration(browser, base):
    context = view(browser)
    old = context.new_page()
    open_board(old,base+"/fixtures/skitsebraet/drawing-v1.html")
    raw = json.loads((FIXTURES/"skitsebraet"/"indexeddb-v1.json").read_text())
    old.evaluate(WRITE_LEGACY,{"backup":raw,"name":OLD})
    frame(old)
    reference = digest_canvas(old,BOARD)
    page = context.new_page()
    url = base+"/app-flow/"
    install_probe(page,url)
    open_board(page,url)
    expect(page.locator("#legacyMaskStatus")).to_be_visible()
    frame(page)
    assert digest_canvas(page,BOARD) == reference
    source = read(page,OLD)
    assert source == {key:raw[key] for key in ("meta","keys","steps")}
    migration = read(page,cursor=7)
    assert migration["meta"]["version"] == 2 and len(migration["steps"]) == 9
    assert [step["kind"] for step in migration["steps"]] == [
        "paper","add","add","paper","add","add","eraser","eraser","paper"
    ]
    assert migration["steps"][1]["object"]["scaleDenom"] == 50
    assert migration["steps"][2]["object"]["scaffoldOpts"]["customDimText"] == "Fast mål · æøå"
    assert migration["steps"][1]["id"] == "legacy:1"
    targets = page.evaluate("testDrawing.targets()")
    assert not any(t["id"]=="legacy:5" for t in targets)
    assert sorted(t["k"] for t in targets if t["id"]=="legacy:4") == ["end","end","mid"], targets
    assert page.evaluate("testDrawing.nearest(testDrawing.world(305,360))") is None
    click(page,"#redoBtn")
    read(page,cursor=8)
    expect(page.locator("#legacyMaskStatus")).to_be_hidden()
    assert page.evaluate("testDrawing.targets().length") == 0
    click(page,"#undoBtn")
    read(page,cursor=7)
    frame(page)
    assert digest_canvas(page,BOARD) == reference
    page.reload()
    ready(page)
    after = read(page)
    assert after["steps"] == migration["steps"] and read(page,OLD) == source
    # Delete one visible portion, retaining other lines and the legacy masks through undo.
    tool(page,"eraser")
    click(page,"#closeDrawerBtn")
    draw(page,(270,348),(270,373))
    deleted = read(page,cursor=8)
    assert deleted["steps"][-1] == {"kind":"delete","ids":["legacy:4"]}
    click(page,"#undoBtn")
    read(page,cursor=7)
    frame(page)
    assert digest_canvas(page,BOARD) == reference and read(page,OLD) == source
    page.reload()
    ready(page)
    assert read(page)["steps"][-1] == deleted["steps"][-1]
    context.close()
    record("F2-01","PASS","Original v3 IndexedDB byteværdier og cursor bevaret. V4-replay matchede legacy-canvas, målestok, gammel måltekst og begge pixelmasker. Helt væk/halvt væk snap, Gendan og ny sletning bestod efter reload.")


def edit_and_reopen(browser, base, scratch):
    context = view(browser)
    page = context.new_page()
    url = base+"/app-flow/"
    install_probe(page,url)
    open_board(page,url)
    change_paper(page,template="white")
    tool(page,"shapes",'[data-shape="line"]')
    draw(page,(255,280),(405,280))
    draw(page,(255,330),(405,330))
    first = read(page,cursor=2)
    ids = [step["id"] for step in first["steps"][1:]]
    assert len(set(ids)) == 2
    tool(page,"eraser")
    click(page,"#closeDrawerBtn")
    draw(page,(330,255),(330,355))
    after = read(page,cursor=3)
    assert after["steps"][-1] == {"kind":"delete","ids":ids} and page.evaluate("testDrawing.targets()") == []
    # An empty eraser stroke does not make an undo entry.
    draw(page,(280,270),(280,345))
    assert read(page) == after
    click(page,"#undoBtn")
    assert len(page.evaluate("testDrawing.targets()")) == 6
    frame(page)
    painted = digest_canvas(page,BOARD)
    path = scratch/"fase-2.html"
    outgoing = export_file(page,path)
    assert outgoing["version"] == 2 and outgoing["cursor"] == 2 and outgoing["steps"] == after["steps"]
    offline = browser.new_context(offline=True,viewport={"width":900,"height":900})
    opened, requests, method = open_portable(offline,path,"F2-02-fil")
    ready(opened)
    frame(opened)
    assert not requests and opened.locator("[data-pwa]").count() == 0 and digest_canvas(opened,BOARD) == painted
    persisted = read(opened,"SkitseBraet-v4:seed:"+outgoing["id"],cursor=2)
    assert persisted["steps"] == after["steps"]
    click(opened,"#redoBtn")
    read(opened,"SkitseBraet-v4:seed:"+outgoing["id"],cursor=3)
    offline.close()
    tool(page,"shapes",'[data-shape="line"]')
    draw(page,(255,380),(405,380))
    branch = read(page,cursor=3)
    assert len(branch["steps"]) == 4 and branch["steps"][-1]["kind"] == "add"
    expect(page.locator("#redoBtn")).to_be_disabled()
    page.reload()
    ready(page)
    assert read(page) == branch
    context.close()
    record("F2-02","PASS",f"To objekter slettet atomisk. Tomt viskelæderstrøg gav intet trin. Undo/redo, grenafkortning, stabile ID'er og fuld v2 offline-eksport med Gendan bestod ({method}).")


def imports(browser, base):
    context = view(browser)
    page = context.new_page()
    url = base+"/app-flow/"
    install_probe(page,url)
    requests = []
    page.on("request",lambda req:requests.append(req.url) if "scaffboard.invalid" in req.url else None)
    open_board(page,url)
    draw(page,(230,250),(350,250))
    before = read(page,cursor=0)
    names = page.evaluate("async () => (await indexedDB.databases()).map(x=>x.name).sort()")
    source = FIXTURES/"skitsebraet"/"drawing-v1.html"
    old = seed(source,"skitseData")
    data = old["steps"][4]
    line = {key:value for key,value in data.items() if key in (
        "kind","brush","color","size","opacity","start","end","zoom","angleSnap","exact","shape"
    )}
    moved = {**line,"start": {**line["start"],"y":900},"end":{**line["end"],"y":900}}
    payload = {"version":2,"id":"moved-example","cursor":2,"steps":[
        {"kind":"add","id":"example","object":line},
        {"kind":"update","id":"example","object":moved},
        {"kind":"photo","photo":{"id":"photo-ref","x":10,"y":20,"width":200,"height":100,"opacity":0.5,
            "visible":True,"locked":False,"includeInExport":True}},
    ]}
    invalid = {**payload,"id":"bad-example","cursor":0,
        "steps":[payload["steps"][0],{"kind":"delete","ids":["missing"]}]}
    import_file(page,"bad.json",json.dumps(invalid).encode())
    expect(page.locator("#toastText")).to_have_text("Skitsefilen kunne ikke åbnes eller gemmes")
    assert read(page) == before and page.url == url
    assert page.evaluate("async () => (await indexedDB.databases()).map(x=>x.name).sort()") == names

    html = ('<!doctype html><img src="https://scaffboard.invalid/image">'
            '<iframe src="https://scaffboard.invalid/frame"></iframe>'
            '<script src="https://scaffboard.invalid/logic"></script><script>window.demoExecuted=true</script>'
            '<script id="skitseData" type="application/json">'+json.dumps(payload)+'</script>')
    import_file(page,"moved.html",html.encode())
    page.wait_for_url(url+"?skitse=moved-example")
    ready(page)
    expect(page.locator("#photoDataStatus")).to_be_visible()
    p = moved["start"]
    assert page.evaluate("p=>testDrawing.nearest(p)?.id",p) == "example"
    assert page.evaluate("p=>testDrawing.nearest(p,'example')",p) is None
    assert page.evaluate("p=>testDrawing.nearest(p)",line["start"]) is None
    assert page.evaluate("window.demoExecuted ?? false") is False and not requests
    name = "SkitseBraet-v4:seed:moved-example"
    mine = read(page,name,cursor=2)
    assert len(mine["steps"]) == 3 and read(page) == before
    import_file(page,"moved.html",html.encode())
    expect(page.locator("#toastText")).to_have_text("Skitsefilen er allerede åben")
    assert read(page,name) == mine
    click(page,"#saveBtn")
    click(page,"#localSketch")
    page.wait_for_url(url)
    ready(page)
    assert read(page) == before

    import_file(page,"gammel.html",source.read_bytes())
    page.wait_for_url(url+"?skitse="+old["id"])
    ready(page)
    old_name = "SkitseBraet-v4:seed:"+old["id"]
    legacy = read(page,old_name,cursor=old["cursor"])
    assert len(legacy["steps"]) == len(old["steps"])
    expect(page.locator("#legacyMaskStatus")).to_be_visible()
    import_file(page,"gammel.html",source.read_bytes())
    expect(page.locator("#toastText")).to_have_text("Skitsefilen er allerede åben")
    assert read(page,old_name) == legacy and read(page) == before and not requests
    context.close()
    record("F2-03","PASS","Ugyldig Gendan-handling afvist før skrivning. Importerede v1/v2 som særskilte kladder uden dubletter. HTML hentede ingen indlejrede ressourcer. Flyttet objekt snappede kun på ny placering og kunne udelukkes via ID.")


def concurrent_storage(browser, base, scratch):
    context = view(browser)
    one = context.new_page()
    two = context.new_page()
    url = base+"/app-flow/"
    open_board(one,url)
    open_board(two,url)
    draw(one,(250,240),(350,240))
    original = read(one,cursor=0)
    draw(two,(250,300),(350,300))
    expect(two.locator("#draftMessage")).to_have_text("Ændret i anden fane · hent kopi")
    assert read(two) == original
    assert export_file(two,scratch/"conflict.html")["steps"][0]["id"] != original["steps"][0]["id"]
    one.evaluate("""() => {
      const put = IDBObjectStore.prototype.put;
      IDBObjectStore.prototype.put = function (value,...args) {
        if(this.name==='meta' && value.revision>1) {
          this.transaction.abort();
          return;
        }
        return put.call(this,value,...args);
      };
    }""")
    draw(one,(250,350),(350,350))
    expect(one.locator("#draftMessage")).to_have_text("Ikke gemt · hent kopi")
    assert read(one) == original
    assert len(export_file(one,scratch/"quota.html")["steps"]) == 2
    context.close()
    record("F2-04","PASS","Fanekonflikt og afbrudt skrivetransaktion bevarede både gemt cursor og trin. Ændringer i hukommelsen kunne hentes som kopi.")



def geometry_and_offline(browser, base):
    context = browser.new_context(viewport={"width":900,"height":900},has_touch=True,reduced_motion="reduce")
    page = context.new_page()
    errors = []
    page.on("pageerror",lambda error:errors.append(str(error)))
    url = base+"/app-flow/"
    page.goto(url,wait_until="domcontentloaded")
    expect(page.locator("#offlineState")).to_have_text("Klar til offlinebrug",timeout=30000)
    ready(page)
    change_paper(page,template="white")
    tool(page,"shapes",'[data-shape="circle"]')
    draw(page,(255,240),(365,350))
    circle = read(page,cursor=1)["steps"][-1]
    tool(page,"eraser")
    click(page,"#closeDrawerBtn")
    page.touchscreen.tap(310,295)
    assert read(page)["meta"]["cursor"] == 1
    page.touchscreen.tap(255,295)
    assert read(page,cursor=2)["steps"][-1] == {"kind":"delete","ids":[circle["id"]]}
    tool(page,"scaffold",'[data-scaf="facade"]')
    click(page,"#closeDrawerBtn")
    draw(page,(250,380),(435,475))
    facade = read(page,cursor=3)["steps"][-1]
    assert facade["object"]["scaleDenom"] == 50
    tool(page,"eraser")
    click(page,"#closeDrawerBtn")
    page.touchscreen.tap(250,462)
    assert read(page,cursor=4)["steps"][-1] == {"kind":"delete","ids":[facade["id"]]}
    click(page,"#undoBtn")
    current = read(page,cursor=3)
    frame(page)
    painted = digest_canvas(page,BOARD)
    assert not errors,errors
    page.close()
    context.set_offline(True)
    offline = context.new_page()
    open_board(offline,url)
    frame(offline)
    assert read(offline) == current and digest_canvas(offline,BOARD) == painted
    assert offline.evaluate("async () => (await (await caches.open(document.querySelector('[name=skitsebraet-shell]').content)).keys()).length") == 6
    context.close()
    record("F2-05","PASS","Touch ramte ellipsens kant, mens det tomme felt gav intet trin. Facadens geometri kunne slettes og gendannes. Appen genåbnede koldt offline med identisk kladde og canvas.")


def legacy_resize(browser, base):
    raw = json.loads((FIXTURES/"skitsebraet"/"indexeddb-v1.json").read_text())
    steps = raw["steps"][:8]
    small = {**steps[3]["paper"],"paperId":"A4","orientation":"landscape"}
    large = {**steps[3]["paper"],"paperId":"A3","orientation":"portrait"}
    steps += [{"kind":"paper","paper":small,"blank":False},{"kind":"paper","paper":large,"blank":False}]
    data = {"version":1,"id":"resize-reference","steps":steps,"cursor":len(steps)-1}
    encoded = json.dumps(data,ensure_ascii=False)
    template = re.sub(r'(<script id="skitseData" type="application/json">).*?(</script>)', r'\1\2',
                      (FIXTURES/"skitsebraet"/"drawing-v1.html").read_text(),count=1,flags=re.S)
    old_html = template.replace('<script id="skitseData" type="application/json"></script>',
        '<script id="skitseData" type="application/json">'+encoded+'</script>')
    context = view(browser)
    old = context.new_page()
    old.route(base+"/resize.html",lambda route:route.fulfill(body=old_html,content_type="text/html; charset=utf-8"))
    open_board(old,base+"/resize.html")
    frame(old)
    reference = digest_canvas(old,BOARD)
    page = context.new_page()
    url = base+"/app-flow/"
    open_board(page,url)
    import_file(page,"resize.json",encoded.encode())
    page.wait_for_url(url+"?skitse=resize-reference")
    ready(page)
    frame(page)
    assert digest_canvas(page,BOARD) == reference
    context.close()
    record("F2-06","PASS","Legacy A3→A4 liggende→A3 matchede originalens rasterflytning og pixelmasker byte for byte.")

def main():
    server = ThreadingHTTPServer(("127.0.0.1",0),partial(LocalHandler,directory=str(ROOT)))
    url = f"http://127.0.0.1:{server.server_port}"
    with server, TemporaryDirectory(prefix="scaffboard-phase2-") as directory, sync_playwright() as pw:
        Thread(target=server.serve_forever,daemon=True).start()
        browser = pw.chromium.launch(executable_path=CHROMIUM)
        version = browser.version
        scratch = Path(directory)
        checks = ((migration,()),(edit_and_reopen,(scratch,)),(imports,()),
            (concurrent_storage,(scratch,)),(geometry_and_offline,()),(legacy_resize,()))
        if set(sys.argv[1:]) - {fn.__name__ for fn, _ in checks}:
            raise SystemExit("Ukendt delprøve")
        for check,args in checks:
            if len(sys.argv)>1 and check.__name__ not in sys.argv[1:]:
                continue
            try:
                check(browser,url,*args)
            except Exception as error:
                traceback.print_exc()
                record(check.__name__,"TESTFEJL",str(error))
            finally:
                for ctx in browser.contexts:
                    ctx.close()
        browser.close()
        server.shutdown()

    if any(entry["status"]=="TESTFEJL" for entry in RESULTS):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
