"""A disposable one-side preview, independent of the building and its parts."""
import os
from pathlib import Path

import mobile as ui
from mobile import (add, cell, eng, expect, field, fill, generate, layout, loc,
                    ok, ready, saved, step, sync_playwright, tap, totals, url)
from runtime import CHROMIUM


def capture(name, width):
    layout()
    assert ui.p.evaluate('document.documentElement.scrollWidth <= innerWidth')
    if loc('#quickSketch').count():
        assert loc('#quickSketch').evaluate('d=>d.scrollWidth<=d.clientWidth')
    if shots := os.getenv('SKITSE_SHOTS'):
        ui.p.screenshot(path=str(Path(shots)/f'{name}-{width}.png'))


def preview(length, height='9,00', floors='5'):
    loc('#quickLength').fill(length)
    loc('#quickHeight').fill(height)
    loc('#quickFloors').fill(floors)
    tap('#quickForm button.primary')


def snapshot():
    return eng('caseEngine.snapshot()')


def exercise(width):
    p = ui.p
    p.goto(url)
    ready(p)
    before = snapshot()
    capture('start', width)
    tap('#openQuickSketch')
    tap('[data-job=facade]')
    capture('input', width)
    preview('13,00')
    expect(loc('.quick-target')).to_contain_text('Ønsket 13,00 m')
    expect(loc('.quick-actual')).to_contain_text('Forslag · 13,00 m')
    expect(loc('.quick-actual span')).to_have_text('Præcist match')
    expect(loc('#quickResult h3')).to_have_text('5 fag · 6 rammerækker')
    assert p.locator('.quick-frame').count() == 6
    expect(p.locator('.quick-level')).to_have_text(['1 m', '3 m', '5 m', '7 m', '9 m'])
    expect(p.locator('.quick-bay')).to_have_text(['3', '3', '3', '3', '1'])
    options = p.locator('.quick-choice span').all_text_contents()
    assert options[0] == '4 × 3 + 1 m', options
    assert options.index('3 + 3 + 3 + 2 + 2 m') < options.index('3 + 3 + 3 + 2,5 + 1,5 m'), options
    assert '13,25' not in loc('#quickResult').inner_text()
    capture('opstalt', width)
    tap('[data-quick="1"]')
    expect(loc('.quick-choice[aria-pressed=true] span')).to_have_text(options[1])
    tap('#quickEdit')
    expect(loc('#quickLength')).to_have_value('13,00')
    preview('13,25', '9,25')
    expect(loc('.quick-actual strong')).to_have_text('Forslag · 13,25 m')
    expect(loc('.quick-choice[aria-pressed=true] span')).to_have_text('4 × 3 + 1,25 m')
    expect(loc('.quick-level')).to_have_text('1,25 m')
    tap('#quickEdit')
    preview('13,01')
    expect(loc('.quick-actual strong')).to_have_text('Forslag · 13,00 m')
    expect(loc('#quickResult')).to_contain_text('Ingen præcis kombination')
    expect(p.locator('.quick-choice b')).to_have_text(['−1 cm', '+4 cm'])
    capture('afvigelse', width)
    tap('[data-quick="1"]')
    expect(loc('.quick-target')).to_contain_text('Ønsket 13,01 m')
    expect(loc('.quick-actual strong')).to_have_text('Forslag · 13,05 m')
    expect(loc('.quick-actual span')).to_have_text('+4 cm')
    tap('#quickEdit')
    expect(loc('#quickLength')).to_have_value('13,01')
    for height in ('8', '7,99'):
        preview('13', height)
        expect(loc('#quickError')).to_contain_text('Første dæk skal være over jorden')
        expect(loc('#quickResult')).to_be_hidden()
    capture('foerste-daek', width)
    tap('#quickCancel')
    assert snapshot() == before
    ok(f'{width}px · rank, alternatives, heights, editing, validation, cancel on empty case')

    field('job').select_option('facade')
    fill(name='Prøve', length=12, depth=8, eave=4, overhang=0)
    step(1)
    fill(work=4)
    generate()
    cell(1, 1)
    add(75, 3)
    saved()
    step(0)
    before = snapshot()
    tap('#openQuickSketch')
    tap('[data-job=facade]')
    expect(loc('#quickLength')).to_have_value('')
    preview('13')
    tap('[data-quick="1"]')
    assert snapshot() == before
    tap('#quickCancel')
    assert snapshot() == before
    step(2)
    totals({75: 3})
    assert not ui.errors, ui.errors
    ok(f'{width}px · old flow, case and quantities unchanged')


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=CHROMIUM, args=['--no-sandbox'])
    for width in (320, 360):
        ui.p = browser.new_page(has_touch=True, is_mobile=True, viewport={'width': width, 'height': 800})
        exercise(width)
        ui.p.close()
    browser.close()
