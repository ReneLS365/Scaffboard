"""Drawing navigation must leave both toolbars fully tappable."""
from playwright.sync_api import expect, sync_playwright
from runtime import CHROMIUM, enter_building
from mobile import url, server

sizes = [(320, 360), (320, 640), (360, 740), (390, 820), (430, 900),
         (481, 760), (800, 360), (900, 900)]
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=CHROMIUM)
    page = browser.new_page(has_touch=True, is_mobile=True, service_workers="block")
    page.goto(url)
    enter_building(page)
    for width, height in sizes:
        page.set_viewport_size({"width":width, "height":height})
        page.locator('[data-action="sketch"]').first.tap()
        expect(page.locator("#objectTools")).to_be_visible()
        blocked = page.locator("#caseNav button, #topBar button, #bottomBar button, #zoomBar button").evaluate_all("""
          buttons => buttons.filter(el => {
            const {x,y,width,height} = el.getBoundingClientRect();
            if (!width || !height) return false;
            return !el.contains(document.elementFromPoint(x+width/2, y+height/2));
          }).map(el => el.id || el.dataset.tab)
        """)
        assert not blocked, (width, height, blocked)
        page.locator("#objectTools").tap(timeout=5000)
        expect(page.locator("#objectMenu")).to_be_visible()
        page.locator("#objectMenu [data-close]").tap()
        page.locator("#flowReturn").tap(timeout=5000)
        expect(page.locator("#flowRoot")).to_be_visible()
    print("PASS drawing tools and return button", sizes)
    browser.close()
server.shutdown()
