"""Reproduce the phase 0 fixtures and checks using unmodified local copies."""
import argparse
from functools import partial
from hashlib import sha256
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import struct
from threading import Thread
import traceback
from urllib.parse import urlparse

from playwright.sync_api import Error, expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "baseline"
FIXTURES = ROOT / "fixtures"
RESULTS = []
WIDTHS = (320, 360, 390, 430)

TRACE_CANVAS = """() => {
  const traces = window.baselineTrace = {text: {}, copies: []};
  const proto = CanvasRenderingContext2D.prototype;
  const fillText = proto.fillText;
  const resets = proto.clearRect;
  const drawImage = proto.drawImage;
  proto.clearRect = function(...args) {
    if (!this.canvas.id && args[0] === 0 && args[1] === 0)
      delete traces.text[this.canvas.__label];
    return resets.apply(this, args);
  };
  let n = 0;
  proto.fillText = function(label, ...args) {
    if (!this.canvas.__label) this.canvas.__label = this.canvas.id || 'canvas' + ++n;
    const entries = traces.text[this.canvas.__label] ||= [];
    entries.push(String(label));
    if(entries.length > 300) entries.shift();
    return fillText.call(this, label, ...args);
  };
  proto.drawImage = function(source, ...args) {
    if (source.id === 'viewportCanvas' && this.canvas === source)
      traces.copies.push(args);
    return drawImage.call(this, source, ...args);
  };
}"""

READ_IDB = """async key => {
  const names = await indexedDB.databases();
  const entry = names.find(({name}) => key ? name === key : name.startsWith('SkitseBraet-v3:'));
  if (!entry) return null;
  const db = await new Promise((ok, fail) => {
    const req = indexedDB.open(entry.name);
    req.onsuccess = () => ok(req.result);
    req.onerror = () => fail(req.error);
  });
  const result = await new Promise((ok, fail) => {
    const tx = db.transaction(['meta', 'steps']);
    const meta = tx.objectStore('meta').get('draft');
    const steps = tx.objectStore('steps').getAll();
    const keys = tx.objectStore('steps').getAllKeys();
    tx.oncomplete = () => ok({database: db.name, version: db.version,
      meta: meta.result ?? null, keys: keys.result, steps: steps.result,
      preferences: JSON.parse(localStorage.getItem('skitsebraet.prefs.v1'))});
    tx.onabort = () => fail(tx.error);
  });
  db.close();
  return result;
}"""

STORAGE = """() => Object.fromEntries(Object.keys(localStorage)
  .filter(key => key.startsWith('stilladsskitse.')).sort()
  .map(key => [key, localStorage.getItem(key)]))"""


class LocalHandler(SimpleHTTPRequestHandler):
    def end_headers(self):
        # Isolate Service Worker CacheStorage from Chromium's HTTP disk/memory cache.
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *_):
        pass


def record(test, status, detail):
    RESULTS.append(dict(test=test, status=status, detail=detail))
    print(f"{status:13} {test} — {detail}", flush=True)


def save_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def click(page, selector):
    page.locator(selector).click(timeout=4000)


def saved_download(page, selector, dest):
    with page.expect_download(timeout=6000) as opened:
        click(page, selector)
    opened.value.save_as(dest)
    return dest.read_bytes()


def seed(path, element_id):
    src = path.read_text(encoding="utf-8")
    return json.loads(re.search(fr'<script[^>]+id="{element_id}"[^>]*>(.*?)</script>', src, re.S)[1])


def draft(page, cursor=None):
    if cursor is not None:
        expect(page.locator("#draftStatus")).to_have_text("Gemt på enheden", timeout=3500)
    data = page.evaluate(READ_IDB)
    if cursor is not None:
        assert data["meta"]["cursor"] == cursor, data["meta"]
    return data


def open_board(page, url):
    page.goto(url)
    expect(page.locator("body")).not_to_have_attribute("inert", "")


def draw(page, start, end):
    page.mouse.move(*start)
    page.mouse.down()
    page.mouse.move(*end, steps=8)
    page.mouse.up()


def tool(page, tab, choice=None):
    click(page, f'[data-tab="{tab}"]')
    if choice:
        click(page, choice)


def change_paper(page, scale=None, template=None, title=None, blank=False):
    click(page, "#paperBtn")
    if scale:
        click(page, f'[data-scale="{scale}"]')
    if template:
        click(page, f'[data-tpl="{template}"]')
    if title:
        page.locator("#projTitleInput").fill(title)
    click(page, "#applyPaperNewBtn" if blank else "#applyPaperKeepBtn")
    if page.locator("#confirmClearBtn").is_visible():
        click(page, "#confirmClearBtn")


