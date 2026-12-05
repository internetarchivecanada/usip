#!/bin/bash
# Each night: read the live site again (its list, its pages), fold the result into the catalogue, index what is new.
export PATH="/opt/homebrew/bin:/usr/bin:/bin"
cd /opt/services/usip/tools || exit 1
P=/opt/homebrew/bin/python3.12
$P -u live.py crawl && $P -u live.py apply && $P -u sync.py && $P -u index.py once && $P -u index.py recat
# keep our own copy of the styles and images the saved pages load (the first visit to a page no longer waits on the Wayback Machine)
$P -u warm_assets.py --base http://127.0.0.1:8412 --era before --pages 120 || true
$P -u warm_assets.py --base http://127.0.0.1:8412 --era after --pages 60 || true
