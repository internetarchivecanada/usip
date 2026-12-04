#!/usr/bin/env python3
"""Copy www.usip.org's pages and documents from the Wayback Machine, exactly as captured.

    python3 tools/copy.py seed      # make the queue from usip.db (run again after a new catalogue; keeps finished work)
    python3 tools/copy.py run       # copy (resumable; launchd job)
    python3 tools/copy.py status

Two copies per address where they exist:
  pre   the newest working (200) capture before January 20, 2025 (UTC)
  post  the newest working capture on or after January 20, 2025
Addresses whose newest working copy is byte-for-byte another address's copy (same Wayback digest: Drupal node numbers and
their aliases, made-up addresses that a crawler built from relative links) are copied once; the others point to it.
Each copy is stored once as raw/<xx>/<digest>.<ext>, unmodified; links are rewritten only when the site serves it.
Checks: gzip bodies are decompressed; a page must look whole (closing tag, not cut at 1 MiB, not a bot-check or error
page); a PDF must end with %%EOF. A copy that fails is replaced by the next newest working capture of the same address.
State: $USIP_DATA/copy.db, table copy.
"""
import gzip, hashlib, os, re, sqlite3, sys, threading, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import CUT, DATA, UA

THREADS = int(os.environ.get("USIP_THREADS", "8"))
MiB = 1 << 20
lock = threading.Lock()
pause_until = 0.0
BAD_TITLES = ("just a moment", "attention required", "access denied", "are you a robot", "403 forbidden", "error 403", "request blocked")


def log(*a):
    print(time.strftime("%F %T"), *a, flush=True)


def conn():
    os.makedirs(DATA, exist_ok=True)
    c = sqlite3.connect(os.path.join(DATA, "copy.db"), timeout=120)
    c.execute("""create table if not exists copy (id int, which text, kind text, path text, ts text, status text default 'todo',
        alias_of int, ord int, tries int default 0, file text, size int, got_ts text, ctype text, title text, note text,
        err text, updated real, primary key (id, which))""")
    c.execute("create index if not exists copy_status on copy(status, ord)")
    return c


def ucon():
    c = sqlite3.connect("file:%s?mode=ro" % os.path.join(DATA, "usip.db"), uri=True, timeout=60)
    c.row_factory = sqlite3.Row
    return c


def seed():
    u, c = ucon(), conn()
    n = {"queued": 0, "alias": 0, "existing": 0}
    rows = u.execute("""select id, path, kind, last_ok_pre, last_ok_post, dg_pre, dg_post, last_ok, n_ok_pre from page
                        where kind in ('page','pdf','document') """).fetchall()
    have = {(r[0], r[1]) for r in c.execute("select id, which from copy")}
    canon = {}
    # canonical address per digest: most captures, then shortest path
    for r in sorted(rows, key=lambda r: (-(r["n_ok_pre"] or 0), len(r["path"]), r["id"])):
        for which, dg in (("pre", r["dg_pre"]), ("post", r["dg_post"])):
            if dg and (r["kind"], which, dg) not in canon:
                canon[(r["kind"], which, dg)] = r["id"]
    ordv = 0
    batch = []
    for r in sorted(rows, key=lambda r: (0 if (r["last_ok_post"] or not r["last_ok_pre"]) else 1 if (r["last_ok_pre"] or "") >= "2021" else 2,
                                         "" if not r["last_ok"] else -int(r["last_ok"][:8]))):
        for which, ts, dg in (("pre", r["last_ok_pre"], r["dg_pre"]), ("post", r["last_ok_post"], r["dg_post"])):
            if not ts:
                continue
            if (r["id"], which) in have:
                n["existing"] += 1
                continue
            cid = canon[(r["kind"], which, dg)]
            ordv += 1
            if cid != r["id"]:
                batch.append((r["id"], which, r["kind"], r["path"], ts, "alias", cid, ordv))
                n["alias"] += 1
            else:
                batch.append((r["id"], which, r["kind"], r["path"], ts, "todo", None, ordv))
                n["queued"] += 1
    c.executemany("insert or ignore into copy(id,which,kind,path,ts,status,alias_of,ord) values (?,?,?,?,?,?,?,?)", batch)
    c.commit()
    print(n)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


opener = urllib.request.build_opener(NoRedirect)


def wb_url(ts, path):
    return "https://web.archive.org/web/%sid_/https://www.usip.org%s" % (ts, urllib.parse.quote(path, safe="/:@!$&'()*+,;=-._~%"))