def export_board(page, name, selector="#exportEditable"):
    click(page, "#saveBtn")
    return saved_download(page, selector, FIXTURES / "skitsebraet" / name)


def digest_canvas(page, selector):
    bitmap = page.locator(selector).evaluate("c => c.toDataURL()")
    return sha256(bitmap.encode()).hexdigest()[:16]


def open_portable(context, path, report_id):
    page = context.new_page()
    remote = []
    fallback_url = "https://portable.invalid/" + path.name
    page.on("request", lambda req: remote.append(req.url) if req.url.startswith(("http:", "https:"))
            and req.url != fallback_url else None)
    try:
        page.goto(path.as_uri())
        mode = "file://"
    except Error as error:
        if "ERR_BLOCKED_BY_ADMINISTRATOR" not in str(error):
            raise
        record(report_id, "BLOKERET", "Cloud Chromium blokerer file://. Fallback leverer alene HTML-filen via Playwright-route i offline kontekst.")
        context.route(fallback_url, lambda route: route.fulfill(path=path,content_type="text/html; charset=utf-8"))
        page.goto(fallback_url)
        mode = "offline isoleret HTML-route"
    return page, remote, mode


def skitse_mouse(browser, base):
    context = browser.new_context(viewport={"width": 900, "height": 900})
    context.add_init_script(f"({TRACE_CANVAS})()")
    page = context.new_page()
    open_board(page, base + "/SkitseBraet/")
    change_paper(page, template="white", title="Fase 0 · Mål æøå")
    draft(page, 0)
    tool(page, "scaffold", '[data-scaf="dimension"]')
    # A3 at fit: 748 css px high / 1680 world px. 160 world px ~= 71.24 css px.
    draw(page, (250, 230), (321, 230))
    first = draft(page, 1)
    first_trace = page.evaluate("baselineTrace.text")
    assert any("1,99 m" in values for values in first_trace.values()), first_trace
    assert "scaleDenom" not in first["steps"][1]
    tool(page, "scaffold")
    page.locator("#customDimInput").fill("Fast mål · æøå")
    draw(page, (250, 285), (321, 285))
    draft(page, 2)
    change_paper(page, scale=100)
    same_session = page.evaluate("baselineTrace.text")
    assert any("1,99 m" in values for values in same_session.values())
    page.reload()
    expect(page.locator("body")).not_to_have_attribute("inert", "")
    replay = page.evaluate("baselineTrace.text")
    assert any("1,99 m" in values and "Fast mål · æøå" in values for values in replay.values()), replay
    assert "1:100" in page.locator("#paperBadgeLabel").inner_text()
    record("SB-01", "PASS", "1:50-mållinje på 159,47 verdens-px vises som 1,99 m før/efter 1:100 og genindlæsning. Egen måltekst overlever. Legacy-trinnet har intet scaleDenom.")
    tool(page, "shapes", '[data-shape="line"]')
    draw(page, (245, 360), (410, 360))
    draw(page, (250, 410), (310, 410))
    draft(page, 5)
    before_mask = digest_canvas(page, "#viewportCanvas")
    tool(page, "eraser")
    click(page, "#closeDrawerBtn")
    draw(page, (305, 345), (305, 375))
    draw(page, (245, 410), (315, 410))
    masked = draft(page, 7)
    assert [s["kind"] for s in masked["steps"]][-2:] == ["eraser", "eraser"]
    page.wait_for_timeout(120)
    mask_digest = digest_canvas(page, "#viewportCanvas")
    assert before_mask != mask_digest
    # Pixel checks on white paper use evenly placed probes, independent of bitmap hash.
    pixels = page.evaluate("""() => {
      const c = document.querySelector('#viewportCanvas').getContext('2d');
      return [[270,360],[305,360],[250,410]].map(([x,y]) =>
        Array.from(c.getImageData(x,y,1,1).data));
    }""")
    assert pixels[0][0] < 235 and pixels[1] == pixels[2] == [255, 255, 255, 255], pixels
    export_board(page, "drawing-v1.html")
    portable = seed(FIXTURES / "skitsebraet" / "drawing-v1.html", "skitseData")
    assert portable["version"] == 1 and portable["cursor"] == 7 and portable["steps"] == masked["steps"]
    png = export_board(page, "drawing.png", "#exportPng")
    assert png[:8] == b"\x89PNG\r\n\x1a\n" and struct.unpack(">II", png[16:24]) == (1839, 2600)
    change_paper(page, scale=50, blank=True)
    draft(page, 8)
    click(page, "#undoBtn")
    click(page, "#snapBtn")
    backup = draft(page, 7)
    assert backup["steps"][-1]["kind"] == "paper" and backup["steps"][-1]["blank"]
    assert backup["preferences"]["snapToGrid"] is True
    page.close()
    page = context.new_page()
    open_board(page, base + "/SkitseBraet/")
    assert draft(page) == backup
    assert page.locator("#redoBtn").is_enabled()
    page.wait_for_timeout(120)
    assert digest_canvas(page, "#viewportCanvas") == mask_digest
    save_json(FIXTURES / "skitsebraet" / "indexeddb-v1.json", backup)
    click(page, "#redoBtn")
    draft(page, 8)
    export_board(page, "blank-after-reset-v1.html")
    blank = seed(FIXTURES / "skitsebraet" / "blank-after-reset-v1.html", "skitseData")
    assert blank["cursor"] == 0 and blank["steps"] == [backup["steps"][-1]]
    click(page, "#undoBtn")
    draft(page, 7)
    draw(page, (240, 475), (330, 475))
    branch = draft(page, 8)
    assert branch["steps"][-1]["kind"] == "brush" and page.locator("#redoBtn").is_disabled()
    record("SB-02", "PASS", f"Delvist/helt pixelvisket streg {pixels}. Identiske canvas-pixels efter genåbning, Gendan til blankt ark og ny gren afkorter Gendan.")
    record("SB-03", "PASS", "Original eksport gav v1-HTML med 8 aktive trin, blank kopi med 1 papirtrin og PNG 1839 × 2600.")
    context.close()

    offline = browser.new_context(offline=True, viewport={"width": 900, "height": 900})
    file = FIXTURES / "skitsebraet" / "drawing-v1.html"
    page, outbound, mode = open_portable(offline, file, "SB-04-fil")
    expect(page.locator("body")).not_to_have_attribute("inert", "")
    assert draft(page)["steps"] == portable["steps"]
    assert page.locator("[data-pwa]").count() == 0
    page.wait_for_timeout(120)
    assert digest_canvas(page, "#viewportCanvas") == mask_digest
    assert not outbound
    record("SB-04", "PASS", f"Original v1-HTML ({mode}) åbnede i frisk offline profil med samme canvas, 0 PWA-elementer og 0 yderligere HTTP(S)-requests.")
    offline.close()


