"""Regression for the shared case menu, native dialogs, and offline case isolation."""
import json

from playwright.sync_api import expect

from baseline import click, draw, open_board, record
from phase2 import import_file, read
from phase4 import PLAN


def import_case(page, name):
    # Reuse the same native plan ID to catch accidental sharing between host cases.
    project = {**PLAN, 'title': 'Sag ' + name}
    case = {
        'version': 2, 'id': name, 'steps': [], 'cursor': -1,
        'scaffold': {'version': 1, 'active': project['id'], 'projects': [project],
                     'drafts': [], 'prefs': {}},
    }
    import_file(page, 'sag.json', json.dumps(case).encode())
    page.wait_for_url('**/?skitse=' + name)
    expect(page.locator('#draftMessage')).to_have_text('Gemt på enheden')


def visit_areas(page, name, edit):
    editor = page.frames[1]
    click(page, '#caseButton')
    expect(page.locator('#caseName')).to_have_text('Sag ' + name)
    click(page, '#caseHouse')
    expect(editor.locator('#dialog')).to_be_visible()
    if edit:
        editor.locator('[data-allside="0"][data-k="h0"]').fill('3,49')
        click(editor, '[data-pcmd=wsave]')
    else:
        click(editor, '#dialog [data-act=close]')

    for button, view in [('#caseFront', 'front'), ('#case3D', 'iso')]:
        click(page, '#scaffoldCaseMenu')
        click(page, button)
        assert editor.evaluate('caseEngine.active().view') == view

    click(page, '#scaffoldCaseMenu')
    click(page, '[data-area=pack]')
    for dismiss in ('button', 'escape'):
        click(page, '#scaffoldCaseMenu')
        if dismiss == 'button':
            click(page, '#caseDialog [data-close]')
        else:
            page.keyboard.press('Escape')
        expect(page.locator('#caseDialog')).not_to_be_visible()
        expect(page.locator('#scaffoldDialog')).to_be_visible()
        expect(editor.locator('[data-tab=pack]')).to_have_attribute('aria-selected', 'true')

    click(page, '#scaffoldCaseMenu')
    click(page, '#caseDrawing')
    expect(page.locator('#scaffoldDialog')).not_to_be_visible()
    if edit:
        draw(page, (300, 350), (400, 365))
    expect(page.locator('#draftMessage')).to_have_text('Gemt på enheden')


def case_navigation(browser, url):
    context = browser.new_context(viewport={'width': 1000, 'height': 920})
    page = context.new_page()
    address = url + '/app/'
    open_board(page, address)
    expect(page.locator('#offlineState')).to_have_text('Klar til offlinebrug', timeout=20000)
    import_case(page, 'test-B')
    visit_areas(page, 'test-B', edit=False)
    b_journal = read(page, 'SkitseBraet-v4:seed:test-B')
    b_plan = page.frames[1].evaluate('caseEngine.snapshot()')

    import_case(page, 'test-A')
    visit_areas(page, 'test-A', edit=True)
    a_journal = read(page, 'SkitseBraet-v4:seed:test-A', cursor=0)
    context.set_offline(True)
    page.reload()
    expect(page.locator('#draftMessage')).to_have_text('Gemt på enheden')
    assert read(page, 'SkitseBraet-v4:seed:test-A') == a_journal
    assert page.frames[1].evaluate('caseEngine.active().buildings[0].sides[0].h0') == 3.49

    page.goto(address + '?skitse=test-B')
    expect(page.locator('#draftMessage')).to_have_text('Gemt på enheden')
    assert read(page, 'SkitseBraet-v4:seed:test-B') == b_journal
    assert page.frames[1].evaluate('caseEngine.snapshot()') == b_plan
    context.close()
    record('Sagsnavigation', 'PASS', 'Alle fem områder i to sager. Luk og Escape bevarede pakkelisten. Tegning og tagfod i A overlevede offline-genindlæsning. B var identisk.')
