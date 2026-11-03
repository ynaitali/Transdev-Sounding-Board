#!/usr/bin/env bash
set -euo pipefail
project_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$project_dir"
if [[ $# -gt 1 || ( $# -eq 1 && "$1" != "--prepare-only" ) ]]; then
  echo 'Usage: bash scripts/run_demo.sh [--prepare-only]' >&2
  exit 2
fi
demo_dir="$project_dir/local/demos/offline-presentation"
if [[ ! -e "$demo_dir" ]]; then
  .venv/bin/python -m transdev.demo --discovery --out "$demo_dir"
fi
# Refuse an unrelated/partial directory; never reseed or overwrite rehearsal edits.
.venv/bin/python - "$demo_dir" <<'PY'
import json,sys
from pathlib import Path
folder=Path(sys.argv[1])
try:
    setup=json.loads((folder/'demo-setup.json').read_text())
    summary=json.loads((folder/'discovery-summary.json').read_text())
    if setup.get('demo_only') is not True or summary.get('demo_only') is not True or not (folder/'analyses.sqlite3').is_file():
        raise ValueError('Not a complete fictional demo')
except (OSError,ValueError) as error:
    raise SystemExit(f'Existing demo left untouched: {error}. Choose a new directory using transdev.demo.')
print('Offline demo ready:',folder)
for label,run_id in summary['runs'].items():
    print(f'  {label}: {run_id[:12]}')
PY
if [[ "${1:-}" == '--prepare-only' ]]; then
  exit 0
fi
.venv/bin/python - <<'PY'
import socket
with socket.socket() as client:
    client.settimeout(1)
    if client.connect_ex(('127.0.0.1',8517)) == 0:
        raise SystemExit('Port 8517 is in use. Existing service left running; inspect it before restarting. Prepared demo remains available.')
PY
exec env TRANSDEV_DB="$demo_dir/analyses.sqlite3" .venv/bin/streamlit run app.py \
  --server.address 127.0.0.1 --server.port 8517 --browser.gatherUsageStats false