def skitse_touch(browser, base):
    for width in WIDTHS:
        context = browser.new_context(
            is_mobile=True, has_touch=True, viewport={"width": width, "height": 720},
            device_scale_factor=2, reduced_motion="reduce")
        context.add_init_script(f"({TRACE_CANVAS})()")
        page = context.new_page()
        open_board(page, base + "/SkitseBraet/")
        tool(page, "shapes", '[data-shape="line"]')
        click(page, "#snapBtn")
        touch = context.new_cdp_session(page)
        x = width / 2
        def dispatch(kind, *points):
            touch.send("Input.dispatchTouchEvent", {"type":kind, "touchPoints":[
                {"x":px,"y":py,"id":i+1} for i,(px,py) in enumerate(points)
            ]})
        dispatch("touchStart", (x-35,260))
        dispatch("touchMove", (x+50,280))
        page.wait_for_function("baselineTrace.copies.length > 0", timeout=3000)
        dispatch("touchEnd")
        one = draft(page, 0)
        assert one["steps"][0]["shape"] == "line"
        if width == 320:
            record("SB-05", "REPRODUCERET", "Touch-lup kopierer viewportCanvas til sig selv med 2,6×. Canvas-spor målte kilderektangel og destination under simuleret CDP-berøring.")
        zoom_before = page.locator("#zoomResetBtn").inner_text()
        dispatch("touchStart", (x-22,310))
        dispatch("touchStart", (x-22,310),(x+22,310))
        dispatch("touchMove", (x-60,310),(x+60,310))
        dispatch("touchEnd")
        assert page.locator("#zoomResetBtn").inner_text() != zoom_before and draft(page)["steps"] == one["steps"]
        click(page, "#lockViewBtn")
        zoom_locked = page.locator("#zoomResetBtn").inner_text()
        dispatch("touchStart", (x-22,310),(x+22,310))
        dispatch("touchMove", (x-60,310),(x+60,310))
        dispatch("touchEnd")
        assert page.locator("#zoomResetBtn").inner_text() == zoom_locked and draft(page)["steps"] == one["steps"]
        click(page, "#lockViewBtn")
        dispatch("touchStart", (x-20,330))
        dispatch("touchMove", (x+20,348))
        dispatch("touchCancel")
        assert draft(page)["steps"] == one["steps"]
        for orientation, size in (("stående", (width,720)),("liggende",(720,width))):
            page.set_viewport_size({"width":size[0],"height":size[1]})
            page.wait_for_timeout(180)
            data = page.evaluate("""() => {
              const rect = id => document.getElementById(id).getBoundingClientRect().toJSON();
              const a=rect('snapChip'), b=rect('zoomBar'), c=rect('bottomBar');
              return {chip:Math.round(a.width),overlap:[b,c].some(r=>a.x<r.right&&a.right>r.x&&a.y<r.bottom&&a.bottom>r.y),
                      viewport:[innerWidth,innerHeight],lowerGap: Math.round(c.top-a.bottom)};
            }""")
            record(f"SB-06-{width}-{orientation}", "REPRODUCERET" if data["overlap"] else "PASS", str(data))
        if width == 320:
            page.set_viewport_size({"width":320,"height":360})
            page.wait_for_timeout(180)
            layout = page.evaluate("""() => {
              const chip = document.querySelector('#snapChip').getBoundingClientRect();
              const zoom = document.querySelector('#zoomBar').getBoundingClientRect();
              return {chipRight:chip.right,zoomLeft:zoom.left,
                      overlap:chip.right>zoom.left&&chip.bottom>zoom.top&&chip.top<zoom.bottom};
            }""")
            page.screenshot(path=FIXTURES/"skitsebraet"/"layout-320x360.png",scale="css")
            record("SB-06-320-lav", "REPRODUCERET" if layout["overlap"] else "PASS", f"320 × 360 CSS-px under snap: {layout}")
        if width == 390:
            page.set_viewport_size({"width":390,"height":620})
            page.wait_for_timeout(180)
            click(page, "#zoomResetBtn")
            click(page, "#paperBtn")
            old = page.locator("#zoomResetBtn").inner_text()
            page.locator("#projTitleInput").focus()
            assert page.locator("#projTitleInput").evaluate("e => e === document.activeElement")
            page.set_viewport_size({"width":390,"height":310})
            page.wait_for_timeout(250)
            new = page.locator("#zoomResetBtn").inner_text()
            assert old != new
            record("SB-07", "REPRODUCERET", f"Ved fokus i projektnavn og simuleret højdereduktion 620→310 CSS-px blev fit-zoom ændret fra {old} til {new}.")
        context.close()
    record("SB-08", "PASS", "CDP-touch i alle fire bredder: linje committet én gang, pinch zoomede uden nyt trin, skærmlås stoppede pinch, touchCancel kasserede preview.")


