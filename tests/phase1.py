"""Regression checks for the SkitseBræt phase 1 working copy."""
from functools import partial
from pathlib import Path
from threading import Event, Thread
from tempfile import TemporaryDirectory
import json
import sys
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright
from baseline import (
    ROOT, FIXTURES, WIDTHS, RESULTS, LocalHandler, ThreadingHTTPServer,
    TRACE_CANVAS, change_paper, click, digest_canvas, draft, draw, open_board,
    open_portable, record, save_json, saved_download, seed, tool,
)


BOARD = "#viewportCanvas"
SHELL = "skitsebraet-shell-3"


def with_viewport(browser, width=900, height=900, touch=False):
    return browser.new_context(
        viewport={"width":width,"height":height}, has_touch=touch,
        is_mobile=touch, device_scale_factor=2 if touch else 1,
        reduced_motion="reduce", service_workers="block",
    )


def frame(page):
    page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")


def compare_legacy(browser, url, scratch):
    legacy = FIXTURES/"skitsebraet"/"drawing-v1.html"
    raw = seed(legacy, "skitseData")
    backup = json.loads((FIXTURES/"skitsebraet"/"indexeddb-v1.json").read_text())
    context = with_viewport(browser)
    old = context.new_page()
    old_url = url + "/fixtures/skitsebraet/drawing-v1.html"
    open_board(old, old_url)
    frame(old)
    original_canvas = digest_canvas(old, BOARD)
    ctx = with_viewport(browser)
    page = ctx.new_page()
    app_url = url + "/app/"
    open_board(page, app_url)
    page.evaluate("""async backup => {
      const db = await new Promise((ok,fail) => {
        const req = indexedDB.open('SkitseBraet-v3:' + location.pathname,1);
        req.onsuccess = () => ok(req.result);
        req.onerror = () => fail(req.error);
      });
      const transaction = db.transaction(['meta','steps'],'readwrite');
      backup.keys.forEach((key,i) => transaction.objectStore('steps').put(backup.steps[i],key));
      transaction.objectStore('meta').put(backup.meta,'draft');
      localStorage.setItem('skitsebraet.prefs.v1', JSON.stringify(backup.preferences));
      await new Promise((ok,fail) => {
        transaction.oncomplete = ok; transaction.onabort=()=>fail(transaction.error);
      });
      db.close();
    }""",backup)
    page.reload()
    expect(page.locator("body")).not_to_have_attribute("inert","")
    frame(page)
    loaded = draft(page)
    assert {key:value for key,value in loaded.items() if key != "database"} == {
        key:value for key,value in backup.items() if key != "database"
    }
    assert digest_canvas(page, BOARD) == original_canvas
    click(page,"#redoBtn")
    draft(page,8)
    click(page,"#undoBtn")
    assert draft(page,7)["steps"] == backup["steps"]
    frame(page)
    assert digest_canvas(page, BOARD) == original_canvas
    click(page,"#saveBtn")
    port = scratch/"legacy-reeexport.html"
    saved_download(page,"#exportEditable",port)
    assert seed(port,"skitseData")["steps"] == raw["steps"]
    offline = browser.new_context(offline=True,viewport={"width":900,"height":900})
    opened, requests, method = open_portable(offline,port,"F1-01-fil")
    expect(opened.locator("body")).not_to_have_attribute("inert","")
    frame(opened)
    assert not requests and opened.locator("[data-pwa]").count() == 0
    assert digest_canvas(opened, BOARD) == original_canvas
    for context in (context,ctx,offline):
        context.close()
    record("F1-01","PASS",f"Legacy canvas byte-identisk. IDB v1-trin, nøgler, cursor, revision og præferencer læst uændret. Gendan, Fortryd og portabel v1-reeksport bestod ({method}).")


