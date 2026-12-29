#!/usr/bin/env python3
"""The live www.usip.org today: list what the site itself lists, copy it, spot-check old addresses.

    python3 tools/live.py crawl     # read the site's own lists (sitemaps + WordPress listing), copy each page and its files
    python3 tools/live.py sample    # request a random sample of old addresses, one at a time, gently
    python3 tools/live.py apply     # write what was found into usip.db (page.live, page.cat)
    python3 tools/live.py status

Copies go to $USIP_DATA/live/raw/<sha1>.<ext>; every distinct version of a page is kept, with the date it was first and
last seen. State: $USIP_DATA/live.db.
The live site answers an address it does not have slowly (about 19 s), so old addresses are never requested in bulk.
"""
import gzip, hashlib, html as htmlmod, json, os, random, re, sqlite3, sys, time, urllib.error, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, HOST, UA, CUT

BASE = "https://" + HOST


def log(*a):
    print(time.strftime("%F %T"), *a, flush=True)


def conn():
    os.makedirs(DATA, exist_ok=True)
    c = sqlite3.connect(os.path.join(DATA, "live.db"), timeout=120)
    c.executescript("""
      create table if not exists live_page (path text, sha1 text, file text, title text, status int, size int, ctype text,
        modified text, first_seen text, last_seen text, primary key (path, sha1));
      create table if not exists live_list (path text primary key, source text, title text, modified text, last_listed text, first_listed text, gone text);
      create table if not exists live_asset (path text primary key, status int, size int, ctype text, file text, fetched text);
      create table if not exists livecheck (path text primary key, grp text, checked text, status int, location text, secs real, note text);
      create table if not exists live_meta (k text primary key, v text);
    """)
    return c


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


opener = urllib.request.build_opener(NoRedirect)


