"""Rebuild, validate the Termux archive and run browser checks from a fresh checkout."""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "integration"))
from package_termux import RUNTIME, build, package

BASE = "9846699f93b6e612498361d574ca67fe7be1e398"
ARCHIVES = {
    6: ("proeve-6", "74319f7488a7e9017361fc41c627be3f3ea1d29b42b985db440e977b26ec3e95"),
    7: ("proeve-7", "ba4e68cbb6563268c8ce0901a61cf1d03eb96336dce35da4d8d000b497676262"),
    8: ("1.0-opgave-2", "0c51334858a884d34cc071814b1c20dfd191b09397f24e37bdd06936a86e14d4"),
    11: ("1.0-rc.1", "5c4a47747d312cb4870af9b758cf3f8cb7deb2143a19364130eabf3663ffa47e"),
    12: ("5A-Termux", "48e08935244a1c5d9555ee7b2437f29d1df2d97ee81ddfe7e89c5aeeb6dacaab"),
}


def history(dest, source):
    def read(name):
        if source == "git":
            return subprocess.check_output(["git", "show", f"{BASE}:{name}"], cwd=ROOT)
        with ZipFile(source) as z:
            return z.read(next(n for n in z.namelist() if n.endswith("/" + name)))

    previous = dest / "15"
    previous.mkdir()
    contents = [read("app-flow/" + name) for name in sorted(RUNTIME)]
    if sha256(b"".join(contents)).hexdigest() != "5e75432db0462d524eeaff75f883aec3969a9d95a84d05262eb0aefa7998e232":
        raise ValueError("Uventede flow-15-filer")
    for name, data in zip(sorted(RUNTIME), contents):
        (previous / name).write_bytes(data)

    for version, (suffix, digest) in ARCHIVES.items():
        name = f"SkitseBraet-{suffix}.zip"
        data = read(name)
        if sha256(data).hexdigest() != digest:
            raise ValueError(f"Uventet historisk fil {name}")
        folder = dest / str(version)
        folder.mkdir()
        with ZipFile(BytesIO(data)) as z:
            for n in RUNTIME:
                (folder / n).write_bytes(z.read(n))