def pin_scale(browser, url):
    ctx = with_viewport(browser)
    ctx.add_init_script(f"({TRACE_CANVAS})()")
    page = ctx.new_page()
    open_board(page,url+"/app/")
    change_paper(page,template="white")
    tool(page,"scaffold",'[data-scaf="dimension"]')
    click(page,"#snapBtn")
    click(page,"#snapChip")
    click(page,'[data-snapstep="p10"]')
    click(page,"#closeDrawerBtn")
    # At A3 fit: paper starts at x≈185.5, y=76, zoom≈0.44524. Snap resolves exactly.
    draw(page,(292,290),(364,290))
    size = draft(page,1)["steps"][-1]
    assert size["kind"] == "scaffold" and size["scaffoldTool"] == "dimension"
    assert size["scaleDenom"] == 50 and size["end"]["x"]-size["start"]["x"] == 160, size
    page.wait_for_function("Object.values(baselineTrace.text).some(labels => labels.includes('2,00 m'))")
    change_paper(page,scale=100)
    tool(page,"scaffold")
    page.locator("#customDimInput").fill("Eget mål · æøå")
    draw(page,(292,350),(364,350))
    latest = draft(page,3)
    assert latest["steps"][-1]["scaleDenom"] == 100
    assert latest["steps"][-1]["scaffoldOpts"]["customDimText"] == "Eget mål · æøå"
    page.reload()
    expect(page.locator("body")).not_to_have_attribute("inert","")
    page.wait_for_function("""Object.values(baselineTrace.text).some(labels =>
        labels.includes('2,00 m') && labels.includes('Eget mål · æøå'))""")
    assert draft(page) == latest
    ctx.close()
    record("F1-02","PASS","160 verdens-px ved 1:50 viste 2,00 m. Ny mållinje pinning 1:100 og egen dansk tekst blev gemt og genlæst sammen med 1:50-målet.")


TRACE_2D = """(() => {
  const trace = window.loupeTrace = { screenCopies:0, strokes:[], arcs:[], labels:[] };
  const ctx = CanvasRenderingContext2D.prototype;
  const methods = {
    drawImage(source) {
      if (source.id === 'viewportCanvas') trace.screenCopies++;
    },
    stroke() { trace.strokes.push([this.canvas.id, this.getTransform().a, this.globalCompositeOperation]); },
    arc(x,y,r) {
      if (this.canvas.id === 'viewportCanvas' && r >= 16) trace.arcs.push([x,y,r]);
    },
    fillText(label) {
      if (this.canvas.id === 'viewportCanvas') trace.labels.push([label,this.getTransform().a]);
    }
  };
  for (const [name, record] of Object.entries(methods)) {
    const original = ctx[name];
    ctx[name] = function(...args) { record.apply(this,args); return original.apply(this,args); };
  }
})()"""


def responsive(browser, url):
    for width in WIDTHS:
        ctx = with_viewport(browser,width,720,touch=True)
        page = ctx.new_page()
        open_board(page,url+"/app/")
        tool(page,"shapes",'[data-shape="line"]')
        click(page,"#snapBtn")
        layouts = ((width,720),(720,width),(width,360),(width,310))
        for w,h in layouts:
            page.set_viewport_size({"width":w,"height":h})
            frame(page)
            layout = page.evaluate("""() => {
              const rect = id => document.getElementById(id).getBoundingClientRect();
              const chip = rect('snapChip');
              return {chipWidth:chip.width,chipHeight:chip.height,
                inBounds: chip.left>=0 && chip.right<=innerWidth && chip.top>=0,
                overlap:['zoomBar','bottomBar'].some(id=>{
                  const r=rect(id);
                  return chip.left<r.right && chip.right>r.left && chip.top<r.bottom && chip.bottom>r.top;
                })};
            }""")
            assert layout["inBounds"] and not layout["overlap"] and layout["chipHeight"] >= 44, (w,h,layout)
        ctx.close()
    record("F1-03","PASS","Ingen overlap eller afskåret chip i 16 viewportprøver. 320, 360, 390 og 430 CSS-px stående, de tilsvarende liggende og to lave højder.")

    ctx = with_viewport(browser,390,620,touch=True)
    page = ctx.new_page()
    # Read the screen position of the outline stroked by renderScene.
    page.add_init_script("""(() => {
      const method = CanvasRenderingContext2D.prototype.strokeRect;
      CanvasRenderingContext2D.prototype.strokeRect = function(...args) {
        if(this.canvas.id === 'viewportCanvas') {
          const t = this.getTransform();
          window.boardCamera={zoom:t.a/2,x:t.e/2,y:t.f/2};
        }
        return method.apply(this,args);
      };
    })()""")
    open_board(page,url+"/app/")
    click(page,"#zoomResetBtn")
    frame(page)
    initial = page.evaluate("boardCamera")
    click(page,"#paperBtn")
    page.locator("#projTitleInput").focus()
    page.set_viewport_size({"width":390,"height":310})
    frame(page)
    focused = page.evaluate("boardCamera")
    assert focused["zoom"] == initial["zoom"] and focused["x"] == initial["x"], (initial,focused)
    assert abs((310/2-focused["y"])-(620/2-initial["y"])) < .5, (initial,focused)
    page.set_viewport_size({"width":390,"height":620})
    frame(page)
    assert page.evaluate("boardCamera") == initial
    click(page,"#closePaperModal")
    page.set_viewport_size({"width":620,"height":390})
    frame(page)
    assert page.evaluate("boardCamera.zoom") != initial["zoom"]
    ctx.close()
    record("F1-04","PASS","Projektnavn i fokus ved 620→310→620 px: identisk zoom og verdenspunkt under visuelt centrum. Layoutrotation refittede igen.")


