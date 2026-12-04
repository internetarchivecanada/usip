#!/usr/bin/env python3
"""Build the catalogue (usip.db) from the pulled capture index (inv.db).

Usage: catalogue.py <inv.db> <usip.db>

One row per address (no ? parameters) that has at least one working (200) capture:
  page(id, urlkey, path, kind, seg1, section, mime, first_ok, last_ok, last_ok_pre, first_ok_post, last_ok_post,
       n_ok_pre, n_ok_post, ver_pre, ver_post, last_seen, first_gone, first_fwd, n_all, dg_pre, dg_post, cat)
  cap(id, ts, st, dg)             every capture of those addresses, any status
`cat` is decided from the captures alone (the live-site step adds the "still there" flag):
  added        no working copy before Jan 20, 2025
  gone_after   a working copy on/after Jan 20, 2025
  gone_before  a not-found copy between the last working copy and Jan 20, 2025
  gone_unknown a working copy before, nothing later that shows which side of Jan 20 it went
"""
import os, sqlite3, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import CUT, mime_group, section_of, seg1
from urllib.parse import urlsplit


def main(invdb, out):
    if os.path.exists(out):
        os.remove(out)
    src = sqlite3.connect(invdb)
    dst = sqlite3.connect(out)
    dst.executescript("""
      pragma journal_mode=off; pragma synchronous=off;
      create table page (id integer primary key, urlkey text unique, path text, kind text, seg1 text, section text, mime text,
        first_ok text, last_ok text, last_ok_pre text, first_ok_post text, last_ok_post text,
        n_ok_pre int, n_ok_post int, ver_pre int, ver_post int, last_seen text, first_gone text, first_fwd text,
        n_all int, dg_pre text, dg_post text, cat text, live int default 0);
      create table cap (id int, ts text, st int, dg text);
    """)
    cur = src.execute("""select u.uid, u.urlkey, u.url, u.mime, c.ts, c.st, c.digest from cap c join url u on u.uid=c.uid
                         where instr(u.urlkey,'?')=0 and u.n_ok>0 order by c.uid, c.ts""")
    rows_p, rows_c = [], []
    n = 0

    def flush():
        dst.executemany("insert into page values (%s)" % ",".join("?" * 24), rows_p)
        dst.executemany("insert into cap values (?,?,?,?)", rows_c)
        rows_p.clear(); rows_c.clear()

    def finish(uid, key, url, mime, caps):
        ok = [c for c in caps if c[1] == 200]
        pre = [c for c in ok if c[0] < CUT]
        post = [c for c in ok if c[0] >= CUT]
        last_ok = ok[-1][0]
        l_pre = pre[-1][0] if pre else None
        l_post = post[-1][0] if post else None
        after = [c for c in caps if c[0] > last_ok]
        first_gone = next((c[0] for c in after if c[1] in (404, 410)), None)
        first_fwd = next((c[0] for c in after if c[1] in (301, 302, 307, 308)), None)
        gone_between = [c for c in caps if l_pre and l_pre < c[0] < CUT and c[1] in (404, 410)]
        if not pre:
            cat = "added"
        elif post:
            cat = "gone_after"
        elif gone_between:
            cat = "gone_before"
        else:
            cat = "gone_unknown"
        path = urlsplit(url).path or "/"
        # the capture's mime is that of the newest working copy; use its group
        rows_p.append((uid, key, path, mime_group(mime), seg1(path), section_of(path), mime, ok[0][0], last_ok, l_pre,
                       post[0][0] if post else None, l_post, len(pre), len(post), len({c[2] for c in pre}),
                       len({c[2] for c in post}), caps[-1][0], first_gone, first_fwd, len(caps),
                       pre[-1][2] if pre else None, post[-1][2] if post else None, cat, 0))
        for ts, st, dg in caps:
            rows_c.append((uid, ts, st, dg[:12]))

    cur_uid = None
    caps = []
    meta = None
    for uid, key, url, mime, ts, st, dg in cur:
        if uid != cur_uid:
            if cur_uid is not None:
                finish(cur_uid, *meta, caps)
                n += 1
                if len(rows_p) >= 20000:
                    flush(); print(n, "addresses", flush=True)
            cur_uid, caps, meta = uid, [], (key, url, mime)
        caps.append((ts, st, dg))
    finish(cur_uid, *meta, caps)
    flush()
    dst.executescript("""create index cap_id on cap(id, ts); create index page_cat on page(cat, kind);
      create index page_sec on page(section, cat); create index page_last on page(last_ok); create index page_path on page(path);""")
    dst.commit()
    for r in dst.execute("select kind, cat, count(*) from page group by 1,2 order by 1,2"):
        print(r)
    print("total", dst.execute("select count(*) from page").fetchone()[0], "caps", dst.execute("select count(*) from cap").fetchone()[0])


if __name__ == "__main__":
    main(*sys.argv[1:3])