def skitse_shell_and_conflict(browser, base):
    context = browser.new_context(viewport={"width": 900, "height": 900})
    url = base + "/SkitseBraet/"
    first = context.new_page()
    first.add_init_script("""(() => {
      window.installSignals = 0;
      addEventListener('beforeinstallprompt', () => window.installSignals++);
    })()""")
    open_board(first, url)
    first.wait_for_function("navigator.serviceWorker.controller !== null", timeout=6000)
    files = first.evaluate("""async () => {
      const cache = await caches.open('skitsebraet-shell-2');
      return (await cache.keys()).map(req=>new URL(req.url).pathname);
    }""")
    assert files == ["/SkitseBraet/"], files
    second = context.new_page()
    open_board(second, url)
    draw(first, (250,250),(350,250))
    initial = draft(first, 0)
    draw(second, (260,300),(360,300))
    expect(second.locator("#draftStatus")).to_have_text("Ændret i anden fane · hent kopi")
    assert draft(second) == initial
    record("SB-09", "PASS", "Anden fane viste revisionskonflikt. Første fanes kladde og revision var uændrede.")
    count = first.evaluate("installSignals")
    record("SB-10-install", "PASS" if count else "IKKE OBSERVERET", f"Chromium headless leverede {count} beforeinstallprompt-signal(er).")
    first.close()
    second.close()
    context.set_offline(True)
    cold = context.new_page()
    failed = []
    cold.on("requestfailed", lambda req: failed.append(urlparse(req.url).path))
    open_board(cold, url)
    assert draft(cold) == initial
    cold.wait_for_timeout(250)
    probes = cold.evaluate("""async () => Object.fromEntries(await Promise.all(
      ['install.js?v=2','manifest.webmanifest','icon-192.png','icon-512.png','icon-512-maskable.png']
        .map(async path => [path, await fetch(path,{cache:'no-store'}).then(r=>r.ok,()=>false)])
    ))""")
    assert not any(probes.values()), probes
    record("SB-10-offline", "REPRODUCERET", f"Offline rodnavigation åbnede kladden. Kun startsiden i shell-2. Fem direkte offlineforespørgsler fejlede. Browserens ressourcefejl: {sorted(set(failed))}.")
    context.close()


