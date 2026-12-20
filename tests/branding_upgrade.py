"""Upgrade one disposable case at the same origin and reopen it in a cold browser."""
import json
from tempfile import TemporaryDirectory

from runtime import CHROMIUM
import mobile as ui
from mobile import APP, add, cell, errors, expect, field, fill, generate, loc, qty, step, sync_playwright, tap
from upgrade_helpers import check, end, old, opening, photo, serve, snapshot, start

old_manifest = json.loads((old / 'manifest.webmanifest').read_text())
new_manifest = json.loads((APP / 'manifest.webmanifest').read_text())
for key in ('id', 'start_url', 'scope', 'icons'):
    assert old_manifest.get(key, old_manifest['start_url']) == new_manifest[key], key
for icon in new_manifest['icons']:
    path = icon['src']
    assert (old / path).read_bytes() == (APP / path).read_bytes(), path

server = serve(old)
address = f'http://127.0.0.1:{server.server_port}/'
try:
    with TemporaryDirectory() as profile, sync_playwright() as pw:
        def launch(offline=False):
            return pw.chromium.launch_persistent_context(
                profile, executable_path=CHROMIUM, args=['--no-sandbox'],
                offline=offline, has_touch=True, viewport={'width':390,'height':820})

        ui.c = launch()
        opening(address, start)
        field('job').select_option('facade')
        fill(name='Navneskift · testsag', length=12, depth=8, eave=4, overhang=0)
        step(1)
        fill(work=4)
        generate()
        cell(1,1)
        add(75,3)
        add(76,2)
        photo('blue')
        qty({75:3,76:2})
        before = snapshot()
        assert len(before[1]) == 1
        server.app = APP
        # Fetch the new worker on the current origin. A cold start also covers a
        # browser that waits until the previous build has no open clients.
        ui.p.evaluate('async () => (await navigator.serviceWorker.getRegistration()).update()')
        ui.p.wait_for_function(
            """async version => {
                const name='skitsebraet-flow-'+version;
                const registration=await navigator.serviceWorker.getRegistration();
                return !registration.installing && await caches.has(name)
                    && (await (await caches.open(name)).keys()).length===6;
            }""", arg=str(end), timeout=30000)
        ui.p.close()
        ui.c.close()

        ui.c = launch()
        ui.p = ui.c.new_page()
        ui.p.goto(address)
        expect(loc('meta[name=skitsebraet-shell]')).to_have_attribute(
            'content', 'skitsebraet-flow-'+str(end), timeout=40000)
        check(end)
        expect(ui.p).to_have_title('Scaffboard · Tegning og stillads')
        expect(loc('#flowRoot .brand')).to_have_text('Scaffboard')
        qty({75:3,76:2})
        assert snapshot() == before
        ui.c.close()
        server.shutdown()
        server.server_close()

        ui.c = launch(offline=True)
        opening(address, end)
        expect(ui.p).to_have_title('Scaffboard · Tegning og stillads')
        qty({75:3,76:2})
        assert snapshot() == before
        ui.c.close()
        assert not errors, errors
    print('PASS Scaffboard upgrade, same profile and address, measurements, parts, photo and offline restart')
finally:
    server.shutdown()
    server.server_close()