def fetch(ts, path):
    """(body, capture_ts, content_type). Follows Wayback redirects by hand; reports the capture it really served."""
    global pause_until
    target = wb_url(ts, path)
    for hop in range(6):
        while time.time() < pause_until:
            time.sleep(1)
        req = urllib.request.Request(target, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
        try:
            r = opener.open(req, timeout=180)
        except urllib.error.HTTPError as e:
            if e.code in (301, 302, 307, 308) and e.headers.get("Location"):
                loc = e.headers["Location"]
                target = loc if loc.startswith("http") else "https://web.archive.org" + loc
                continue
            if e.code in (429, 503) or e.code >= 500:
                with lock:
                    pause_until = max(pause_until, time.time() + (90 if e.code == 429 else 20))
            raise
        body = r.read()
        cl = r.headers.get("Content-Length")
        if cl and int(cl) != len(body):
            raise IOError("short read %d of %s" % (len(body), cl))
        m = re.search(r"/web/(\d{14})id_/", r.geturl() or target)
        return body, (m.group(1) if m else ts), r.headers.get("Content-Type", "")
    raise IOError("too many redirects")


def gunzip(b):
    if b[:2] == b"\x1f\x8b":
        try:
            return gzip.decompress(b)
        except Exception:
            pass
    return b


def page_problem(b):
    """None if the body looks like a whole page, else why not."""
    if len(b) < 400:
        return "too short (%d bytes)" % len(b)
    head = b[:3000].lower()
    t = re.search(rb"<title[^>]*>(.*?)</title>", b[:20000], re.S | re.I)
    title = (t.group(1).decode("utf-8", "replace").lower() if t else "")
    if any(x in title for x in BAD_TITLES):
        return "bot-check or error page (%s)" % title.strip()[:40]
    if b"<html" not in head and b"<!doctype" not in head and b"<head" not in head and b"<body" not in head and b"<title" not in head:
        return "not an HTML page"
    tail = b[-4000:].lower()
    if b"</html" not in tail and b"</body" not in tail:
        if len(b) == MiB:
            return "cut at 1 MiB"
        return "no closing tag"
    return None


def pdf_ok(b):
    return b[:4] == b"%PDF" and b"%%EOF" in b[-4096:]


def title_of(b):
    t = re.search(rb"<title[^>]*>(.*?)</title>", b[:50000], re.S | re.I)
    if not t:
        return None
    import html
    return re.sub(r"\s+", " ", html.unescape(t.group(1).decode("utf-8", "replace"))).strip()[:300]


def ext_for(kind, path):
    if kind == "page":
        return "html"
    e = re.sub(r"[?#].*", "", path).rsplit(".", 1)[-1].lower() if "." in path.rsplit("/", 1)[-1] else ""
    return e if re.fullmatch(r"[a-z0-9]{1,5}", e) else ("pdf" if kind == "pdf" else "bin")


def alternatives(u, id_, which, have_ts):
    rows = u.execute("select ts, dg from cap where id=? and st=200 order by ts desc", (id_,)).fetchall()
    out, seen = [], set()
    for ts, dg in rows:
        if (ts < CUT) != (which == "pre") or ts == have_ts or dg in seen:
            continue
        seen.add(dg)
        out.append((ts, dg))
    return out[:4]


def one(row):
    id_, which, kind, path, ts = row
    c = conn()
    u = ucon()
    note = None
    cands = [(ts, None)] + alternatives(u, id_, which, ts)
    last_err = None
    try:
        for k, (cts, _dg) in enumerate(cands):
            try:
                body, got, ctype = fetch(cts, path)
            except urllib.error.HTTPError as e:
                last_err = "HTTP %d" % e.code
                if e.code in (404, 410, 403):
                    continue
                raise
            body = gunzip(body)
            prob = page_problem(body) if kind == "page" else (None if kind != "pdf" or pdf_ok(body) else "PDF is not whole (%d bytes)" % len(body))
            if kind != "page" and ctype.lower().startswith("text/html") and kind in ("pdf", "document"):
                prob = prob or "an HTML page where a file was expected"
            if prob:
                last_err = "%s: %s" % (cts, prob)
                note = (note + "; " if note else "") + "capture %s skipped: %s" % (cts, prob)
                continue
            dg = hashlib.sha1(body, usedforsecurity=False).hexdigest()
            file = os.path.join("raw", dg[:2], "%s.%s" % (dg[:20], ext_for(kind, path)))
            full = os.path.join(DATA, file)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            if not os.path.exists(full):
                tmp = "%s.%d.%d.part" % (full, os.getpid(), threading.get_ident())
                with open(tmp, "wb") as f:
                    f.write(body)
                os.replace(tmp, full)
            if got != cts:
                note = (note + "; " if note else "") + "playback served capture %s for %s" % (got, cts)
            c.execute("update copy set status='done', file=?, size=?, got_ts=?, ctype=?, title=?, note=?, err=null, updated=? where id=? and which=?",
                      (file, len(body), got, ctype[:100], title_of(body) if kind == "page" else None, note, time.time(), id_, which))
            c.commit()
            return
        raise IOError(last_err or "no usable capture")
    except Exception as e:
        err = ("%s: %s" % (type(e).__name__, e))[:300]
        c.execute("update copy set tries=tries+1, err=?, note=?, updated=?, status=case when tries+1>=4 or ? then 'failed' else 'todo' end where id=? and which=?",
                  (err, note, time.time(), 1 if last_err and not err.startswith(("URLError", "HTTPError", "TimeoutError", "IOError", "ConnectionResetError", "RemoteDisconnected")) else 0, id_, which))
        c.commit()
    finally:
        c.close()
        u.close()


def settle(path, wait=20):
    """Leave the database as an ordinary file (not write-ahead-log) once this job is done: the site opens it read-only."""
    if not os.path.exists(path):
        return
    try:
        c = sqlite3.connect(path, timeout=wait)
        c.execute("pragma journal_mode=delete")
        c.close()
    except sqlite3.Error:
        pass


def run():
    c = conn()
    last = 0
    while True:
        rows = c.execute("select id, which, kind, path, ts from copy where status='todo' order by tries, ord limit 400").fetchall()
        if not rows:
            log("queue empty")
            status(c)
            c.close()
            return
        with ThreadPoolExecutor(THREADS) as ex:
            list(ex.map(one, rows))
        if time.time() - last > 300:
            status(c)
            last = time.time()


def status(c=None):
    c = c or conn()
    for kind, which, st, n, b in c.execute("select kind, which, status, count(*), coalesce(sum(size),0) from copy group by 1,2,3 order by 1,2,3"):
        print("  %-9s %-5s %-7s %8s %8.2f GB" % (kind, which, st, "{:,}".format(n), b / 1e9))
    h = c.execute("select count(*) from copy where status='done' and updated > ?", (time.time() - 3600,)).fetchone()[0]
    log("%s copied in the last hour" % "{:,}".format(h))


if __name__ == "__main__":
    {"seed": seed, "run": run, "status": status}[sys.argv[1]]()