def skitse_mask_snap(browser, base):
    context = browser.new_context(viewport={"width":900,"height":900})
    context.add_init_script(f"({TRACE_CANVAS})()")
    page = context.new_page()
    open_board(page, base + "/SkitseBraet/")
    change_paper(page, template="white")
    tool(page, "shapes", '[data-shape="line"]')
    draw(page, (250,410), (310,410))
    tool(page, "eraser")
    click(page, "#closeDrawerBtn")
    draw(page, (245,410), (315,410))
    draft(page, 2)
    assert page.evaluate("""() => {
      const ctx = document.querySelector('#viewportCanvas').getContext('2d');
      return Array.from(ctx.getImageData(246,405,69,11).data).every(n => n===255);
    }""")
    tool(page, "shapes", '[data-shape="line"]')
    click(page, "#snapBtn")
    page.mouse.move(308,409)
    page.wait_for_function("""() => baselineTrace.text.viewportCanvas?.includes('Endepunkt')""")
    record("SB-11", "REPRODUCERET", "Streg helt hvidt udvisket i det målte udsnit. Hover 2 px fra dens gamle slutpunkt viste Endepunkt.")
    context.close()


def current_project(page):
    return page.evaluate("""() => {
      const id=localStorage.getItem('stilladsskitse.v1.active');
      return JSON.parse(localStorage.getItem('stilladsskitse.v1.project.'+id));
    }""")


def model_summary(page, project):
    return page.evaluate("""p => ({
      summary: SketchModel.summary(p),
      bom: SketchModel.bom(p),
      buildings: (p.buildings || []).map(b => ({id:b.id, vertices: BuildingPlan.vertices(b), issues: BuildingPlan.issues(p, b)})),
      runs: p.runs.map(r => ({id:r.id, name:r.name, start:[r.x,r.z], end:SketchModel.endOf(r),
        angle:r.angle, join:r.join, plan:r.plan, stack:r.stack, bays:r.bays})),
      marks: p.marks
    })""", project)


def file_size_png(data):
    assert data.startswith(b"\x89PNG\r\n\x1a\n")
    return struct.unpack(">II", data[16:24])


