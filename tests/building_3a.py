"""Fresh mobile cases, side overrides and round-trip navigation."""
import mobile as ui
from mobile import url, field, fill, loc, tap, step, ready, expect, sync_playwright
from runtime import CHROMIUM

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=CHROMIUM, args=['--no-sandbox'])
    for width, shape in [(320,'rect'), (360,'l')]:
        ctx = browser.new_context(has_touch=True, is_mobile=True, viewport={'width':width,'height':750})
        ui.p = p = ctx.new_page()
        p.goto(url)
        ready(p)
        tap('[data-action=new]')
        p.wait_for_url('**/?skitse=*')
        p.wait_for_function('!!window.flowHost&&!document.body.inert')
        field('shape').select_option(shape)
        if shape=='l':
            field('job').select_option('facade')
            fill(notchWidth=4, notchDepth=3)
        fill(length=12, depth=8, eave='3,2')
        assert ui.state()['input']['overhang']==''
        expect(loc('#flowSlopes')).not_to_contain_text('°')
        fill(overhang='0,3')
        if shape=='rect':
            fill(ridge='5,2')
            expect(loc('#flowSlopes')).not_to_contain_text('°')
            fill(ridgePosition=3)
            field('runReference').select_option('wall')
            expect(loc('#flowSlopes')).to_contain_text('33,69° / 21,801°')
            fill(ridge='')
            expect(loc('#flowSlopes')).not_to_contain_text('°')
            fill(ridge='5,2')
        tap('#measurePlan [data-side="0"]')
        expect(field('sides.0.eave')).to_have_attribute('placeholder','3,2 m')
        if shape=='l':
            fill(**{'sides.0.endEave':'4'})
            tap('[data-action=resetSide]')
            expect(field('sides.0.endEave')).to_have_value('')
        fill(**{'sides.0.eave':'3,4'})
        expect(loc('button[data-side="0"]')).to_contain_text('•')
        assert all(e.get_attribute('inputmode')=='decimal' for e in p.locator('.building-grid input:not([type=checkbox]),.side-values input').all())
        for w,h in [(width,750),(750,width),(width,750)]:
            p.set_viewport_size({'width':w,'height':h})
            assert loc('#flowRoot').evaluate('e=>e.scrollWidth<=e.clientWidth')
            for e in p.locator('.side-tabs button,[data-corner]').all():
                box=e.bounding_box()
                assert min(box['width'],box['height'])>=44,box
        before=ui.state()
        tap('.primary[data-step="1"]')
        expect(loc('#flowRoot h1')).to_have_text('Stilladsforslag')
        step(0)
        expect(field('sides.0.eave')).to_have_value('3,4')
        ui.saved()
        p.reload()
        p.wait_for_function('!!window.flowHost&&!document.body.inert')
        assert ui.state()==before
        assert not ui.errors,ui.errors
        print('PASS',shape,width,'landscape, overrides, keypad, back, reload')
        ctx.close()
    browser.close()
ui.server.shutdown()
