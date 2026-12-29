# USIP.org, Rebuilt

www.usip.org (the United States Institute of Peace) rebuilt from the Wayback Machine's saved copies and the live web, so that
anyone can tell what was online before January 20, 2025, what has gone since, what has been added, and what was ever there.
Live at https://wayback-labs.sf.archive.org/usip/ (a Wayback Machine Labs tile).

## How it was built

- **Source of the data.** The Wayback Machine's capture index for the host (`cdx/search/cdx?url=www.usip.org&matchType=host`, about
  9 million rows read on 3 December 2026) and the copies it saved (`web/<timestamp>id_/<address>`); the live site's own sitemap and
  WordPress listing, each page and its files; and a small random sample of old addresses requested gently, plus every PDF and
  document address (the live site forwards those quickly), to see what the live site says today.
- **Groups.** Each address (no `?` parameters) with at least one working (200) copy is in one of six groups, decided only from the
  saved copies and the live reading: `kept`, `gone_after`, `gone_unknown`, `gone_before`, `new_live`, `new_gone`
  (see `tools/catalogue.py` and `tools/live.py apply`, and the site's About page for the wording).
- **Code.** Python 3.12. `tools/` builds the data; `app/` is a Flask application (SQLite, waitress) served under `/usip/`.
  Made by Claude (Anthropic) in Claude Code at the direction of Mark Graham, Internet Archive.

Pipeline, in order (data folder is `$USIP_DATA`, `/opt/services/usip/data` on the studio):

```sh
python tools/cdx_pull.py "url=www.usip.org&matchType=host" $USIP_DATA/inventory/cdx-www 3   # the capture index, resumable
python tools/inventory.py $USIP_DATA/inventory/cdx-www $USIP_DATA/inventory/inv.db           # every capture, per address
python tools/catalogue.py $USIP_DATA/inventory/inv.db $USIP_DATA/usip.db                      # one row per address + its captures
python tools/live.py crawl      # the live site's list and pages (run nightly by tools/nightly.sh)
python tools/live.py files      # HEAD request for every PDF/document address, about 3 a second
python tools/live.py sample     # 447 old addresses requested one at a time (the live site is slow to say "not found")
python tools/live.py apply      # live reading into the catalogue (page.live, page.cat)
python tools/copy.py seed && python tools/copy.py run    # newest working copy before and on/after Jan 20, 2025 (resumable)
python tools/sync.py            # titles and "copy held" flags into the catalogue
python tools/index.py run       # full-text index (search.db), pages and PDFs
```

Re-running `catalogue.py` starts the catalogue over; run `live.py apply` and `sync.py` after it.
A copy is rejected unless it looks whole: a page must end with a closing tag, not be cut at 1 MiB and not be a bot-check page; a PDF
must end with `%%EOF`. Then the next newest working capture of the same address is tried.

## The rebuilt site (`/site/`)

`/site/<path>` shows an address as a website: the old pages' own menus and links work, every link stays inside the copy, and a thin
banner (a `<details>` element, so it works without scripts) says which copy it is and whether the address is on the live site.
`?v=before|after|live` picks the copy (default: the newest before January 20, 2025). It uses the same copies and the same link
rewriting as `/view/` (`make_rewriter(..., mode="site")`). The old site's scripts are never run: pages carry a strict
content-security policy (`script-src 'self'`), inline event handlers are removed, and `app/static/site.js` brings back the hamburger
menu (its second level is read from the JSON the old page carried), the search panel and the home-page slider. A search box on an
old page submits to this site's search with `go=site`, so results open in the rebuilt site. An address with no copy shows a notice
(`site_missing.html`) with links to the Wayback Machine and the live site.

## The home page and the look of the explorer

The explorer's own pages (everything except `/site/` and `/view/`) share `app/templates/base.html` and `app/static/style.css`.
The look borrows from the old www.usip.org: a deep teal-to-navy band, light headings over a short gold rule, square edges.
Type is Albert Sans, Spectral SC and IBM Plex Mono, served from `app/static/fonts/` (declared at the top of `style.css`; SIL Open Font License, with the licence texts in the same folder), so these pages ask no other site for anything.

The home page (`home.html`, `home()` in `app/app.py`) opens with three pictures of the old home page, one for each copy the
rebuilt site can show; `tools/make_home_shots.py` makes them (it needs Playwright, and waits for the video behind the newer
page's heading, leaving a picture alone if that video cannot be loaded), and the dates beside them are read from the copies held now.
Below, "Online before Jan 20, 2025" is split into the four groups that make it up (`home_fates`, which checks itself against
`SHOW['before']`), on one side of a line for January 20, 2025, with "Added since" on the other. The chart of last working
copies takes its scale and labels from `home_chart`. `app/static/home.js` only makes the chart's bars rise when it scrolls
into view; the page is complete without it.

## Radial tree graphs (`/tree/`)

Every folder tree page starts with a radial tree graph of that folder, two levels deep, drawn as SVG by the server (`app/radial.py`,
`app/templates/radial.html`). `app/static/radial.js` spins it slowly, with a pause button; it stays still while pointed at or
focused, when reduced motion is asked for, and without scripts. It follows the same `show` and `type` choices as the tables under it, which give the same
counts in text. Large folders are cut to the largest entries, with a "+N more" entry for the rest.

## How to use it

Run the site on your own Mac with a data folder:

```sh
python -m venv venv && venv/bin/pip install -r requirements.txt
USIP_DATA=/path/to/data venv/bin/python -m flask --app app/app.py run
```

Deploying on the studio: `ssh <studio> sudo /opt/services/_scripts/deploy-tile plan usip --expect <sha>`, then `deploy`
(see the waybacklabs repository, DEPLOY.md). `launchd*.plist` are installed with `service enable usip` and by hand for the jobs.

## Local copy of page styles and images (/asset)

A saved page loads dozens of stylesheets, images and fonts from the Wayback Machine's replay, which is sometimes slow. `/asset?t=<time>&f=<cs_|im_>&u=<address>` serves our own copy of one of them from `$USIP_DATA/assets/`; if we do not hold it yet it sends the visitor on to the Wayback Machine exactly as before and fetches the file in the background (3 at a time, `app/assets.py`). Only stylesheets, images and fonts are kept, at most 8 MB each, one file per address, kind and month; fetches go to web.archive.org only. Stylesheets get their own inner addresses pointed at this cache when served. `tools/warm_assets.py` fills the cache for the home page and the pages its menus link to, and runs at the end of `tools/nightly.sh`. Deleting `$USIP_DATA/assets/` is safe: pages work as before and the cache refills.