def stillads_mouse(browser, base):
    dest = FIXTURES / "stilladsskitse"
    context = browser.new_context(viewport={"width": 1280, "height": 960})
    page = context.new_page()
    net = []
    errors = []
    page.on("request", lambda r: net.append(r.url))
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    url = base + "/StilladsSkitse-v3.html"
    page.goto(url)
    initial = current_project(page)
    assert len(initial["buildings"][0]["sides"]) == 6 and len(initial["runs"]) == 6
    expect(page.locator("#buildState")).to_have_text("Fil · 00b112105119")
    click(page, '[data-act="new"]:visible')
    page.locator('#mainForm input[name=title]').fill("Fase 0 · Hus og hjørne æøå")
    page.locator('#mainForm label:has(input[value=corner])').click()
    page.locator('#mainForm select[name=system]').select_option("modular")
    page.locator("#mainForm button[type=submit]").click()
    corner = current_project(page)
    assert len(corner["runs"]) == 2 and corner["runs"][1]["join"]["turn"] == 90
    click(page, '[data-act="quickHouse"]')
    page.locator('[data-bfield="name"]').fill("Målt hus")
    click(page, '[data-pcmd="shape"][data-value="l"]')
    page.locator('[data-dimfield="w"]').fill("14")
    page.locator('[data-dimfield="d"]').fill("10")
    page.locator("#dialog summary").click()
    page.locator('[data-bfield="notes"]').fill("Facadenote · æ, ø og å")
    click(page, '[data-pcmd="wnext"]')
    page.locator('[data-allside="0"][data-k="h0"]').fill("3,41")
    click(page, '[data-pcmd="addmeasure"]')
    page.locator('[data-midx="0"][data-k="label"]').fill("Kontrolmål ved mur")
    page.locator('[data-midx="0"][data-k="value"]').fill("2,45")
    click(page, '[data-pcmd="wnext"]')
    click(page, '[data-pcmd="wsave"]')
    expect(page.locator("#dialog")).not_to_be_visible()
    built = current_project(page)
    b = built["buildings"][0]
    assert len(b["sides"]) == 6 and b["measures"][0]["value"] == 2.45
    assert b["sides"][0]["h0"] == 3.41 and b["notes"] == "Facadenote · æ, ø og å"
    assert len(built["runs"]) == 8
    # Change one generated bay through the facade editor.
    page.locator('[data-pcmd="facade"]:visible').first.click()
    click(page, '[data-pcmd="editbays"]:visible')
    select = page.locator('[data-bayindex="0"]')
    options = select.locator("option").evaluate_all("els => els.map(e=>e.value)")
    value = select.input_value()
    size = next(float(n) for n in options if float(n)<float(value))
    select.select_option(f"{size:g}")
    click(page, '[data-pcmd="savebays"]')
    edited = current_project(page)
    run = next(r for r in edited["runs"] if r["id"] == edited["selected"])
    assert run["buildingId"] == b["id"] and run["bays"][0]["length"] == size
    assert next(s for s in edited["buildings"][0]["sides"] if s["id"] == run["id"])["manual"][0]["length"] == size
    page.locator("#drawing").focus()
    page.keyboard.press("t")
    box = page.locator("#drawing").bounding_box()
    page.mouse.click(box["x"]+box["width"]*.53,box["y"]+box["height"]*.45)
    page.locator('#mainForm input[name=note]').fill("Mål rettet · æøå")
    click(page, "#mainForm button[type=submit]")
    note = current_project(page)["marks"][0]
    assert note["run"] == run["id"] and note["text"] == "Mål rettet · æøå"
    click(page, '[data-tab="pack"]')
    click(page, '[data-act="editPack"]')
    button = page.locator('[data-adjust]').first
    adj_key = button.get_attribute("data-adjust")
    button.click()
    count = page.locator('#mainForm input[name=qty]')
    changed = int(count.input_value())+3
    count.fill(str(changed))
    click(page, "#mainForm button[type=submit]")
    page.locator('[data-packed]').first.check()
    packed = current_project(page)
    assert packed["adjust"][adj_key] == 3 and packed["packed"][adj_key] == changed
    csv = saved_download(page, '[data-act="csv"]', dest/"packing.csv")
    assert "Åbne punkter" in csv.decode("utf-8-sig")
    for mode in ("plan","front","iso"):
        click(page, f'[data-view="{mode}"]')
        page.wait_for_timeout(120)
        assert current_project(page)["view"] == mode
        click(page, '[data-act="share"]')
        assert file_size_png(saved_download(page,'#downloadPNG',dest/f"view-{mode}.png")) == (2400,1616)
        click(page,'#dialog [data-act="close"]')
    hashes = {sha256((dest/f"view-{mode}.png").read_bytes()).hexdigest() for mode in ("plan","front","iso")}
    assert len(hashes) == 3
    click(page, '[data-view="front"]')
    click(page, '[data-act="display"]')
    page.locator('[data-pref="grid"]').uncheck()
    click(page, '#dialog .dialog-actions [data-act="close"]')
    click(page, '[data-act="quickHouse"]')
    # Save a pending change to the same building through the normal wizard.
    expect(page.locator("#dialogTitle")).to_have_text("Redigér bygning")
    page.locator('[data-allside="0"][data-k="h0"]').fill("3,67")
    click(page, '[data-pcmd="savedraft"]')
    project = current_project(page)
    assert project["buildings"][0]["sides"][0]["h0"] == 3.41
    ls = page.evaluate(STORAGE)
    assert json.loads(ls["stilladsskitse.v1.prefs"])["grid"] is False
    draft_key = "stilladsskitse.v2.maalekladder." + project["id"]
    pending = json.loads(ls[draft_key])
    assert pending[0]["b"]["sides"][0]["h0"] == 3.67
    save_json(dest/"localstorage.json", ls)
    oracle = model_summary(page, project)
    save_json(dest/"model-reference.json", oracle)
    page.reload()
    assert model_summary(page, current_project(page)) == oracle
    click(page, '[data-act="quickHouse"]')
    assert page.locator('[data-allside="0"][data-k="h0"]').input_value() == "3,67"
    click(page,'#dialog [data-act="close"]')
    click(page,'[data-act="share"]')
    raw = saved_download(page, '[data-act="json"]', dest/"project.skitse.json")
    assert json.loads(raw) == project
    saved_download(page,'[data-act="portable"]',dest/"project-offline.html")
    portable = seed(dest/"project-offline.html","sketchSeed")
    assert portable["id"] != project["id"]
    assert {k:v for k,v in portable.items() if k not in ("id","updated")} == {k:v for k,v in project.items() if k not in ("id","updated")}
    click(page,'#dialog [data-act="close"]')
    click(page,'[data-act="projects"]')
    page.locator("#importFile").set_input_files(dest/"project.skitse.json")
    expect(page.locator("#dialog")).not_to_be_visible()
    imported = current_project(page)
    assert imported["id"] != project["id"] and model_summary(page, imported) == oracle
    before = page.evaluate(STORAGE)
    page.locator("#importFile").set_input_files({"name":"bad.skitse.json","mimeType":"application/json","buffer":b'{"schema":999}'})
    expect(page.locator("#toast")).to_contain_text("Filen kunne ikke læses")
    assert page.evaluate(STORAGE) == before
    assert not errors, errors
    sample = page.evaluate("""() => {
      const cfg = { ...FrameHeight.defaults(), base: 0, jmin: 5, jmax: 30, target: 4.12 };
      const r = SketchModel.makeRun();
      r.heightSetup = cfg;
      const p = SketchModel.makeProject('blank', 'Måltest');
      p.runs.push(r);
      FrameHeight.syncFree(p);
      const open = FrameHeight.solve(cfg.target, {...cfg, jmin:null});
      return {stack:r.stack, open: open.error, plan: SketchDrawing.project('plan', r, 2, 0, 3),
        front: SketchDrawing.project('front', r, 2, 0, 3), rows: SketchModel.bom(p)};
    }""")
    assert sample["stack"]["ys"] == [2.12,4.12] and sample["stack"]["jack"] == 12
    assert sample["stack"]["frames"] == [200,200] and sample["open"]
    assert sample["plan"] == [2,0] and sample["front"] == [2,-3] and sample["rows"]
    save_json(dest/"height-reference.json", sample)
    record("SS-07", "PASS", "Direkte modelprøve: dækkote 4,12 m gav 12 cm spindel, to 200 cm-rammer og dækkoterne 2,12/4,12. Manglende spindelgrænse gav åbent punkt.")
    assert not any(urlparse(n).path.endswith("/build.json") or urlparse(n).path.endswith("/sw.js") for n in net), net
    record("SS-01", "PASS", f"L-hus (6 sider) plus frit 90°-hjørne (2 facader). 8 facader, {oracle['summary']['bays']} fag. Sidemål, profil, supplerende mål, facadenote og manuelt fag overlevede genindlæsning.")
    record("SS-02", "PASS", f"Pakkelisterettelse {adj_key} +3, pakket {changed}, CSV med åbne punkter. Sammenlignede alle {len(oracle['bom'])} pakkelinjer efter JSON-import.")
    record("SS-03", "PASS", "Plan, facade og 3D gav tre forskellige PNG på 2400 × 1616. Ingen build.json- eller sw.js-kald ved HTTP-start af den vedhæftede HTML.")
    record("SS-04", "PASS", "Målkladde genåbnede 3,67 m efter reload, mens gemt plan holdt 3,41 m. Ugyldig schema 999 ændrede ingen localStorage-nøgler.")
    context.close()

    offline = browser.new_context(offline=True, viewport={"width":1280,"height":960})
    page, web_requests, mode = open_portable(offline, dest/"project-offline.html", "SS-05-fil")
    expect(page.locator("#title")).to_have_text(project["title"])
    snapshot = page.evaluate(STORAGE)
    restored = json.loads(snapshot["stilladsskitse.v1.project."+portable["id"]])
    assert model_summary(page, restored) == oracle and not web_requests
    assert not any(k.startswith("stilladsskitse.v2.maalekladder.") for k in snapshot)
    record("SS-05", "PASS", f"Portabel HTML ({mode}) åbnede i frisk offline profil. Identisk model og pakkeliste. 0 yderligere HTTP(S)-requests. Målkladden fandtes kun i localStorage-kopien.")
    offline.close()


