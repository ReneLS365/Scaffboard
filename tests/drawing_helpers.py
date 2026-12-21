from runtime import enter_building
from hashlib import sha256
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re

from playwright.sync_api import Error, expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "baseline"
FIXTURES = ROOT / "fixtures"
RESULTS = []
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


def open_board(page, url):
    page.goto(url)
    show_drawing(page)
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
    show_drawing(page)
    return page, remote, mode


def model_summary(page, project):
    return page.evaluate("""p => ({
      summary: SketchModel.summary(p),
      bom: SketchModel.bom(p),
      buildings: (p.buildings || []).map(b => ({id:b.id, vertices: BuildingPlan.vertices(b), issues: BuildingPlan.issues(p, b)})),
      runs: p.runs.map(r => ({id:r.id, name:r.name, start:[r.x,r.z], end:SketchModel.endOf(r),
        angle:r.angle, join:r.join, plan:r.plan, stack:r.stack, bays:r.bays})),
      marks: p.marks
    })""", project)



def show_drawing(page):
    expect(page.locator("body")).not_to_have_attribute("inert", "")
    if page.locator("#flowRoot").is_visible():
        enter_building(page)
        page.locator('[data-action="sketch"]').first.click()
