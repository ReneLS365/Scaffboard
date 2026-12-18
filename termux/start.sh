#!/usr/bin/env bash
set -eu
cd -- "$(dirname -- "$0")"
exec python - "${1:-8766}" <<'PY'
import sys, hashlib, json
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
port = sys.argv[1]
if not port.isdecimal() or not 1024 <= int(port) <= 65535:
    sys.exit("Vælg en port mellem 1024 og 65535.")
for name, expected in json.loads(Path("SHA256SUMS.json").read_text()).items():
    path = Path(name)
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        sys.exit(f"Fejl i {name}. Pak ZIP-filen ud igen i en ny mappe.")
try:
    server = ThreadingHTTPServer(("127.0.0.1", int(port)), SimpleHTTPRequestHandler)
except OSError as error:
    sys.exit(f"Kan ikke starte på port {port}. Stop en eventuel gammel server med Ctrl+C. {error}")
print(Path("VERSION.txt").read_text().splitlines()[0])
print(f"Åbn http://127.0.0.1:{port}/ i Chrome. Stop med Ctrl+C.", flush=True)
with server:
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
PY