def get(url, timeout=60, follow=0):
    """(status, headers, body) without raising on HTTP errors."""
    for hop in range(follow + 1):
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip", "Accept": "*/*"})
        try:
            r = opener.open(req, timeout=timeout)
            st, hd, body = r.status, r.headers, r.read()
        except urllib.error.HTTPError as e:
            st, hd, body = e.code, e.headers, e.read()
        if hd.get("Content-Encoding") == "gzip":
            try:
                body = gzip.decompress(body)
            except Exception:
                pass
        if st in (301, 302, 307, 308) and hop < follow and hd.get("Location"):
            url = urllib.parse.urljoin(url, hd["Location"])
            continue
        return st, hd, body
    return st, hd, body


def norm_path(u):
    s = urllib.parse.urlsplit(u)
    if s.hostname and s.hostname.lower() not in (HOST, "usip.org"):
        return None
    p = s.path or "/"
    return p


def listed():
    """Addresses the live site lists itself: its sitemaps and its WordPress listing."""
    out = {}
    st, _, b = get(BASE + "/sitemaps.xml")
    subs = re.findall(r"<loc>(.*?)</loc>", b.decode("utf-8", "replace")) if st == 200 else []
    for sm in subs:
        st, _, b = get(sm)
        if st != 200:
            continue
        for loc, mod in re.findall(r"<url>\s*<loc>(.*?)</loc>(?:\s*<lastmod>(.*?)</lastmod>)?", b.decode("utf-8", "replace"), re.S):
            p = norm_path(loc)
            if p:
                out.setdefault(p, {"source": "sitemap", "modified": mod or None, "title": None})
        time.sleep(1)
    for kind in ("pages", "posts"):
        pg = 1
        while True:
            st, hd, b = get("%s/wp-json/wp/v2/%s?per_page=100&page=%d&_fields=link,title,modified_gmt,slug,status" % (BASE, kind, pg))
            if st != 200:
                break
            try:
                items = json.loads(b)
            except ValueError:
                break
            for it in items:
                p = norm_path(it.get("link", ""))
                if p:
                    d = out.setdefault(p, {"source": "wordpress " + kind, "modified": None, "title": None})
                    d["title"] = htmlmod.unescape((it.get("title") or {}).get("rendered") or "") or d["title"]
                    d["modified"] = (it.get("modified_gmt") or "")[:19] or d["modified"]
            if len(items) < 100:
                break
            pg += 1
            time.sleep(1)
    out.setdefault("/", {"source": "home", "modified": None, "title": None})
    return out


ASSET = re.compile(r'''(?:src|href|data-src|poster)\s*=\s*["']([^"']+)["']|url\(\s*["']?([^"')]+)''', re.I)


def title_of(s):
    t = re.search(r"<title[^>]*>(.*?)</title>", s, re.S | re.I)
    return re.sub(r"\s+", " ", htmlmod.unescape(t.group(1))).strip()[:300] if t else None


def save(body, ext):
    h = hashlib.sha1(body, usedforsecurity=False).hexdigest()
    rel = os.path.join("live", "raw", h[:2], "%s.%s" % (h[:20], ext))
    full = os.path.join(DATA, rel)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    if not os.path.exists(full):
        with open(full + ".part", "wb") as f:
            f.write(body)
        os.replace(full + ".part", full)
    return h, rel


def crawl():
    c = conn()
    now = time.strftime("%Y%m%d%H%M%S", time.gmtime())
    items = listed()
    log("the live site lists %d addresses" % len(items))
    for p, d in items.items():
        c.execute("insert or ignore into live_list(path, source, first_listed) values (?,?,?)", (p, d["source"], now))
        c.execute("update live_list set source=?, title=coalesce(?,title), modified=coalesce(?,modified), last_listed=?, gone=null where path=?",
                  (d["source"], d["title"], d["modified"], now, p))
    c.execute("update live_list set gone=? where last_listed<>? and gone is null", (now, now))
    assets = set()
    for p in items:
        st, hd, body = get(BASE + p, timeout=90)
        time.sleep(1)
        ctype = hd.get("Content-Type", "")
        if st != 200 or "html" not in ctype.lower():
            log("page", p, "answered", st, ctype[:30])
            c.execute("insert or replace into live_page(path, sha1, file, title, status, size, ctype, first_seen, last_seen) values (?,?,?,?,?,?,?,coalesce((select first_seen from live_page where path=? and sha1=?),?),?)",
                      (p, "status-%d" % st, None, None, st, len(body), ctype[:80], p, "status-%d" % st, now, now))
            continue
        h, rel = save(body, "html")
        s = body.decode("utf-8", "replace")
        row = c.execute("select 1 from live_page where path=? and sha1=?", (p, h)).fetchone()
        if row:
            c.execute("update live_page set last_seen=? where path=? and sha1=?", (now, p, h))
        else:
            c.execute("insert into live_page values (?,?,?,?,?,?,?,?,?,?)", (p, h, rel, title_of(s), st, len(body), ctype[:80], items[p]["modified"], now, now))
        for a, b2 in ASSET.findall(s):
            u = urllib.parse.urljoin(BASE + p, (a or b2).strip())
            sp = urllib.parse.urlsplit(u)
            if sp.hostname in (HOST, "usip.org") and re.search(r"\.(css|js|png|jpe?g|gif|svg|webp|woff2?|ttf|ico|pdf|mp4|webm)$", sp.path, re.I):
                assets.add(sp.path + (("?" + sp.query) if sp.query and sp.path.endswith((".css", ".js")) else ""))
        c.commit()
    # one more round for files that style sheets pull in
    done = set()
    for rnd in range(3):
        for ap in sorted(assets - done):
            done.add(ap)
            if c.execute("select 1 from live_asset where path=? and status=200", (ap.split("?")[0],)).fetchone():
                continue
            st, hd, body = get(BASE + ap, timeout=90)
            time.sleep(0.5)
            ct = hd.get("Content-Type", "")
            if st == 200:
                rel = os.path.join("live", "assets", ap.split("?")[0].lstrip("/"))
                full = os.path.join(DATA, rel)
                os.makedirs(os.path.dirname(full), exist_ok=True)
                with open(full, "wb") as f:
                    f.write(body)
                c.execute("insert or replace into live_asset values (?,?,?,?,?,?)", (ap.split("?")[0], st, len(body), ct[:80], rel, now))
                if ap.split("?")[0].endswith(".css"):
                    for m in re.findall(r"url\(\s*[\"']?([^\"')]+)", body.decode("utf-8", "replace")):
                        u = urllib.parse.urljoin(BASE + ap, m.strip())
                        sp = urllib.parse.urlsplit(u)
                        if sp.hostname in (HOST, "usip.org") and not m.startswith("data:"):
                            assets.add(sp.path)
            else:
                c.execute("insert or replace into live_asset values (?,?,?,?,?,?)", (ap.split("?")[0], st, len(body), ct[:80], None, now))
        c.commit()
    c.execute("insert or replace into live_meta values ('crawled', ?)", (now,))
    c.commit()
    status()


GROUPS = [("gone_after", "page", 120), ("gone_unknown", "page", 120), ("gone_before", "page", 60), ("gone_after", "pdf", 60),
          ("gone_unknown", "pdf", 60)]


def sample():
    c = conn()
    u = sqlite3.connect("file:%s?mode=ro" % os.path.join(DATA, "usip.db"), uri=True)
    random.seed(20261203)
    picks = []
    for cat, kind, n in GROUPS:
        rows = u.execute("select path from page where cat=? and kind=? and path not like '%?%'", (cat, kind)).fetchall()
        for (p,) in random.sample(rows, min(n, len(rows))):
            picks.append((p, "%s %s" % (cat, kind)))
    # the section front pages and well-known addresses of the old site
    for p in ("/publications", "/experts", "/events", "/blog", "/about", "/about-usip", "/countries-regions", "/research-analysis", "/projects",
              "/press", "/news", "/education-training", "/grants-fellowships", "/visit", "/connect", "/olivebranch", "/peacewatch", "/library",
              "/regions", "/issue-areas", "/people", "/academy", "/sitemap.xml", "/robots.txt", "/rss.xml", "/node/1", "/user/login"):
        picks.append((p, "old section address"))
    done = {r[0] for r in c.execute("select path from livecheck")}
    log("sampling %d addresses (%d done)" % (len(picks), len(done)))
    for p, grp in picks:
        if p in done:
            continue
        t = time.time()
        try:
            st, hd, body = get(BASE + urllib.parse.quote(p, safe="/:@!$&'()*+,;=-._~%"), timeout=90)
            loc = hd.get("Location")
            note = None
        except Exception as e:
            st, loc, note = 0, None, ("%s: %s" % (type(e).__name__, e))[:200]
        c.execute("insert or replace into livecheck values (?,?,?,?,?,?,?)",
                  (p, grp, time.strftime("%Y%m%d%H%M%S", time.gmtime()), st, loc, round(time.time() - t, 1), note))
        c.commit()
        time.sleep(3)
    status()


def files():
    """Ask the live site about every PDF and document address, one HEAD request at a time (about 3 a second).
    Old file addresses are answered quickly (the live site forwards them), unlike old page addresses."""
    c = conn()
    u = sqlite3.connect("file:%s?mode=ro" % os.path.join(DATA, "usip.db"), uri=True)
    paths = [r[0] for r in u.execute("select path from page where kind in ('pdf','document') order by id")]
    done = {r[0] for r in c.execute("select path from livecheck")}
    todo = [p for p in paths if p not in done]
    log("checking %d file addresses (%d done)" % (len(todo), len(done)))
    n = 0
    for p in todo:
        t = time.time()
        try:
            req = urllib.request.Request(BASE + urllib.parse.quote(p, safe="/:@!$&'()*+,;=-._~%"), method="HEAD", headers={"User-Agent": UA})
            try:
                r = opener.open(req, timeout=60)
                st, loc = r.status, r.headers.get("Location")
            except urllib.error.HTTPError as e:
                st, loc = e.code, e.headers.get("Location")
            note = None
        except Exception as e:
            st, loc, note = 0, None, ("%s: %s" % (type(e).__name__, e))[:200]
        c.execute("insert or replace into livecheck values (?,?,?,?,?,?,?)",
                  (p, "file", time.strftime("%Y%m%d%H%M%S", time.gmtime()), st, loc, round(time.time() - t, 1), note))
        n += 1
        if n % 20 == 0:
            c.commit()
        if n % 500 == 0:
            log("%d checked" % n)
        if st in (429, 503):
            time.sleep(60)
        time.sleep(0.3)
    c.commit()
    status()


def apply():
    """Write the live site's list into usip.db: page.live, and page.cat with the live site taken into account."""
    c = conn()
    u = sqlite3.connect(os.path.join(DATA, "usip.db"), timeout=120)
    cols = {r[1] for r in u.execute("pragma table_info(page)")}
    if "base" not in cols:
        u.execute("alter table page add column base text")
        u.execute("update page set base=cat")
    live = {}
    for p, title in c.execute("select path, title from live_list where gone is null"):
        live[p.lower().rstrip("/") or "/"] = p
    n_found = n_new = 0
    u.execute("update page set live=0, cat=base")
    for pid, path, base in u.execute("select id, path, base from page").fetchall():
        key = path.lower().rstrip("/") or "/"
        if key in live:
            u.execute("update page set live=1 where id=?", (pid,))
            n_found += 1
    for (p,) in c.execute("select path from livecheck where status=200 and grp='file'").fetchall():
        u.execute("update page set live=1 where path=? and kind in ('pdf','document')", (p,))
    # live addresses the Wayback Machine never saw working: add them as pages of their own
    have = {(r[0].lower().rstrip("/") or "/") for r in u.execute("select path from page where kind='page'")}
    for key, p in live.items():
        if key not in have:
            u.execute("""insert into page(urlkey, path, kind, seg1, section, mime, first_ok, last_ok, last_ok_pre, first_ok_post, last_ok_post, n_ok_pre,
                         n_ok_post, ver_pre, ver_post, last_seen, n_all, base, cat, live) values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,1)""",
                      ("org,usip)" + p.lower(), p, "page", p.strip("/").split("/")[0].lower(), "Live site pages", "text/html", None, None, None, None,
                       None, 0, 0, 0, 0, None, 0, "added", "added"))
            n_new += 1
    # final category
    u.execute("""update page set cat = case
        when live=1 and last_ok_pre is not null then 'kept'
        when live=1 then 'new_live'
        when last_ok_pre is null then 'new_gone'
        else base end""")
    u.commit()
    for r in u.execute("select kind, cat, count(*) from page where kind='page' group by 1,2"):
        print(r)
    log("live addresses matched to catalogue rows: %d; added as new rows: %d" % (n_found, n_new))


def status():
    c = conn()
    print("listed:", c.execute("select count(*), sum(gone is null) from live_list").fetchone())
    print("pages:", c.execute("select count(*), count(distinct path) from live_page where status=200").fetchone(),
          "assets:", c.execute("select count(*), sum(status=200) from live_asset").fetchone())
    for r in c.execute("select grp, status, count(*), round(avg(secs),1) from livecheck group by 1,2 order by 1,2"):
        print("  ", r)


if __name__ == "__main__":
    {"crawl": crawl, "sample": sample, "files": files, "apply": apply, "status": status}[sys.argv[1]]()