def vector_loupe(browser, url):
    ctx = with_viewport(browser,390,720,touch=True)
    ctx.add_init_script(TRACE_2D)
    page = ctx.new_page()
    open_board(page,url+"/app/")
    change_paper(page,template="white")
    tool(page,"scaffold",'[data-scaf="dimension"]')
    page.locator("#customDimInput").fill("Fast tegningsmål")
    click(page,"#closeDrawerBtn")
    draw(page,(105,250),(210,250))
    assert draft(page,1)["steps"][-1]["kind"] == "scaffold"
    tool(page,"eraser")
    click(page,"#closeDrawerBtn")
    draw(page,(150,240),(150,262))
    assert draft(page,2)["steps"][-1]["kind"] == "eraser"
    tool(page,"shapes",'[data-shape="line"]')
    click(page,"#zoomInBtn")
    click(page,"#zoomInBtn")
    click(page,"#snapBtn")
    click(page,"#hideUiBtn")
    session = ctx.new_cdp_session(page)
    for x,y in ((18,30),(372,96),(18,701),(372,701)):
        page.evaluate("() => {loupeTrace.strokes.length=0;loupeTrace.arcs.length=0;loupeTrace.labels.length=0;}")
        session.send("Input.dispatchTouchEvent",{"type":"touchStart","touchPoints":[{"x":x,"y":y,"id":1}]})
        session.send("Input.dispatchTouchEvent",{"type":"touchMove","touchPoints":[{"x":x+6,"y":y+6,"id":1}]})
        frame(page)
        data = page.evaluate("loupeTrace")
        assert data["screenCopies"] == 0 and data["arcs"], (x,y,data)
        lens_x,lens_y,radius = data["arcs"][-1]
        assert radius == 54 and radius < lens_x < 390-radius and radius < lens_y < 720-radius
        paper_zoom = next(scale for canvas,scale,_ in data["strokes"] if canvas == "viewportCanvas" and scale < 2)
        loupe_ops = [op for canvas,scale,op in data["strokes"] if not canvas and abs(scale - 2.6*paper_zoom) < 1e-6]
        assert "source-over" in loupe_ops and "destination-out" in loupe_ops, data["strokes"]
        assert not any(abs(scale - 2.6*paper_zoom) < 1e-6 for label,scale in data["labels"])
        session.send("Input.dispatchTouchEvent",{"type":"touchCancel","touchPoints":[]})
        frame(page)
        assert draft(page)["meta"]["cursor"] == 2
    zoom_before = page.locator("#zoomResetBtn").text_content()
    for event, xs in (("touchStart",[165]),("touchStart",[165,225]),("touchMove",[130,260]),("touchEnd",[])):
        session.send("Input.dispatchTouchEvent",{"type":event,"touchPoints":[
            {"x":x,"y":340,"id":i+1} for i,x in enumerate(xs)
        ]})
    frame(page)
    assert page.locator("#zoomResetBtn").text_content() != zoom_before and draft(page)["meta"]["cursor"] == 2
    ctx.close()
    record("F1-05","PASS","Lup ved fire kanter. Geometri og legacy-udviskning tegnet ved 2,6× zoom. Ingen viewport-rasterkopi eller måltekst i luppen. TouchCancel og pinch bevarede cursor.")