def verify(tmp):
    files = build(ROOT / "app-flow")
    archive = tmp / "termux.zip"
    package(archive)
    with ZipFile(archive) as z:
        version = re.search(rb"skitsebraet-flow-\d+", files["sw.js"])[0]
        assert z.read("VERSION.txt") == b"Scaffboard \xc2\xb7 BOSTA 70 \xc2\xb7 " + version + b"\n"
        assert b'name="skitsebraet-shell" content="' + version + b'"' in files['index.html']
        assert set(z.namelist()) == set(RUNTIME) | {"SHA256SUMS.json", "VERSION.txt", "start.sh", "TERMUX.txt"}
        hashes = json.loads(z.read("SHA256SUMS.json"))
        assert set(hashes) == set(z.namelist()) - {"SHA256SUMS.json"}
        for n, digest in hashes.items():
            assert sha256(z.read(n)).hexdigest() == digest
        assert all(files[n] == z.read(n) for n in RUNTIME)
        z.extractall(tmp / "app")
    html = files["index.html"]
    engine = base64.b64decode(re.search(rb'<script id="scaffoldSource"[^>]*>([^<]+)', html)[1], validate=True)
    manifest = json.loads(files["manifest.webmanifest"])
    assert manifest["name"] == manifest["short_name"] == "Scaffboard"
    assert all(manifest[key] == "./" for key in ("id", "scope", "start_url"))
    for source in (html, engine):
        assert not re.search(rb"SkitseBr\xc3\xa6t|StilladsSkitse(?!-shell)", source)
    assert b"<title>Scaffboard " in html and b"<title>Scaffboard " in engine
    assert b"fillText('Scaffboard'" in engine
    assert b'<div class="report-brand">Scaffboard / ' in engine
    assert (ROOT / "README.md").read_text().splitlines()[0] == "# Scaffboard"
    instructions = (ROOT / "termux/TERMUX.txt").read_text()
    assert instructions.startswith("Scaffboard · BOSTA 70\n")
    assert len(re.findall(r"Scaffboard-Termux\.zip", instructions)) == 2
    print("PASS Scaffboard brand, manifest, exports and Termux instructions", flush=True)
    js = re.search(rb'<script id="sketchCode">(.*?)</script>', engine, re.S)[1]
    assert b"script-src 'sha256-" + base64.b64encode(sha256(js).digest()) + b"'" in engine
    profiles = [re.search(rb'const profile=(\{[^\n]+\});\n', data)[1] for data in (html, engine)]
    assert profiles[0] == profiles[1] and len(json.loads(profiles[0])["items"]) == 99
    assert b'<script id="skitseData" type="application/json"></script>' in html
    assert b'@@ENGINE@@' not in html and b'@@VERSION@@' not in html
    for cmd in (["node", "tests/gable_math.cjs"], ["node", "tests/quick_ranking.cjs"],
                ["node", "tests/quick_foundations.cjs"],
                ["node", "tests/release_readiness.cjs", tmp/"app"]):
        subprocess.run(cmd, check=True, cwd=ROOT)
    print("PASS build, Termux, SHA-256, CSP, 99 BOSTA 70", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--history", nargs="?", const="git", metavar="ORIGINAL.zip")
    parser.add_argument("--quick", action="store_true", help="Byg og kontrollér pakken uden browser")
    parser.add_argument("--jobs", type=int, choices=(1, 2, 3), default=1)
    args = parser.parse_args()
    if not __debug__ or os.environ.get("PYTHONOPTIMIZE"):
        parser.error("Kør uden -O og PYTHONOPTIMIZE, så alle assertions udføres")
    with tempfile.TemporaryDirectory() as work:
        tmp = Path(work)
        verify(tmp)
        if args.quick:
            return
        env = os.environ.copy()
        env.pop("SCAFF_HISTORY", None)
        app = tmp / "app"
        checks = [(n, app) for n in (
            "drawing_nav", "stillads_task3", "end_view", "quick_sketch", "quick_bays", "quick_close", "quick_editor", "quick_grid", "quick_multi", "quick_ladders", "quick_starts", "quick_auto_starts", "quick_gates", "quick_gate_selection", "quick_help", "quick_overview", "quick_materials", "quick_console_decks", "quick_cross", "quick_groups", "quick_sides", "quick_packing", "case_overview", "packing_task4", "building_task2", "building_3a", "building_flow",
            "release_pdf", "company_assembly", "company_catalog_dimensions",
            "bosta_control", "measure_flow", "gable", "gable_levels", "profile_isolation")]
        checks.extend([("journal",), ("drawing",), ("native",), ("release_journey", app, tmp/"export")])
        if args.history:
            history(tmp, args.history)
            env["SCAFF_HISTORY"] = work
            checks.extend([("mobile_choices", app), ("gable_upgrade", app)])

        def run(task):
            name, *params = task
            print("TEST", name, params[0] if name == "profile_upgrade" else params[1] if name == "update_5b" else "", flush=True)
            subprocess.run([sys.executable, "-uB", ROOT/"tests"/(name+".py"), *params],
                           cwd=ROOT, env=env, check=True, timeout=240)

        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            list(pool.map(run, checks))
        run(("content_build", app))
        if args.history:
            v = re.search(r"skitsebraet-flow-(\d+)", (app/"sw.js").read_text())[1]
            run(("branding_upgrade", app, "15", v, tmp/"15"))
            for previous in ("12", "15"):
                run(("update_5b", app, previous, v, tmp/previous))
            (tmp/"saved").mkdir()
            for mode in ("base", "verify"):
                run(("profile_upgrade", mode, tmp/"saved", app, tmp/"12"))
        print("PASS", len(checks) + 1 + (5 if args.history else 0), "browserkørsler")


if __name__ == "__main__":
    main()
