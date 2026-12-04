#!/bin/bash
# usip — USIP.org, Rebuilt: Flask + waitress on 127.0.0.1:$PORT, launchd KeepAlive.
# Data on the 8 TB drive: usip.db (the catalogue), copy.db (what was copied), live.db (the live site), search.db (search), raw/ and live/ (the copies).
cd /opt/services/usip/app || exit 1
export PATH="/opt/homebrew/bin:/usr/bin:/bin"
export USIP_DATA="/Volumes/8tb-ext/data/usip"
exec /opt/services/usip/venv/bin/waitress-serve --host=127.0.0.1 --port="${PORT:-8412}" --threads=12 app:app
