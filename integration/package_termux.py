"""Build and package only the BOSTA runtime and local Termux launcher."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / "evidence/bosta70/profile.json"
RUNTIME = ("index.html", "install.js", "sw.js", "manifest.webmanifest",
           "icon-192.png", "icon-512.png", "icon-512-maskable.png")


def build(folder):
    subprocess.run([sys.executable, "-B", ROOT / "integration/build_flow.py",
                    "--profile", PROFILE, "--out", folder], check=True)
    return {name: (folder / name).read_bytes() for name in RUNTIME}


def package(output):
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        tmp = Path(tmp)
        files = build(tmp / "runtime")
        version = re.search(rb"skitsebraet-flow-\d+", files["sw.js"])[0].decode()
        if f'name="skitsebraet-shell" content="{version}"'.encode() not in files["index.html"]:
            raise ValueError("Versionskonflikt mellem app og service worker")
        for name in ("TERMUX.txt", "start.sh"):
            files[name] = (ROOT / "termux" / name).read_bytes()
        files["VERSION.txt"] = f"SkitseBræt · BOSTA 70 · {version}\n".encode()
        hashes = {n: hashlib.sha256(data).hexdigest() for n, data in files.items()}
        files["SHA256SUMS.json"] = json.dumps(hashes, indent=2, sort_keys=True).encode()
        archive = tmp / "termux.zip"
        with ZipFile(archive, "w") as z:
            for name, data in sorted(files.items()):
                entry = ZipInfo(name)
                entry.create_system = 3
                entry.external_attr = (0o100755 if name == "start.sh" else 0o100644) << 16
                z.writestr(entry, data, compress_type=ZIP_DEFLATED)
        with ZipFile(archive) as z:
            if z.testzip() or any(z.read(n) != data for n, data in files.items()):
                raise ValueError("Fejl i ZIP-kontrol")
        archive.replace(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=ROOT / "dist/SkitseBraet-Termux.zip")
    args = parser.parse_args()
    if args.out.suffix.lower() != ".zip":
        parser.error("Output skal være en ZIP-fil")
    package(args.out)
    print(args.out)
