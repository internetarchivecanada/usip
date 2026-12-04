#!/bin/bash
# Each night: read the live site again (its list, its pages), fold the result into the catalogue, index what is new.
export PATH="/opt/homebrew/bin:/usr/bin:/bin"
cd /opt/services/usip/tools || exit 1
P=/opt/homebrew/bin/python3.12
$P -u live.py crawl && $P -u live.py apply && $P -u sync.py && $P -u index.py once && $P -u index.py recat
