#!/usr/bin/env python3
"""Copy what the copy and live jobs have found into the catalogue, so the site can list and sort by it.

    python3 tools/sync.py

Adds to page: title, has_pre, has_post, has_live (a copy of that kind is held), pre_ts, post_ts (the capture really copied),
alias_of (the address whose copy this address shares), n_same (how many addresses share this copy).
Run again whenever more has been copied.
"""
import os, sqlite3, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA

NEW = [("title", "text"), ("has_pre", "int default 0"), ("has_post", "int default 0"), ("has_live", "int default 0"),
       ("pre_ts", "text"), ("post_ts", "text"), ("alias_of", "int"), ("n_same", "int default 1")]


def main():
    u = sqlite3.connect(os.path.join(DATA, "usip.db"), timeout=300)
    cols = {r[1] for r in u.execute("pragma table_info(page)")}
    for name, typ in NEW:
        if name not in cols:
            u.execute("alter table page add column %s %s" % (name, typ))
    c = sqlite3.connect("file:%s?mode=ro" % os.path.join(DATA, "copy.db"), uri=True, timeout=300)
    rows = {(i, w): (st, t, ts, ao, kind) for i, w, st, t, ts, ao, kind in
            c.execute("select id, which, status, title, got_ts, alias_of, kind from copy")}
    live = {}
    if os.path.exists(os.path.join(DATA, "live.db")):
        l = sqlite3.connect("file:%s?mode=ro" % os.path.join(DATA, "live.db"), uri=True)
        for p, t, ts in l.execute("select path, title, max(last_seen) from live_page where status=200 group by path"):
            live[p.lower().rstrip("/") or "/"] = (t, ts)
    # how many addresses share each copy
    same = {}
    for dg, n in u.execute("select dg_pre, count(*) from page where dg_pre is not null group by dg_pre"):
        same[dg] = n
    upd = []
    for pid, path, dg_pre, kind in u.execute("select id, path, dg_pre, kind from page").fetchall():
        pre, post = rows.get((pid, "pre")), rows.get((pid, "post"))

        def resolve(r, which):
            if not r:
                return None
            if r[0] == "alias":
                cr = rows.get((r[3], which))
                return (cr[1], cr[2]) if cr and cr[0] == "done" else None
            return (r[1], r[2]) if r[0] == "done" else None
        a, b = resolve(pre, "pre"), resolve(post, "post")
        lv = live.get(path.lower().rstrip("/") or "/")
        title = (a and a[0]) or (b and b[0]) or (lv and lv[0]) or None
        upd.append((title, 1 if a else 0, 1 if b else 0, 1 if lv else 0, a[1] if a else None, b[1] if b else None,
                    pre[3] if pre and pre[0] == "alias" else None, same.get(dg_pre, 1), pid))
    u.executemany("update page set title=?, has_pre=?, has_post=?, has_live=?, pre_ts=?, post_ts=?, alias_of=?, n_same=? where id=?", upd)
    u.execute("create index if not exists page_title on page(title)")
    u.execute("create table if not exists meta (k text primary key, v text)")
    u.execute("insert or replace into meta values ('synced', ?)", (time.strftime("%Y%m%d%H%M%S", time.gmtime()),))
    u.commit()
    print(u.execute("select sum(has_pre), sum(has_post), sum(has_live), count(*) from page").fetchone())


if __name__ == "__main__":
    main()
