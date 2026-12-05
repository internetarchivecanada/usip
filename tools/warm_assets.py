#!/usr/bin/env python3
"""Warm the local copy of page styles and images: open the rebuilt site's home page and the pages its menus link to, and ask for
every stylesheet, image and font they use. The first request for each starts a background fetch from the Wayback Machine; a second
pass (after a wait) reports how many are now held. Gentle: one request at a time, a short pause between them.

    python3 warm_assets.py [--base http://127.0.0.1:8412] [--era before|after] [--pages 80]"""
import argparse, html, re, sys, time, urllib.error, urllib.parse, urllib.request


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


OPEN = urllib.request.build_opener(NoRedirect)
UA = "WaybackMachineLabs-USIP-rebuild/1.0 (warm local copy)"


def get(url, timeout=90):
    try:
        with OPEN.open(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""
    except (urllib.error.URLError, OSError):
        return 0, b""


def asset_urls(page_html):
    out = []
    for m in re.finditer(r"""(?:src|href|srcset)=["']([^"']*?/asset\?[^"']+)["']""", page_html):
        out += [html.unescape(x) for x in re.findall(r"(/asset\?[^\s,\"']+)", m.group(1))]
    out += [html.unescape(x) for x in re.findall(r"url\(['\"]?(/asset\?[^)'\"]+)", page_html)]
    return list(dict.fromkeys(out))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8412")
    ap.add_argument("--era", default="before")
    ap.add_argument("--pages", type=int, default=80)
    a = ap.parse_args()
    q = "" if a.era == "before" else "?v=" + a.era
    st, home = get(a.base + "/site/" + q)
    if st != 200:
        sys.exit("home page answered %s" % st)
    home = home.decode("utf-8", "replace")
    pages = ["/site/"]
    for h in re.findall(r'href="(/site/[^"#?]*)"', home):
        if h not in pages:
            pages.append(h)
    pages = pages[:a.pages]
    assets = {}
    for p in pages:
        st, b = get(a.base + p + q)
        if st == 200:
            for u in asset_urls(b.decode("utf-8", "replace")):
                assets[u] = 1
        time.sleep(0.2)
    print("pages read: %d, files wanted: %d" % (len(pages), len(assets)), flush=True)
    for rnd in (1, 2):
        held = 0
        for u in assets:
            st, _b = get(a.base + u)
            held += st == 200
            if rnd == 1:
                time.sleep(0.05)
        print("pass %d: held %d of %d" % (rnd, held, len(assets)), flush=True)
        if held == len(assets):
            break
        if rnd == 1:
            time.sleep(120)


if __name__ == "__main__":
    main()
