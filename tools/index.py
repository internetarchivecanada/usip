#!/usr/bin/env python3
"""Build search.db: the text of every copied page and PDF (and the live site's pages), for the site's search.

    python3 tools/index.py run       # index what has been copied and not yet indexed; loops until copying is done
    python3 tools/index.py once      # one pass
    python3 tools/index.py recat     # refresh each document's group after the catalogue changed (live site applied)
    python3 tools/index.py status

Pages: title + main content (menus, headers and footers left out). PDFs: pdftotext. An address that shares another's identical
copy is indexed once, under the address whose copy it is.
Tables: doc (full-text), seen(key), titles(id, which, title) for PDFs, which have no <title>.
"""
import os, re, sqlite3, subprocess, sys, tempfile, time
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app"))
from common import DATA
import textlib

PDFTOTEXT = "/opt/homebrew/bin/pdftotext"
NAME = {"pre": "before", "post": "after", "live": "live"}


def log(*a):
    print(time.strftime("%F %T"), *a, flush=True)


def sconn():
    c = sqlite3.connect(os.path.join(DATA, "search.db"), timeout=300)
    c.execute("create virtual table if not exists doc using fts5(title, text, id unindexed, which unindexed, kind unindexed, section unindexed, "
              "cat unindexed, ts unindexed, path unindexed, tokenize='unicode61 remove_diacritics 2')")
    c.execute("create table if not exists seen (key text primary key, chars int, err text)")
    c.execute("create table if not exists titles (id int, which text, title text, primary key (id, which))")
    return c


def extract(job):
    key, kind, file = job
    try:
        b = open(os.path.join(DATA, file), "rb").read()
        if kind == "page":
            title, text = textlib.page_text(b)
            return key, title, text, None
        with tempfile.NamedTemporaryFile(suffix=".pdf", dir=os.path.join(DATA, "tmp") if os.path.isdir(os.path.join(DATA, "tmp")) else None) as f:
            f.write(b)
            f.flush()
            out = subprocess.run([PDFTOTEXT, "-q", "-enc", "UTF-8", "-l", "400", f.name, "-"], capture_output=True, timeout=120).stdout
        text = textlib.clean(out.decode("utf-8", "replace"))[:textlib.MAXCHARS]
        title = next((l.strip() for l in text.split("\n") if 8 <= len(l.strip()) <= 140), "")
        return key, title, text, None
    except Exception as e:
        return key, "", "", ("%s: %s" % (type(e).__name__, e))[:200]


def once(pool=None):
    s = sconn()
    u = sqlite3.connect("file:%s?mode=ro" % os.path.join(DATA, "usip.db"), uri=True, timeout=120)
    c = sqlite3.connect("file:%s?mode=ro" % os.path.join(DATA, "copy.db"), uri=True, timeout=120)
    seen = {r[0] for r in s.execute("select key from seen")}
    meta = {r[0]: r[1:] for r in u.execute("select id, kind, section, cat, path from page")}
    jobs = []
    for id_, which, kind, file, ts in c.execute("select id, which, kind, file, got_ts from copy where status='done' and kind in ('page','pdf')"):
        key = "%d:%s" % (id_, which)
        if key not in seen:
            jobs.append((key, kind, file, ts))
    if os.path.exists(os.path.join(DATA, "live.db")):
        l = sqlite3.connect("file:%s?mode=ro" % os.path.join(DATA, "live.db"), uri=True)
        paths = {(p.lower().rstrip("/") or "/"): i for i, (p,) in ((i, (m[3],)) for i, m in meta.items())}
        for p, file, ts in l.execute("select path, file, max(last_seen) from live_page where status=200 and file is not null group by path"):
            i = paths.get(p.lower().rstrip("/") or "/")
            if i and "%d:live" % i not in seen:
                jobs.append(("%d:live" % i, "page", file, ts))
    if not jobs:
        return 0
    log("indexing %d documents" % len(jobs))
    own = pool is None
    pool = pool or Pool(6)
    n = 0
    work = [(k, kind, f) for k, kind, f, ts in jobs]
    tsd = {k: ts for k, kind, f, ts in jobs}
    for key, title, text, err in pool.imap_unordered(extract, work, chunksize=20):
        id_, which = int(key.split(":")[0]), key.split(":")[1]
        m = meta.get(id_)
        if err or not m or not text.strip():
            s.execute("insert or replace into seen values (?,?,?)", (key, 0, err or "no text"))
        else:
            s.execute("insert into doc(title, text, id, which, kind, section, cat, ts, path) values (?,?,?,?,?,?,?,?,?)",
                      (title, text, id_, NAME[which], m[0], m[1], m[2], tsd[key], m[3]))
            s.execute("insert or replace into seen values (?,?,?)", (key, len(text), None))
            if m[0] != "page" and title:
                s.execute("insert or replace into titles values (?,?,?)", (id_, which, title[:200]))
        n += 1
        if n % 2000 == 0:
            s.commit()
            log("%d indexed" % n)
    s.commit()
    if own:
        pool.close()
    return n


def recat():
    s = sconn()
    u = sqlite3.connect("file:%s?mode=ro" % os.path.join(DATA, "usip.db"), uri=True, timeout=120)
    want = dict(u.execute("select id, cat from page"))
    changes = [(want[id_], rid) for rid, id_, cat in s.execute("select rowid, id, cat from doc")
               if id_ in want and want[id_] != cat]
    s.executemany("update doc set cat=? where rowid=?", changes)
    s.commit()
    log("refreshed groups for", len(changes), "of", len(want), "addresses")


def settle():
    c = sqlite3.connect(os.path.join(DATA, "search.db"), timeout=60)
    c.execute("pragma journal_mode=delete")
    c.close()


def run():
    pool = Pool(6)
    while True:
        n = once(pool)
        left = sqlite3.connect("file:%s?mode=ro" % os.path.join(DATA, "copy.db"), uri=True, timeout=120).execute(
            "select count(*) from copy where status='todo'").fetchone()[0]
        if not n and not left:
            log("copying and indexing are finished")
            settle()
            return
        if not n:
            time.sleep(300)


def status():
    s = sconn()
    log("documents:", s.execute("select count(*) from doc").fetchone()[0], "seen:", s.execute("select count(*), sum(err is not null) from seen").fetchone())


if __name__ == "__main__":
    cmd = sys.argv[1]
    {"run": run, "once": lambda: (once(), settle()), "recat": recat, "status": status}[cmd]()