class ReleaseHandler(LocalHandler):
    def do_GET(self):
        path = urlparse(self.path).path
        prefix = next((p for p in ("/upgrade/","/gesture/") if path.startswith(p)),None)
        if prefix:
            release = "app" if prefix == "/gesture/" else self.server.release
            self.server.requests.append((release,path))
            relative = path.removeprefix(prefix)
            if relative == "icon-512-maskable.png" and release == "app":
                if self.server.bad_install:
                    self.send_response(200)
                    self.send_header("Content-Type","text/html")
                    self.end_headers()
                    self.wfile.write(b"<html>Log ind</html>")
                    return
                self.server.asset_gate.wait(timeout=12)
            folder = "/app/" if release == "app" else "/baseline/SkitseBraet/"
            self.path = self.path.replace(prefix,folder,1)
        super().do_GET()


def pwa_update(browser, server, url):
    ctx = browser.new_context(viewport={"width":900,"height":900})
    ctx.add_init_script("""(() => {
      const n = Number(sessionStorage.getItem('test.navigations') || '0');
      sessionStorage.setItem('test.navigations',String(n+1));
    })()""")
    page = ctx.new_page()
    app_url = url+"/upgrade/"
    open_board(page,app_url)
    page.wait_for_function("navigator.serviceWorker.controller !== null")
    page.evaluate("caches.open('another-app')")
    draw(page,(245,250),(350,250))
    original = draft(page,0)
    server.release = "app"
    server.bad_install = True
    install_state = page.evaluate("""async () => {
      const reg = await navigator.serviceWorker.ready;
      const settled = new Promise((resolve,reject) => {
        setTimeout(() => reject(Error('Intet updatefound')),16000);
        reg.addEventListener('updatefound', () => {
          const worker = reg.installing;
          worker.addEventListener('statechange', () => {
            if (['redundant','activated'].includes(worker.state)) resolve(worker.state);
          });
        },{once:true});
      });
      await reg.update();
      return settled;
    }""")
    assert install_state == "redundant", install_state
    assert set(page.evaluate("caches.keys()")) == {"another-app","skitsebraet-shell-2"}
    assert draft(page) == original
    ctx.set_offline(True)
    old = ctx.new_page()
    open_board(old,app_url)
    assert old.locator('meta[name="skitsebraet-shell"]').count() == 0
    assert draft(old) == original
    old.close()
    ctx.set_offline(False)
    record("F1-06","PASS","Shell-3 afviste en HTML-loginside i stedet for et ikon. Shell-2, fremmed cache og gemt IndexedDB-kladde blev bevaret.")

    server.bad_install = False
    page.reload()
    expect(page.locator("body")).not_to_have_attribute("inert","")
    assert page.locator('meta[name="skitsebraet-shell"]').get_attribute("content") == SHELL
    tool(page,"scaffold",'[data-scaf="dimension"]')
    page.locator("#customDimInput").fill("Mål afventede opdatering")
    click(page,"#closeDrawerBtn")
    n = int(page.evaluate("sessionStorage.getItem('test.navigations')"))
    # Request a fresh install attempt while the server holds one precache asset.
    page.evaluate("""async () => {
      const reg=await navigator.serviceWorker.ready;
      reg.update().catch(()=>{});
    }""")
    server.asset_gate.set()
    page.wait_for_function("async () => (await caches.keys()).includes('skitsebraet-shell-3') && !(await caches.keys()).includes('skitsebraet-shell-2')")
    page.wait_for_timeout(600)
    assert int(page.evaluate("sessionStorage.getItem('test.navigations')")) == n
    assert not page.evaluate("skitsebraetCanReload()")
    draw(page,(240,300),(360,300))
    page.wait_for_function("() => Number(sessionStorage.getItem('test.navigations')) > " + str(n))
    expect(page.locator("body")).not_to_have_attribute("inert","")
    assert int(page.evaluate("sessionStorage.getItem('test.navigations')")) == n+1
    assert page.evaluate("sessionStorage.getItem('skitsebraet.reloaded.skitsebraet-shell-3')") == "1"
    next_draft = draft(page)
    assert next_draft["meta"]["cursor"] == 1 and next_draft["steps"][0] == original["steps"][0]
    assert next_draft["steps"][1]["scaffoldOpts"]["customDimText"] == "Mål afventede opdatering"
    assert set(page.evaluate("caches.keys()")) == {"another-app",SHELL}
    record("F1-07","PASS","Shell-2→shell-3. Aktivering afventede ikke fanens lukning. Reload ventede på gemt måltekst og skete én gang. Begge tegnetrin blev bevaret.")

    page.close()
    ctx.set_offline(True)
    cold = ctx.new_page()
    open_board(cold,app_url)
    names = cold.evaluate("""async () => {
      const root = new URL(location.href);
      const cache = await caches.open('skitsebraet-shell-3');
      return Promise.all((await cache.keys()).map(async key => {
        const u=new URL(key.url);
        const res=await fetch(key.url,{cache:'no-store'});
        return [u.pathname.slice(root.pathname.length) + u.search,res.ok];
      }));
    }""")
    assert sorted(names) == sorted([[path,True] for path in (
        "", "install.js?v=2", "manifest.webmanifest","icon-192.png","icon-512.png","icon-512-maskable.png"
    )]), names
    assert draft(cold) == next_draft
    ctx.close()
    record("F1-08","PASS","Kold offline start genåbnede kladden. Alle seks shell-ressourcer kom fra CacheStorage med netværket slået fra.")



