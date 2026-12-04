#!/usr/bin/env python3
"""Load the pulled capture index into SQLite and summarise it per address.

Usage: inventory.py <cdx dir> <out.db>
Tables:
  cap(uid, ts, st, mime, digest, len)   every capture (st 0 = unknown)
  url(uid, urlkey, url, ...)            one row per address, with first/last captures and counts
Captures recorded as "warc/revisit" (same bytes as an earlier capture) take the status and type of the capture
with the same digest at the same address, when the index has one.
"""
import glob, gzip, os, sqlite3, sys

CUT = "20250120000000"  # captures before this are "before January 20, 2025" (UTC)


def rows(cdxdir):
    for path in sorted(glob.glob(os.path.join(cdxdir, "page-*.gz"))):
        with gzip.open(path, "rt", encoding="utf-8", errors="replace") as f:
            for line in f:
                p = line.rstrip("\n").split(" ")
                if len(p) == 7:
                    yield p


def groups(cdxdir):
    key, grp = None, []
    for p in rows(cdxdir):
        if p[0] != key:
            if grp:
                yield key, grp
            key, grp = p[0], []
        grp.append(p)
    if grp:
        yield key, grp


def main():
    cdxdir, out = sys.argv[1], sys.argv[2]
    if os.path.exists(out):
        os.remove(out)
    c = sqlite3.connect(out)
    c.executescript("""
      pragma journal_mode=off; pragma synchronous=off;
      create table cap (uid int, ts text, st int, mime text, digest text, len int);
      create table url (uid integer primary key, urlkey text, url text, n int, n_ok int,
        first_ts text, last_ts text, first_ok text, last_ok text, last_ok_pre text, first_ok_post text,
        last_pre_ts text, last_pre_st int, after_ts text, after_st int, last_st int,
        mime text, len int, digest text, n_ver int);
    """)
    uid = 0
    caps, urls = [], []
    for key, grp in groups(cdxdir):
        uid += 1
        grp.sort(key=lambda p: p[1])
        known = {}
        for p in grp:
            if p[3] != "warc/revisit" and p[4].isdigit():
                known.setdefault(p[5], (int(p[4]), p[3]))
        res = []
        for _, ts, orig, mime, st, dg, ln in grp:
            if st.isdigit():
                s = int(st)
            else:
                s, mime = known.get(dg, (0, mime))
            if mime == "warc/revisit" and dg in known:
                mime = known[dg][1]
            ln = int(ln) if ln.isdigit() else 0
            res.append((ts, s, mime, dg, ln, orig))
            caps.append((uid, ts, s, mime, dg, ln))
        ok = [r for r in res if r[1] == 200]
        first_ok = ok[0][0] if ok else None
        last = ok[-1] if ok else None
        last_ok = last[0] if ok else None
        pre = [r for r in res if r[0] < CUT]
        last_ok_pre = max((r[0] for r in ok if r[0] < CUT), default=None)
        first_ok_post = min((r[0] for r in ok if r[0] >= CUT), default=None)
        after = next((r for r in res if last_ok and r[0] > last_ok and r[1] != 200 and r[1] != 0), None)
        urls.append((uid, key, (last or res[-1])[5], len(res), len(ok), res[0][0], res[-1][0], first_ok, last_ok,
                     last_ok_pre, first_ok_post, pre[-1][0] if pre else None, pre[-1][1] if pre else None,
                     after[0] if after else None, after[1] if after else None, res[-1][1],
                     last[2] if last else res[-1][2], last[4] if last else 0, last[3] if last else None,
                     len(set(r[3] for r in ok))))
        if len(caps) > 200000:
            c.executemany("insert into cap values (?,?,?,?,?,?)", caps)
            c.executemany("insert into url values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", urls)
            caps, urls = [], []
            print(uid, "addresses", flush=True)
    c.executemany("insert into cap values (?,?,?,?,?,?)", caps)
    c.executemany("insert into url values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", urls)
    c.commit()
    c.executescript("create index cap_uid on cap(uid, ts); create index cap_ts on cap(ts); create index url_key on url(urlkey);")
    c.commit()
    print("addresses", uid, "captures", c.execute("select count(*) from cap").fetchone()[0])


if __name__ == "__main__":
    main()