def stillads_touch(browser, base):
    context = browser.new_context(is_mobile=True,has_touch=True, viewport={"width":390,"height":844},device_scale_factor=2)
    page = context.new_page()
    page.goto(base + "/StilladsSkitse-v3.html")
    click(page, '[data-view="plan"]')
    box = page.locator("#drawing").bounding_box()
    zoom = page.locator("#zoomPercent").inner_text()
    original = current_project(page)
    touch = context.new_cdp_session(page)
    x,y = int(box["x"]+box["width"]/2),int(box["y"]+box["height"]/2)
    for event, points in (
        ("touchStart",[(x-18,y)]),("touchStart",[(x-18,y),(x+18,y)]),
        ("touchMove",[(x-45,y),(x+45,y)]),("touchEnd",[]),
    ):
        touch.send("Input.dispatchTouchEvent",{"type":event,"touchPoints":[
            {"id":i+1,"x":px,"y":py} for i,(px,py) in enumerate(points)
        ]})
    expect(page.locator("#zoomPercent")).not_to_have_text(zoom)
    assert current_project(page) == original
    page.locator('[data-view="front"]').tap()
    expect(page.locator('[data-view="front"]')).to_have_attribute("aria-pressed","true")
    page.locator('[data-view="iso"]').tap()
    expect(page.locator('[data-view="iso"]')).to_have_attribute("aria-pressed","true")
    record("SS-06", "PASS", "390 CSS-px simuleret touch: pinch ændrede zoom uden projektændring. Tryk skiftede til facade og 3D.")
    context.close()