def pwa_active_gesture(browser, server, url):
    server.asset_gate.clear()
    ctx = browser.new_context(viewport={"width":900,"height":900})
    page = ctx.new_page()
    nav = []
    page.on("framenavigated",lambda f:nav.append(f.url) if f == page.main_frame else None)
    open_board(page,url+"/gesture/")
    page.mouse.move(245,250)
    page.mouse.down()
    page.mouse.move(350,255,steps=6)
    assert not page.evaluate("skitsebraetCanReload()")
    server.asset_gate.set()
    page.wait_for_function("navigator.serviceWorker.controller !== null")
    page.wait_for_timeout(600)
    assert len(nav) == 1 and draft(page)["meta"] is None
    page.mouse.up()
    page.wait_for_function("sessionStorage.getItem('skitsebraet.reloaded.skitsebraet-shell-3') === '1'")
    expect(page.locator("body")).not_to_have_attribute("inert","")
    page.wait_for_timeout(300)
    assert len(nav) == 2 and draft(page)["meta"]["cursor"] == 0
    ctx.close()
    record("F1-09","PASS","Første shell-3-aktivering under et rent pennestrøg. Reload ventede til pointerup og gemt transaktion. Én reload og ét tegnetrin.")

def main():
    server = ThreadingHTTPServer(("127.0.0.1",0),partial(ReleaseHandler,directory=str(ROOT)))
    server.release, server.bad_install, server.asset_gate = "baseline",False,Event()
    server.requests = []
    url = f"http://127.0.0.1:{server.server_port}"
    with server, TemporaryDirectory(prefix="skitsebraet-phase1-") as scratch, sync_playwright() as pw:
        Thread(target=server.serve_forever,daemon=True).start()
        browser = pw.chromium.launch(executable_path="/usr/bin/chromium",headless=True,args=["--no-sandbox"])
        version = browser.version
        checks = (
            (compare_legacy,(browser,url,Path(scratch))),(pin_scale,(browser,url)),
            (responsive,(browser,url)),(vector_loupe,(browser,url)),
            (pwa_update,(browser,server,url)), (pwa_active_gesture,(browser,server,url)),
        )
        try:
            for check,args in checks:
                if len(sys.argv) > 1 and check.__name__ not in sys.argv[1:]:
                    continue
                try:
                    check(*args)
                except Exception as error:
                    import traceback
                    traceback.print_exc()
                    if check is pwa_update:
                        print(server.requests, flush=True)
                    record(check.__name__,"TESTFEJL",str(error))
                finally:
                    for context in browser.contexts:
                        context.close()
        finally:
            server.asset_gate.set()
            browser.close()
            server.shutdown()
    file = "phase1-run.json" if len(sys.argv) == 1 else "phase1-partial.json"
    save_json(ROOT/"tests"/file,{"chromium":version,"headless":True,"tests":RESULTS})
    if any(entry["status"] == "TESTFEJL" for entry in RESULTS):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
