"""Deterministic runtime ID and a real update between two content-derived builds."""
import json
from hashlib import sha256
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
candidate = Path(sys.argv[1]).resolve()


def version(folder):
    script = (folder / 'sw.js').read_text()
    number = re.search(r"skitsebraet-flow-(\d+)", script)[1]
    assert f'name="skitsebraet-shell" content="skitsebraet-flow-{number}"' in (folder / 'index.html').read_text()
    digests = json.loads(re.search(r'const expected = (.+);', script)[1])
    assert len(digests) == 6
    for name, digest in digests.items():
        assert sha256((folder / name).read_bytes()).hexdigest() == digest
    return number


with tempfile.TemporaryDirectory() as work:
    tree = Path(work)
    for name in ['app', 'baseline', 'integration', 'evidence/bosta70']:
        shutil.copytree(root / name, tree / name, ignore=shutil.ignore_patterns('*.pdf', '__pycache__'))

    def build():
        subprocess.run([sys.executable, '-B', 'integration/build_flow.py', '--profile',
                        'evidence/bosta70/profile.json'], cwd=tree, check=True)
        return version(tree / 'app-flow')

    current = version(candidate)
    assert current == build()
    seen = {current}
    for path in ['app/install.js', 'app/sw.js', 'integration/flow/style.css']:
        with (tree / path).open('a') as f:
            f.write('\n/* test */\n')
        previous = build()
        assert previous not in seen
        seen.add(previous)
    print('PASS reproducible ID, installer, worker, CSS and six file hashes', flush=True)
    subprocess.run([sys.executable, '-Bu', root / 'tests/update_5b.py', candidate,
                    previous, current, tree / 'app-flow'], check=True, timeout=220)