def restore_fixtures(browser, base):
    backup = json.loads((FIXTURES/"skitsebraet"/"indexeddb-v1.json").read_text(encoding="utf-8"))
    ctx = browser.new_context(viewport={"width":900,"height":900})
    page = ctx.new_page()
    open_board(page,base+"/SkitseBraet/")
    assert draft(page)["meta"] is None
    page.evaluate("""async data => {
      const db = await new Promise((ok,fail) => {
        const req = indexedDB.open(data.database,data.version);
        req.onsuccess = () => ok(req.result);
        req.onerror = () => fail(req.error);
      });
      await new Promise((ok,fail) => {
        const tx = db.transaction(['meta','steps'],'readwrite');
        data.steps.forEach((value,i)=>tx.objectStore('steps').put(value,data.keys[i]));
        tx.objectStore('meta').put(data.meta,'draft');
        tx.oncomplete = ok;
        tx.onabort = ()=>fail(tx.error);
      });
      db.close();
      localStorage.setItem('skitsebraet.prefs.v1',JSON.stringify(data.preferences));
    }""", backup)
    page.reload()
    expect(page.locator("body")).not_to_have_attribute("inert","")
    assert draft(page) == backup
    assert page.locator("#redoBtn").is_enabled()
    click(page,"#redoBtn")
    assert draft(page,8)["steps"][-1]["blank"]
    ctx.close()

    source = FIXTURES/"stilladsskitse"
    ls = json.loads((source/"localstorage.json").read_text(encoding="utf-8"))
    oracle = json.loads((source/"model-reference.json").read_text(encoding="utf-8"))
    ctx = browser.new_context(viewport={"width":1280,"height":960})
    page = ctx.new_page()
    url = base+"/StilladsSkitse-v3.html"
    page.goto(url)
    assert current_project(page)["id"] != ls["stilladsskitse.v1.active"]
    page.evaluate("(data) => Object.entries(data).forEach(([k,v])=>localStorage.setItem(k,v))",ls)
    page.reload()
    assert model_summary(page,current_project(page)) == oracle
    click(page,'[data-act="quickHouse"]')
    assert page.locator('[data-allside="0"][data-k="h0"]').input_value() == "3,67"
    assert current_project(page)["buildings"][0]["sides"][0]["h0"] == 3.41
    assert page.evaluate(STORAGE)["stilladsskitse.v1.prefs"] == ls["stilladsskitse.v1.prefs"]
    ctx.close()
    record("G-01", "PASS", "Begge syntetiske lagersnapshots indlæst i nye, adskilte Chromium-kontekster. Gendan-gren, fagmodel, præferencer og uafsluttet målkladde blev bevaret.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chromium", default="/usr/bin/chromium")
    parser.add_argument("--only", nargs="+", help="Run selected test groups")
    args = parser.parse_args()
    groups = (skitse_mouse, skitse_touch, skitse_shell_and_conflict, skitse_mask_snap, stillads_mouse, stillads_touch, restore_fixtures)
    server = ThreadingHTTPServer(("127.0.0.1",0),partial(LocalHandler,directory=str(SOURCE)))
    with server, sync_playwright() as pw:
        Thread(target=server.serve_forever,daemon=True).start()
        browser = pw.chromium.launch(executable_path=args.chromium,headless=True,args=["--no-sandbox"])
        version = browser.version
        for group in groups:
            if args.only and group.__name__ not in args.only:
                continue
            try:
                group(browser, f"http://127.0.0.1:{server.server_port}")
            except Exception:
                detail = traceback.format_exc()
                record(group.__name__, "TESTFEJL", detail)
                for context in browser.contexts:
                    context.close()
        browser.close()
        server.shutdown()
    output = "test-run.json" if not args.only else "test-run-partial.json"
    save_json(ROOT/"tests"/output, {"chromium":version,"headless":True,"tests":RESULTS})
    if any(t["status"]=="TESTFEJL" for t in RESULTS):
        raise SystemExit(1)


if __name__=="__main__":
    main()
