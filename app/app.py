"""USIP.org, Rebuilt: www.usip.org from the Wayback Machine and the live web, with what was online before January 20, 2025,
what has gone since, what was added since, and everything that was ever there.

Every saved page is shown as the Wayback Machine captured it; only links are rewritten as it is served, and a bar is
added saying what the copy is. Flask, served under a path prefix (X-Forwarded-Prefix).
"""
import csv, difflib, html as htmlmod, io, json, os, re, sqlite3, threading, time, urllib.parse
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from flask import Flask, Response, abort, redirect, render_template, request, send_file, stream_with_context, url_for
from markupsafe import Markup, escape
import assets
import radial
import textlib

DATA = os.environ.get("USIP_DATA", "/opt/services/usip/data")
HOST = "www.usip.org"
CUT = "20250120000000"
WB = "https://web.archive.org/web/"
PER = 40
FILE_KINDS = ("page", "pdf", "document")

app = Flask(__name__)


class Prefix:
    def __init__(self, wsgi):
        self.wsgi = wsgi

    def __call__(self, env, start):
        p = env.get("HTTP_X_FORWARDED_PREFIX", "")
        if p:
            env["SCRIPT_NAME"] = p.rstrip("/")
        return self.wsgi(env, start)


app.wsgi_app = Prefix(app.wsgi_app)
_local = threading.local()


# ---------------------------------------------------------------- data
def _open(name, extra=()):
    path = os.path.join(DATA, name)
    c = sqlite3.connect("file:%s?mode=ro" % path, uri=True, check_same_thread=False, timeout=15)
    c.row_factory = sqlite3.Row
    for alias, other in extra:
        if os.path.exists(os.path.join(DATA, other)):
            c.execute("attach database ? as %s" % alias, ("file:%s?mode=ro" % os.path.join(DATA, other),))
    return c


def db():
    c = getattr(_local, "u", None)
    if c is None:
        c = _local.u = _open("usip.db", (("cp", "copy.db"), ("lv", "live.db")))
    return c


def sdb():
    c = getattr(_local, "s", None)
    if c is None and os.path.exists(os.path.join(DATA, "search.db")):
        c = _local.s = _open("search.db")
    return c


# ---------------------------------------------------------------- words
CATS = {
    "kept": ("On the live site today", "kept",
             "This address is on the live site today, and it had a working copy before January 20, 2025. The page may have changed: compare the copies."),
    "gone_after": ("Gone since Jan 20, 2025", "gone",
                   "The Wayback Machine saved a working copy on or after January 20, 2025, and this address is not on the live site today."),
    "gone_unknown": ("Not on the live site · removal not dated", "unknown",
                     "This address had a working copy before January 20, 2025 and is not on the live site today. No saved copy shows whether it was still online on January 20, 2025 or when it came down."),
    "gone_before": ("Gone before Jan 20, 2025", "earlier",
                    "The Wayback Machine saved a working copy of this address, then later saw it not found, and that was before January 20, 2025. It is not on the live site today."),
    "new_live": ("Added since Jan 20, 2025 · on the live site", "added",
                 "The Wayback Machine's first working copy of this address is from on or after January 20, 2025, and the live site lists it today."),
    "new_gone": ("Added since Jan 20, 2025 · no longer on the live site", "addedgone",
                 "The Wayback Machine's first working copy of this address is from on or after January 20, 2025. It is not on the live site today."),
}
SHOW = {
    "before": ("Online before Jan 20, 2025", ("kept", "gone_after", "gone_unknown", "gone_before")),
    "kept": ("Still on the live site", ("kept",)),
    "removed": ("Gone since Jan 20, 2025", ("gone_after",)),
    "undated": ("Not on the live site, removal not dated", ("gone_unknown",)),
    "earlier": ("Gone before Jan 20, 2025", ("gone_before",)),
    "added": ("Added since Jan 20, 2025", ("new_live", "new_gone")),
    "all": ("Everything ever online", tuple(CATS)),
}
TYPES = {
    "docs": ("Pages and documents", ("page", "pdf", "document")),
    "page": ("Web pages", ("page",)),
    "pdf": ("PDF files", ("pdf",)),
    "image": ("Images", ("image",)),
    "media": ("Audio and video", ("audio", "video")),
    "other": ("Other files", ("other", "asset")),
    "all": ("Every kind", ("page", "pdf", "document", "image", "audio", "video", "other", "asset")),
}
KIND_LABEL = {"page": "Web page", "pdf": "PDF", "document": "Document", "image": "Image", "audio": "Audio", "video": "Video",
              "other": "File", "asset": "Site file"}
MO = ["", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def fmt_ts(ts, short=True):
    if not ts or len(ts) < 8:
        return ""
    return "%s %d, %s" % (MO[int(ts[4:6])][:3] if short else MO[int(ts[4:6])], int(ts[6:8]), ts[:4])


def fmt_pacific(ts):
    """A UTC timestamp as a date in Pacific time (where the studio is)."""
    if not ts or len(ts) < 14:
        return fmt_ts(ts, False)
    t = datetime.strptime(ts[:14], "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc).astimezone(ZoneInfo("America/Los_Angeles"))
    return "%s %d, %d" % (MO[t.month], t.day, t.year)


def fmt_long(ts):
    if not ts or len(ts) < 14:
        return fmt_ts(ts, False)
    return "%s, %s:%s UTC" % (fmt_ts(ts, False), ts[8:10], ts[10:12])


app.jinja_env.filters["d"] = fmt_ts
app.jinja_env.filters["dl"] = fmt_long
app.jinja_env.filters["dp"] = fmt_pacific
app.jinja_env.filters["n"] = lambda x: "{:,}".format(x) if isinstance(x, int) else x
app.jinja_env.filters["unq"] = lambda p: urllib.parse.unquote(p or "")
app.jinja_env.filters["nt"] = textlib.nice_title
app.jinja_env.globals.update(CATS=CATS, SHOW=SHOW, TYPES=TYPES, KIND_LABEL=KIND_LABEL)


def updated():
    r = None
    try:
        r = db().execute("select v from meta where k='synced'").fetchone()
    except sqlite3.Error:
        pass
    ts = r[0] if r else time.strftime("%Y%m%d%H%M%S", time.gmtime())
    t = datetime.strptime(ts, "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc).astimezone(ZoneInfo("America/Los_Angeles"))
    return t.isoformat(timespec="minutes"), t.strftime("%B %-d, %Y, %-I:%M %p %Z")


@app.context_processor
def ctx():
    iso, txt = updated()
    return dict(updated_iso=iso, updated_txt=txt)


# ---------------------------------------------------------------- addresses
PATH_SAFE = "/:@!$&'()*+,;=-._~"


def key_of(path):
    p = "/" + path.lstrip("/")
    return "org,usip)" + urllib.parse.quote(urllib.parse.unquote(p), safe=PATH_SAFE).lower()


def find(path):
    """The catalogue row for an address, trying the usual variants (trailing slash, index.php prefix)."""
    base = "/" + path.lstrip("/")
    cands = [base]
    cands.append(base[:-1] if base.endswith("/") and len(base) > 1 else base + "/")
    if not base.startswith("/index.php"):
        cands.append("/index.php" + base)
    for p in cands:
        r = db().execute("select * from page where urlkey=?", (key_of(p),)).fetchone()
        if r:
            return r
    return None


def orig_url(row):
    return "https://" + HOST + (row["path"] if row else "/")


def wb_calendar(row):
    return "https://web.archive.org/web/*/" + orig_url(row)


def wb_copy(ts, row, flavor=""):
    return "%s%s%s/%s" % (WB, ts, flavor, orig_url(row))


def counts():
    """Headline numbers (cached for a minute)."""
    c = getattr(_local, "counts", None)
    if c and time.time() - c[0] < 60:
        return c[1]
    out = {}
    for tk, (_, kinds) in TYPES.items():
        q = "select cat, count(*) from page where kind in (%s) group by cat" % ",".join("?" * len(kinds))
        out[tk] = {cat: n for cat, n in db().execute(q, kinds)}
    _local.counts = (time.time(), out)
    return out


def total_for(tk, show):
    cs = counts()[tk]
    return sum(cs.get(c, 0) for c in SHOW[show][1])


app.jinja_env.globals.update(total_for=total_for, counts=counts)


# ---------------------------------------------------------------- home
@app.route("/")
def home():
    cs = counts()["docs"]
    by_year = db().execute("""select substr(last_ok,1,4) y, count(*) n from page where kind in ('page','pdf','document')
                              and last_ok is not null and cat not in ('kept','new_live') group by y order by y""").fetchall()
    secs = db().execute("""select section, count(*) n, sum(cat='gone_after') g, sum(cat in ('new_live','new_gone')) a
                           from page where kind in ('page','pdf','document') group by section order by n desc""").fetchall()
    return render_template("home.html", cs=cs, by_year=by_year, secs=secs, lv=live_info(),
                           fates=home_fates(cs), chart=home_chart(by_year), doors=home_doors())


HOME_FATES = (("removed", "gone_after", "gone", "Saved on or after January 20, 2025, and not on the live site today."),
              ("undated", "gone_unknown", "unknown", "Online before January 20, 2025; no saved copy shows when each came down."),
              ("earlier", "gone_before", "earlier", "Saved working, then saved as not found, all before January 20, 2025."),
              ("kept", "kept", "kept", "Online before January 20, 2025, and the live site lists the same address today. The page may have changed."))


def home_fates(cs):
    """The four groups that make up "Online before Jan 20, 2025" (SHOW['before']), each with its share of that total."""
    assert {f[1] for f in HOME_FATES} == set(SHOW["before"][1])
    total = sum(cs.get(cat, 0) for _, cat, _, _ in HOME_FATES)
    out = []
    for show, cat, cls, text in HOME_FATES:
        n = cs.get(cat, 0)
        p = 100 * n / total if total else 0
        out.append({"show": show, "cls": cls, "label": SHOW[show][0], "text": text, "n": n,
                    "pct": ("%.3f%%" if 0 < p < 0.1 else "%.1f%%") % p})
    return out


def home_chart(by_year):
    """Scale and labels for the chart of last working copies by year: gridlines every 10,000 up to a round top, the value
    written over each year that stands above both its neighbours, and the place of the January 20, 2025 line."""
    ns = [r["n"] for r in by_year]
    top = max(10000, -(-max(ns, default=0) // 10000) * 10000)
    labelled = set()
    for i, n in enumerate(ns):
        left, right = (ns[i - 1] if i else 0), (ns[i + 1] if i + 1 < len(ns) else 0)
        if n >= 0.2 * max(ns) and n > left and n > right:
            labelled.add(by_year[i]["y"])
    post = [i for i, r in enumerate(by_year) if r["y"] >= CUT[:4]]
    return {"top": top, "grid": list(range(10000, top, 10000)), "labelled": labelled, "cut": post[0] if post else None}


def home_doors():
    """Dates of the three copies of the old home page that the home page's pictures link to."""
    row = find("/")
    return {name: c[1] for name, c in copy_rows(row).items()} if row else {}


def live_info():
    try:
        r = db().execute("select max(last_listed) t, count(*) n from lv.live_list where gone is null").fetchone()
        return {"read": r["t"], "n": r["n"]}
    except sqlite3.Error:
        return {"read": None, "n": 0}


# ---------------------------------------------------------------- browse
def filters():
    show = request.args.get("show", "before")
    show = show if show in SHOW else "before"
    tk = request.args.get("type", "docs")
    tk = tk if tk in TYPES else "docs"
    sec = request.args.get("section", "")
    year = request.args.get("year", "")
    year = year if re.fullmatch(r"\d{4}", year or "") else ""
    q = (request.args.get("q") or "").strip()[:200]
    sort = request.args.get("sort", "last")
    sort = sort if sort in ("last", "first", "path", "title") else "last"
    return show, tk, sec, year, q, sort


def where_for(show, tk, sec, year, q, args):
    cats, kinds = SHOW[show][1], TYPES[tk][1]
    w = ["cat in (%s)" % ",".join("?" * len(cats)), "kind in (%s)" % ",".join("?" * len(kinds))]
    args += list(cats) + list(kinds)
    w.append("(alias_of is null)")  # an address that shares another's identical copy is listed under that one
    if sec:
        w.append("section=?")
        args.append(sec)
    if year:
        w.append("substr(last_ok,1,4)=?")
        args.append(year)
    if q:
        w.append("(path like ? escape '\\' or title like ? escape '\\')")
        like = "%" + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        args += [like, like]
    return " and ".join(w)


ORDER = {"last": "last_ok desc, id", "first": "first_ok desc, id", "path": "lower(path), id", "title": "lower(coalesce(title, path)), id"}


@app.route("/browse")
def browse():
    show, tk, sec, year, q, sort = filters()
    page = max(1, min(2000, request.args.get("page", 1, type=int) or 1))
    args = []
    w = where_for(show, tk, sec, year, q, args)
    total = db().execute("select count(*) from page where " + w, args).fetchone()[0]
    rows = db().execute("select * from page where %s order by %s limit ? offset ?" % (w, ORDER[sort]), args + [PER, (page - 1) * PER]).fetchall()
    a2, a3 = [], []
    w2 = where_for(show, tk, "", year, q, a2)
    secs = db().execute("select section, count(*) n from page where %s group by section order by n desc" % w2, a2).fetchall()
    w3 = where_for(show, tk, sec, "", q, a3)
    years = db().execute("select substr(last_ok,1,4) y, count(*) n from page where %s group by y order by y desc" % w3, a3).fetchall()
    return render_template("browse.html", rows=rows, total=total, page=page, per=PER, show=show, tk=tk, sec=sec, year=year, q=q, sort=sort,
                           secs=secs, years=years, qs=lambda **kw: url_for("browse", **{**dict(show=show, type=tk, section=sec, year=year, q=q, sort=sort), **kw}))


@app.route("/export.csv")
def export():
    show, tk, sec, year, q, sort = filters()
    args = []
    w = where_for(show, tk, sec, year, q, args).replace("(alias_of is null)", "1=1")

    def gen():
        buf = io.StringIO()
        wr = csv.writer(buf)
        wr.writerow(["address", "title", "kind", "section", "status", "first_working_copy", "last_working_copy_before_2025-01-20",
                     "first_working_copy_on_or_after_2025-01-20", "last_working_copy", "working_copies_before", "working_copies_after",
                     "first_not_found_copy_after_last_working", "on_live_site_today", "history_page", "wayback_calendar"])
        yield buf.getvalue(); buf.seek(0); buf.truncate()
        cur = db().execute("select * from page where %s order by path" % w, args)
        for r in cur:
            wr.writerow([orig_url(r), r["title"] or "", KIND_LABEL.get(r["kind"], r["kind"]), r["section"], CATS[r["cat"]][0],
                         r["first_ok"] or "", r["last_ok_pre"] or "", r["first_ok_post"] or "", r["last_ok"] or "", r["n_ok_pre"], r["n_ok_post"],
                         r["first_gone"] or "", "yes" if r["live"] else "no",
                         request.host_url.rstrip("/") + url_for("history", path=r["path"].lstrip("/")), wb_calendar(r)])
            if buf.tell() > 60000:
                yield buf.getvalue(); buf.seek(0); buf.truncate()
        yield buf.getvalue()
    return Response(stream_with_context(gen()), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=usip-%s-%s.csv" % (show, tk)})


# ---------------------------------------------------------------- search
def fts_query(q):
    terms = []
    for w in re.findall(r"[\w'-]+", q, re.U)[:12]:
        w = w.replace('"', "")
        terms.append('"%s"*' % w if len(w) >= 3 else '"%s"' % w)
    return " ".join(terms)


@app.route("/search")
def search():
    show, tk, sec, year, q, sort = filters()
    show = request.args.get("show", "all")
    show = show if show in SHOW else "all"
    page = max(1, min(100, request.args.get("page", 1, type=int) or 1))
    rows, total, failed = [], 0, False
    ready = bool(sdb())
    if q and ready:
        cats = SHOW[show][1]
        w = ["doc match ?", "cat in (%s)" % ",".join("?" * len(cats))]
        a = [fts_query(q)] + list(cats)
        if sec:
            w.append("section=?"); a.append(sec)
        ws = " and ".join(w)
        try:
            total = sdb().execute("select count(*) from doc where " + ws, a).fetchone()[0]
            rows = sdb().execute("select id, which, kind, title, cat, section, ts, path, snippet(doc, 1, char(1), char(2), ' … ', 26) s from doc "
                                 "where %s order by bm25(doc, 8.0, 1.0) limit ? offset ?" % ws, a + [PER, (page - 1) * PER]).fetchall()
        except sqlite3.OperationalError:
            rows, total, failed = [], 0, True
    snip = lambda s: Markup(str(escape(re.sub(r"\s+", " ", s))).replace("\x01", "<mark>").replace("\x02", "</mark>"))
    go = "site" if request.args.get("go") == "site" else ""   # results opened inside the rebuilt site rather than the plain viewer
    return render_template("search.html", q=q, show=show, sec=sec, rows=rows, total=total, page=page, per=PER, ready=ready, failed=failed, snip=snip, go=go,
                           secs=[r[0] for r in db().execute("select section from page group by section order by count(*) desc")]), (503 if failed else 200)


# ---------------------------------------------------------------- one address
def year_cells(pid):
    rows = db().execute("select substr(ts,1,4) y, st, count(*) n from cap where id=? group by y, st", (pid,)).fetchall()
    yrs = {}
    for r in rows:
        d = yrs.setdefault(r["y"], {"ok": 0, "gone": 0, "fwd": 0, "blocked": 0, "other": 0})
        st = r["st"]
        k = "ok" if st == 200 else "gone" if st in (404, 410) else "fwd" if st in (301, 302, 307, 308) else "blocked" if st in (401, 403, 429) else "other"
        d[k] += r["n"]
    if not yrs:
        return []
    lo, hi = min(yrs), max(max(yrs), "2026")
    return [(str(y), yrs.get(str(y), {})) for y in range(int(lo), int(hi) + 1)]


@app.route("/history/", defaults={"path": ""})
@app.route("/history/<path:path>")
def history(path):
    row = find(path)
    if not row:
        # a live-only address that has no catalogue row, or something never saved
        return render_template("missing.html", path="/" + path), 404
    pid = row["id"]
    versions = db().execute("""select dg, min(ts) a, max(ts) b, count(*) n from cap where id=? and st=200 group by dg order by min(ts)""", (pid,)).fetchall()
    skipped = 0
    if len(versions) > 60:
        skipped = len(versions) - 50
        versions = versions[:10] + versions[-40:]
    other = db().execute("select st, count(*) n, min(ts) a, max(ts) b from cap where id=? and st<>200 group by st order by n desc", (pid,)).fetchall()
    same = []
    if row["dg_pre"] and (row["n_same"] or 1) > 1:
        same = db().execute("select path from page where dg_pre=? and id<>? order by length(path), path limit 30", (row["dg_pre"], pid)).fetchall()
    head = row["alias_of"]
    canon = db().execute("select path from page where id=?", (head,)).fetchone() if head else None
    lc = None
    try:
        lc = db().execute("select * from lv.livecheck where path=?", (row["path"],)).fetchone()
    except sqlite3.Error:
        pass
    live_read = live_info()["read"]
    parent = row["path"].rsplit("/", 1)[0] if row["path"].count("/") > 1 else ""
    return render_template("history.html", r=row, versions=versions, skipped=skipped, other=other, cells=year_cells(pid), same=same, canon=canon, lc=lc,
                           live_read=live_read, orig=orig_url(row), cal=wb_calendar(row), parent=parent,
                           can_compare=bool((row["has_pre"] and (row["has_post"] or row["has_live"])) or (row["has_post"] and row["has_live"])),
                           copies=copy_options(row))


def copy_rows(row):
    """The copies we hold for an address, as {'before': (file, ts, ctype), 'after': ..., 'live': ...}."""
    out = {}
    pid = row["id"]
    for which, name in (("pre", "before"), ("post", "after")):
        r = db().execute("select * from cp.copy where id=? and which=?", (pid, which)).fetchone()
        if r and r["status"] == "alias":
            r = db().execute("select * from cp.copy where id=? and which=?", (r["alias_of"], which)).fetchone()
        if r and r["status"] == "done" and r["file"]:
            out[name] = (os.path.join(DATA, r["file"]), r["got_ts"], r["ctype"] or "")
    try:
        key = row["path"].lower().rstrip("/") or "/"
        lp = db().execute("select p.* from lv.live_page p where lower(rtrim(p.path,'/')) in (?, ?) and p.status=200 order by p.last_seen desc limit 1",
                          (key, "" if key == "/" else key)).fetchone()
        if not lp and key == "/":
            lp = db().execute("select p.* from lv.live_page p where p.path='/' and p.status=200 order by p.last_seen desc limit 1").fetchone()
        if lp and lp["file"]:
            out["live"] = (os.path.join(DATA, lp["file"]), lp["last_seen"], lp["ctype"] or "text/html")
    except sqlite3.Error:
        pass
    return out


def copy_options(row):
    return copy_rows(row)


# ---------------------------------------------------------------- showing a copy
TAG = re.compile(r"<([a-zA-Z][\w:-]*)((?:\s+[^<>]*?)?)\s*(/?)>", re.S)
ATTR = re.compile(r"""([a-zA-Z_:][\w:.-]*)(\s*=\s*)("([^"]*)"|'([^']*)'|[^\s"'>]+)""", re.S)
CSSURL = re.compile(r"""url\(\s*(["']?)([^"')]+)\1\s*\)""", re.I)
SKIP = ("#", "mailto:", "tel:", "javascript:", "data:", "sms:")
SUBRES = {"img": "im_", "source": "im_", "video": "im_", "audio": "id_", "embed": "id_", "track": "id_", "input": "im_"}


def decode(b, ctype=""):
    m = re.search(r"charset=([\w-]+)", ctype or "", re.I) or re.search(rb'<meta[^>]+charset=["\']?([\w-]+)', b[:3000], re.I)
    enc = m.group(1) if m else "utf-8"
    if isinstance(enc, bytes):
        enc = enc.decode("ascii", "ignore")
    try:
        return b.decode(enc, "replace")
    except LookupError:
        return b.decode("utf-8", "replace")


SEARCH_NAMES = re.compile(r"(?i)^(site_keywords|keys|keywords?|search_block_form|search|search_api_fulltext|query|q|s|edit-search.*)$")


def make_rewriter(row, ts, v, mode="view"):
    """Rewrites a saved page's links so they stay inside this site.
    mode "view": the plain copy viewer (/view/). mode "site": the rebuilt-site browser (/site/), where the old site's own
    menus work and a link to an address we hold nothing for carries the date of the page it was on."""
    page_url = orig_url(row)
    vq = "" if v == "before" else "v=" + v
    seen = {}

    def known(path):
        """Do we hold a copy for this address (any kind)? Cached for the page being rewritten."""
        if path not in seen:
            r = find(urllib.parse.unquote(path or "/"))
            seen[path] = bool(r and (r["has_pre"] or r["has_post"] or r["has_live"] or r["alias_of"]))
        return seen[path]

    def nav(u):
        u = u.strip()
        if mode == "site" and u.lower().startswith("javascript:"):
            return "#"
        if not u or u.startswith(SKIP):
            return u
        absu = urllib.parse.urljoin(page_url, u)
        s = urllib.parse.urlsplit(absu)
        h = (s.hostname or "").lower()
        if h in (HOST, "usip.org"):
            if s.query:
                return "%s%s/%s" % (WB, ts, absu)  # an address with ? parameters: we hold no copy, the Wayback Machine may
            if mode == "site":
                out = request.script_root + "/site" + (s.path or "/")
                q = [x for x in (vq, "" if known(s.path) else "t=" + ts) if x]
                if q:
                    out += "?" + "&".join(q)
                if s.fragment:
                    out += "#" + s.fragment
                return out
            out = request.script_root + "/view" + (s.path or "/")
            q = [x for x in (vq, "t=" + ts if v != "live" else "") if x]
            if q:
                out += "?" + "&".join(q)
            if s.fragment:
                out += "#" + s.fragment
            return out
        return absu

    def sub(u, flavor):
        u = u.strip()
        if not u or u.startswith(SKIP):
            return u
        absu = urllib.parse.urljoin(page_url, u)
        s = urllib.parse.urlsplit(absu)
        h = (s.hostname or "").lower()
        if v == "live":
            if h in (HOST, "usip.org"):
                if live_asset_exists(s.path):
                    return request.script_root + "/live-asset" + s.path
                return absu
            return absu
        if mode == "site" and flavor in assets.FLAVORS and urllib.parse.urlsplit(absu).scheme in ("http", "https") \
                and assets.valid(ts, flavor, absu):
            return assets.asset_url(DATA, request.script_root, ts, flavor, absu)  # our own copy once we hold it, else the Wayback Machine's
        return "%s%s%s/%s" % (WB, ts, flavor, absu)

    def css_urls(txt, base_flavor="im_"):
        return CSSURL.sub(lambda m: "url(" + m.group(1) + sub(m.group(2), base_flavor) + m.group(1) + ")", txt)

    def tag(m):
        name, attrs, close = m.group(1).lower(), m.group(2), m.group(3)
        if name in ("base",):
            return ""
        if name == "meta" and re.search(r'http-equiv\s*=\s*["\']?refresh', attrs, re.I):
            return ""
        if name == "script":
            if re.search(r'type\s*=\s*["\']application/(ld\+)?json', attrs, re.I):
                return m.group(0)
            return "<script type=\"text/plain\" data-removed=\"1\"%s>" % ""
        rel = ""
        if name == "link":
            rm = re.search(r'rel\s*=\s*["\']?([^"\'>]+)', attrs, re.I)
            rel = rm.group(1).lower() if rm else ""

        def one(am):
            k, eq, raw = am.group(1), am.group(2), am.group(3)
            val = am.group(4) if am.group(4) is not None else am.group(5) if am.group(5) is not None else raw
            kl = k.lower()
            if kl in ("integrity", "crossorigin", "nonce"):
                return ""
            if mode == "site" and name == "li" and kl == "role" and (val or "").strip().lower() == "presentation":
                return ""  # a list item must stay a list item: the old pager's "…" item had this role, which breaks the list
            if mode == "site" and kl.startswith("on"):
                return ""  # no inline event handlers from the old site
            if mode == "site" and name == "input" and kl == "name" and SEARCH_NAMES.match(val or ""):
                return 'name="q"'
            if kl == "style":
                return "%s%s\"%s\"" % (k, eq, css_urls(val).replace('"', "&quot;"))
            if kl in ("href", "src", "action", "poster", "data-src", "data") and val:
                if name in ("a", "area"):
                    new = nav(val) if kl == "href" else val
                elif name == "link":
                    if "stylesheet" in rel:
                        new = sub(val, "cs_")
                    elif any(x in rel for x in ("icon", "preload", "image_src", "apple-touch")):
                        new = sub(val, "im_")
                    else:
                        new = nav(val) if kl == "href" and not rel.startswith(("canonical", "alternate", "shortlink", "next", "prev")) else val
                        if rel.startswith(("canonical", "shortlink")):
                            return ""
                elif name == "form":
                    # the rebuilt site's search boxes go to this site's own search; any other form does nothing
                    new = (request.script_root + "/search") if mode == "site" and kl == "action" else "#"
                elif name in ("iframe", "frame"):
                    new = val
                    if mode == "site":
                        fu = urllib.parse.urljoin(page_url, val)
                        new = ("%s%sif_/%s" % (WB, ts, fu)) if (urllib.parse.urlsplit(fu).hostname or "").lower() in (HOST, "usip.org") else fu
                elif name == "script":
                    return ""
                else:
                    new = sub(val, SUBRES.get(name, "id_"))
                return "%s%s\"%s\"" % (k, eq, htmlmod.escape(htmlmod.unescape(new), quote=True))
            if kl in ("srcset", "data-srcset") and val:
                parts = []
                for p in val.split(","):
                    p = p.strip().split()
                    if p:
                        parts.append(" ".join([sub(p[0], "im_")] + p[1:]))
                return "%s%s\"%s\"" % (k, eq, ", ".join(parts))
            return am.group(0)
        new_attrs = ATTR.sub(one, attrs)
        if name == "img" and re.search(r'\bdata-src\s*=', new_attrs, re.I):
            ds = re.search(r'data-src\s*=\s*"([^"]*)"', new_attrs)
            if ds and not re.search(r'\ssrc\s*=\s*"(?!data:)[^"]+"', " " + new_attrs):
                new_attrs = re.sub(r'\ssrc\s*=\s*"[^"]*"', "", new_attrs) + ' src="%s"' % ds.group(1)
        out = "<%s%s%s>" % (m.group(1), new_attrs, (" /" if close else ""))
        if mode == "site" and name == "form":
            out += '<input type="hidden" name="go" value="site">'  # search results then open inside the rebuilt site
        return out

    def rewrite(s):
        s = re.sub(r"(?is)<script\b[^>]*>.*?</script>", lambda m: m.group(0) if re.search(r'type\s*=\s*["\']application/(ld\+)?json', m.group(0)[:200], re.I) else "", s)
        s = re.sub(r"(?is)<style\b([^>]*)>(.*?)</style>", lambda m: "<style%s>%s</style>" % (m.group(1), css_urls(m.group(2), "im_")), s)
        s = re.sub(r"(?is)<noscript\b[^>]*>(.*?)</noscript>", "", s)
        if mode == "site":
            s = re.sub(r"(?is)<iframe\b([^>]*)>.*?</iframe>|<iframe\b([^>]*)/>", video_link, s)
        return TAG.sub(tag, s)

    def video_link(m):
        """A saved video frame becomes a plain link to the video: the frame would replay the old site's trackers and run the
        video host's player inside this page. Frames that are not videos are left for tag() to rewrite."""
        attrs = m.group(1) or m.group(2) or ""
        sm = re.search(r'\bsrc\s*=\s*(?:"([^"]*)"|\'([^\']*)\')', attrs, re.I)
        if not sm:
            return m.group(0)
        src = urllib.parse.urljoin(page_url, htmlmod.unescape(sm.group(1) or sm.group(2)))
        sp = urllib.parse.urlsplit(src)
        h = (sp.hostname or "").lower()
        target = ""
        if h in (HOST, "usip.org") and sp.path.rstrip("/") == "/media/oembed":
            target = (urllib.parse.parse_qs(sp.query).get("url") or [""])[0]
            target = re.sub(r"[&;]amp;.*$|&feature=.*$", "", target)
        elif h in ("www.youtube.com", "youtube.com", "www.youtube-nocookie.com", "youtube-nocookie.com") and sp.path.startswith("/embed/"):
            target = "https://www.youtube.com/watch?v=" + sp.path.split("/")[2]
        elif h == "player.vimeo.com" and sp.path.startswith("/video/"):
            target = "https://vimeo.com/" + sp.path.split("/")[2]
        tp = urllib.parse.urlsplit(target)
        if tp.scheme not in ("http", "https") or not tp.hostname:
            return m.group(0)
        tm = re.search(r'\btitle\s*=\s*(?:"([^"]*)"|\'([^\']*)\')', attrs, re.I)
        title = htmlmod.unescape((tm.group(1) or tm.group(2)) if tm else "").strip()
        label = "Watch \u201c%s\u201d" % title if title else "Watch the video"
        return '<p class="usip-video"><a href="%s">%s</a> (a video on %s, as the old page embedded it)</p>' % (
            htmlmod.escape(target, quote=True), htmlmod.escape(label), htmlmod.escape(tp.hostname))
    return rewrite


def live_asset_exists(p):
    try:
        return bool(db().execute("select 1 from lv.live_asset where path=? and status=200", (p,)).fetchone())
    except sqlite3.Error:
        return False


BAR_CSS = """#usip-bar,#usip-bar *{all:revert;box-sizing:border-box}
#usip-bar{display:block!important;position:relative;z-index:2147483000;background:#14233a!important;color:#fff!important;font:14px/1.45 -apple-system,Segoe UI,Helvetica,Arial,sans-serif!important;padding:8px 14px!important;border-bottom:3px solid #c9a227!important;text-align:left!important}
#usip-bar a{color:#fff!important;text-decoration:underline!important;font:inherit!important}
#usip-bar a:focus,#usip-bar a:hover{background:#fff!important;color:#14233a!important;outline:2px solid #c9a227!important}
#usip-bar .b{display:inline-block!important;padding:1px 9px!important;border-radius:11px!important;font-weight:700!important;font-size:12.5px!important;color:#14233a!important;background:#e6eef7!important;margin-right:6px!important}
#usip-bar .gone .b,#usip-bar .b.gone{background:#ffd9d2!important}#usip-bar .b.kept{background:#cfeee0!important}#usip-bar .b.added,#usip-bar .b.addedgone{background:#d8e6ff!important}#usip-bar .b.unknown{background:#fbe9b7!important}#usip-bar .b.earlier{background:#e4dede!important}
#usip-bar strong{font-weight:700!important}#usip-bar .row{display:block!important;margin:2px 0!important}#usip-bar .off{opacity:.65!important}
#usip-bar .on{background:#fff!important;color:#14233a!important;border-radius:4px!important;padding:0 6px!important;font-weight:700!important}"""


def today_phrase(row, copies):
    """What is true of this address now, in plain words, apart from which copy is on screen."""
    on = row["cat"] in ("kept", "new_live")
    txt = "on the live site" if on else "not on the live site"
    if "live" in copies:
        txt += ", checked " + fmt_ts(copies["live"][1], False)
    return txt


def bar_html(row, v, ts, copies, note=""):
    cat = row["cat"]
    short, cls, long = CATS[cat]
    parts = []
    for name, label in (("before", "Before Jan 20, 2025"), ("after", "After Jan 20, 2025"), ("live", "Live site, as last read")):
        if name in copies:
            when = fmt_ts(copies[name][1])
            href = url_for("view", path=row["path"].lstrip("/"), v=name)
            if name == v:
                parts.append('<span class="on">%s · %s</span>' % (escape(label), escape(when)))
            else:
                parts.append('<a href="%s">%s · %s</a>' % (escape(href), escape(label), escape(when)))
        else:
            parts.append('<span class="off">%s · no copy</span>' % escape(label))
    sw = " &nbsp;|&nbsp; ".join(parts)
    what = {"before": "the Wayback Machine's copy saved", "after": "the Wayback Machine's copy saved", "live": "our saved read of the live site, from"}[v]
    h = ('<div id="usip-bar"><style>%s</style>'
         '<span class="row"><strong>USIP.org, Rebuilt</strong> · <span class="b %s">%s</span> This is %s %s. '
         '<a href="%s">Full history of this address</a> · <a href="%s">Browse</a> · <a href="%s">Search</a> · <a href="%s">Wayback Machine</a></span>'
         '<span class="row">Show: %s</span>%s'
         '<span class="row small">Made by Claude, an AI model made by Anthropic, working in Claude Code at the direction of Mark Graham (Internet Archive).</span></div>') % (
        BAR_CSS, cls, escape("This address today: " + today_phrase(row, copies)), what, escape(fmt_long(ts)), escape(url_for("history", path=row["path"].lstrip("/"))),
        escape(url_for("browse")), escape(url_for("search")), escape(wb_calendar(row)), sw,
        ('<span class="row">%s</span>' % escape(note)) if note else "")
    return h


@app.route("/view/<path:path>")
def view(path):
    return serve(path)


@app.route("/view/", defaults={"path": ""})
def view_root(path):
    return serve("")


def serve(path):
    v = request.args.get("v", "")
    v = v if v in ("before", "after", "live") else ""
    t = request.args.get("t", "")
    row = find(path)
    if not row:
        return to_wayback(path, t)
    copies = copy_rows(row)
    note = ""
    if not v:
        v = "before" if "before" in copies else "after" if "after" in copies else "live" if "live" in copies else ""
    elif v not in copies:
        fallback = "before" if "before" in copies else "after" if "after" in copies else "live" if "live" in copies else ""
        if fallback:
            note = "There is no %s copy of this address, so this is the %s copy." % ({"before": "pre-Jan 20", "after": "post-Jan 20", "live": "live"}[v], {"before": "pre-Jan 20", "after": "post-Jan 20", "live": "live"}[fallback])
            v = fallback
        else:
            v = ""
    if not v:
        return to_wayback(path, t, row)
    file, ts, ctype = copies[v]
    if row["kind"] == "page" or ctype.lower().startswith("text/html"):
        b = open(file, "rb").read()
        s = decode(b, ctype)
        s = make_rewriter(row, ts, v)(s)
        bar = bar_html(row, v, ts, copies, note)
        s, n = re.subn(r"(<body[^>]*>)", lambda m: m.group(1) + bar, s, count=1, flags=re.I)
        if not n:
            s = bar + s
        r = Response(s, mimetype="text/html")
        r.headers["Cache-Control"] = "public, max-age=600"
        return r
    name = urllib.parse.unquote(row["path"].rsplit("/", 1)[-1]) or None
    ext = file.rsplit(".", 1)[-1].lower()
    ct = {"pdf": "application/pdf", "css": "text/css", "svg": "image/svg+xml"}.get(ext, (ctype or "").split(";")[0] or None)
    return send_file(file, mimetype=ct, max_age=86400 * 7, download_name=name, as_attachment=False)


# ---------------------------------------------------------------- the rebuilt site (/site/)
# www.usip.org browsed as a website: the old site's own menus, headers and links work, and every link stays inside the copy.
# Same copies and the same rewriting as /view/, plus a thin "archived copy" banner, a small script of ours that brings back the
# menus, search box and slider (the old site's own scripts are never run), and a strict content-security policy.
# The one inline script allowed is the studio's own page-view counter, which the studio adds to every response (it is not the old
# site's); it is allowed by its hash and may call only this site's own address. If the studio changes the snippet, the hash changes.
SITE_CSP = ("default-src 'none'; script-src 'self' 'sha256-oUkQpwr/1oQ3HOVfTwJZKFLjHZ6JN9btp5Uy2f2K7Cg='; style-src * 'unsafe-inline'; "
            "img-src * data: blob:; font-src * data:; media-src *; frame-src https:; connect-src 'self'; form-action 'self'; "
            "base-uri 'none'; object-src 'none'")
ERA_LABEL = {"before": "Before Jan 20, 2025", "after": "After Jan 20, 2025", "live": "Live site, as last read"}
ERA_NOTE = {"before": "from before Jan 20, 2025", "after": "from on or after Jan 20, 2025", "live": "of the live site as last read"}


def site_url(path, v=""):
    """Address of an old page inside the rebuilt site; path is a site path such as /about (encoded or not)."""
    p = "/" + (path or "").lstrip("/")
    out = request.script_root + "/site" + urllib.parse.quote(urllib.parse.unquote(p), safe=PATH_SAFE)
    return out + ("?v=" + v if v and v != "before" else "")


app.jinja_env.globals["site_url"] = site_url

SITE_BAR_CSS = """body :is(p,blockquote,dd,.meta,.wysiwyg,.field,.usip-video) a:not(:is(nav,header,footer) a):not([class*="btn"],[class*="button"],[role="button"]){text-decoration:underline!important}
body :is(a,button,input,select,textarea,summary,[tabindex]):focus-visible{outline:3px solid #14233a!important;outline-offset:2px!important;box-shadow:0 0 0 6px #fff!important}
#usip-site-bar,#usip-site-bar *{all:revert;box-sizing:border-box}
#usip-site-bar{display:block!important;position:relative!important;z-index:2147483000!important;background:#14233a!important;color:#fff!important;font:15px/1.4 -apple-system,"Segoe UI",Helvetica,Arial,sans-serif!important;border-bottom:3px solid #c9a227!important;text-align:left!important;letter-spacing:0!important}
#usip-site-bar details{display:block!important}
#usip-site-bar summary{display:flex!important;align-items:center!important;gap:10px!important;padding:6px 14px!important;cursor:pointer!important;list-style:none!important;color:#fff!important;min-height:38px!important}
#usip-site-bar summary::-webkit-details-marker{display:none!important}
#usip-site-bar summary:focus-visible{outline:3px solid #c9a227!important;outline-offset:-3px!important}
#usip-site-bar summary img{display:block!important;width:26px!important;height:26px!important;flex:none!important}
#usip-site-bar .t{flex:1 1 auto!important;display:block!important;font-weight:500!important}
#usip-site-bar .t strong{font-weight:700!important}
#usip-site-bar .chev{flex:none!important;display:block!important;width:10px!important;height:10px!important;border-right:2px solid #fff!important;border-bottom:2px solid #fff!important;transform:rotate(45deg)!important;margin:-4px 4px 0 4px!important;transition:transform .15s!important}
#usip-site-bar details[open] .chev{transform:rotate(225deg)!important;margin-top:4px!important}
#usip-site-bar .b{display:inline-block!important;padding:0 9px!important;border-radius:11px!important;font-weight:700!important;font-size:12.5px!important;color:#14233a!important;background:#e6eef7!important;white-space:nowrap!important;margin-left:6px!important}
#usip-site-bar .b.gone{background:#ffd9d2!important}#usip-site-bar .b.kept{background:#cfeee0!important}#usip-site-bar .b.added,#usip-site-bar .b.addedgone{background:#d8e6ff!important}#usip-site-bar .b.unknown{background:#fbe9b7!important}#usip-site-bar .b.earlier{background:#e4dede!important}
#usip-site-bar .panel{display:grid!important;grid-template-columns:repeat(auto-fit,minmax(250px,1fr))!important;gap:14px 30px!important;background:#fbfaf7!important;color:#14233a!important;padding:16px 20px 12px!important;border-top:1px solid #34425a!important}
#usip-site-bar .panel p,#usip-site-bar .panel ul{display:block!important;margin:0 0 .6em!important;padding:0!important;color:#14233a!important}
#usip-site-bar .panel ul{list-style:none!important}#usip-site-bar .panel li{display:block!important;margin:0 0 .35em!important}
#usip-site-bar .panel .h{font-weight:700!important;font-size:16px!important;margin-bottom:.45em!important}
#usip-site-bar .panel a{color:#0b4aa2!important;text-decoration:underline!important;font:inherit!important}
#usip-site-bar .panel a:hover,#usip-site-bar .panel a:focus-visible{background:#14233a!important;color:#fff!important;outline:2px solid #c9a227!important}
#usip-site-bar .panel .on{display:inline!important;background:#14233a!important;color:#fff!important;border-radius:4px!important;padding:2px 8px!important;font-weight:700!important;box-decoration-break:clone!important}
#usip-site-bar .panel .off{color:#4f5a68!important}
#usip-site-bar .panel img{display:inline-block!important;width:34px!important;height:34px!important;vertical-align:middle!important;margin-right:8px!important}
#usip-site-bar .note{display:block!important;margin:0!important;padding:6px 14px!important;background:#fbe9b7!important;color:#14233a!important;font-size:14px!important}
#usip-site-bar .fine{display:block!important;grid-column:1/-1!important;font-size:13px!important;color:#4f5a68!important;margin:.2em 0 0!important}
#usip-site-bar .sw{display:flex!important;flex-wrap:wrap!important;align-items:center!important;gap:4px 14px!important;background:#fbfaf7!important;color:#14233a!important;padding:6px 14px!important;border-top:1px solid #34425a!important;font-size:14px!important}
#usip-site-bar .sw .home{font-weight:700!important;margin-right:6px!important}
#usip-site-bar>.logo{position:absolute!important;left:14px!important;top:6px!important;z-index:2!important;display:block!important;width:26px!important;height:26px!important;line-height:0!important}
#usip-site-bar>.logo img{display:block!important;width:26px!important;height:26px!important}
#usip-site-bar>.logo:focus-visible{outline:3px solid #c9a227!important;outline-offset:2px!important}
#usip-site-bar summary .sp{display:block!important;flex:none!important;width:26px!important;height:26px!important}
#usip-site-bar .sw .lbl{font-weight:700!important;color:#14233a!important}
#usip-site-bar .sw ul{display:flex!important;flex-wrap:wrap!important;gap:4px 14px!important;list-style:none!important;margin:0!important;padding:0!important}
#usip-site-bar .sw li{display:block!important;margin:0!important}
#usip-site-bar .sw a{color:#0b4aa2!important;text-decoration:underline!important;font:inherit!important}
#usip-site-bar .sw a:hover{background:#14233a!important;color:#fff!important}
#usip-site-bar .sw .on{display:inline!important;background:#14233a!important;color:#fff!important;border-radius:4px!important;padding:2px 8px!important;font-weight:700!important}
#usip-site-bar .sw .today{margin-left:auto!important;color:#14233a!important}#usip-site-bar .sw .today .b{margin-left:2px!important}
#usip-site-bar .sw .off{color:#4f5a68!important}
@media (max-width:520px){#usip-site-bar>.logo{left:10px!important}#usip-site-bar summary{padding:6px 10px!important}#usip-site-bar .b{margin-left:0!important;white-space:normal!important}#usip-site-bar .t{min-width:0!important}}"""


def site_bar(row, v, ts, copies, note=""):
    short, cls, _long = CATS[row["cat"]]
    root = request.script_root
    iso = ("%s-%s-%s" % (ts[:4], ts[4:6], ts[6:8])) if ts and len(ts) >= 8 else ""
    if v == "live":
        what = "You are viewing our saved read of the live site’s version of this page, from <time datetime=\"%s\">%s</time>" % (iso, escape(fmt_ts(ts, False)))
    else:
        what = "You are viewing the Wayback Machine’s copy %s, saved <time datetime=\"%s\">%s</time>" % (ERA_NOTE[v], iso, escape(fmt_long(ts)))
    today = today_phrase(row, copies)
    sw = []
    for name in ("before", "after", "live"):
        if name in copies:
            when = fmt_ts(copies[name][1])
            if name == v:
                sw.append('<li><span class="on" aria-current="true">%s · %s</span></li>' % (ERA_LABEL[name], escape(when)))
            else:
                sw.append('<li><a href="%s">%s · %s</a></li>' % (escape(site_url(row["path"], name)), ERA_LABEL[name], escape(when)))
        else:
            sw.append('<li><span class="off">%s · no copy</span></li>' % ERA_LABEL[name])
    switcher = "".join(sw)
    can_cmp = row["kind"] == "page" and bool((row["has_pre"] and (row["has_post"] or row["has_live"])) or (row["has_post"] and row["has_live"]))
    orig = orig_url(row)
    path = row["path"].lstrip("/")
    return ('<div id="usip-site-bar" role="region" aria-label="About this archived copy"><style>%s</style>'
            '<a class="logo" href="%s/"><img src="%s" alt="Internet Archive. Go to the USIP.org, Rebuilt explorer home page" width="26" height="26"></a><details><summary><span class="sp" aria-hidden="true"></span><span class="t">%s</span><span class="chev" aria-hidden="true"></span></summary>'
            '<div class="panel">'
            '<div><p class="h">USIP.org, Rebuilt</p><p>This is a rebuilt copy of www.usip.org. Pages are the Wayback Machine’s saved copies, shown as saved; only the links are changed, so that you stay inside this copy. Scripts from the old site are not run, so some interactive parts may not work.</p>'
            '<p><a href="%s">About this copy</a> · <a href="https://archive.org/">Internet Archive</a></p></div>'
            '<div><p class="h">About the copies</p><p>“Before” and “After” are the Wayback Machine’s saved copies, from the date shown. “Live site, as last read” is our own saved read of usip.org on that date, not the live web. To see the live web itself, use “The address on the live site”.</p>%s</div>'
            '<div><p class="h">More about this address</p><p>%s</p><ul>'
            '<li><a href="%s">Full history of this address</a></li><li><a href="%s">All its copies in the Wayback Machine</a></li><li><a href="%s">The address on the live site (leaves this copy)</a></li></ul></div>'
            '<div><p class="h">USIP.org, Rebuilt explorer</p><ul>'
            '<li><a href="%s/">Home: before, gone since, added since</a></li><li><a href="%s">Browse the lists</a></li><li><a href="%s">Search the saved pages</a></li></ul></div>'
            '<p class="fine">Made by Claude, an AI model made by Anthropic, working in Claude Code at the direction of Mark Graham (Internet Archive). Not an official United States Institute of Peace website.</p>'
            '</div></details>'
            '<nav class="sw" aria-label="Copies of this page"><a class="home" href="%s/">\u2190 USIP.org, Rebuilt explorer</a><span class="lbl">See this page as:</span><ul>%s</ul><span class="today">This address today: <span class="b %s">%s</span></span></nav>%s</div>') % (
        SITE_BAR_CSS, escape(root), escape(root + "/static/internet-archive.png"), what,
        escape(url_for("about")),
        ('<p><a href="%s">Compare these copies</a></p>' % escape(url_for("compare", path=path))) if can_cmp else "",
        escape(_long), escape(url_for("history", path=path)), escape(wb_calendar(row)), escape(orig),
        escape(root), escape(url_for("browse")), escape(url_for("search")),
        escape(root), switcher, cls, escape(today),
        ('<p class="note" role="status">%s</p>' % escape(note)) if note else "")


ASSET_HEADERS = {"X-Content-Type-Options": "nosniff", "Content-Security-Policy": "sandbox; default-src 'none'; style-src 'unsafe-inline'; img-src data:"}


@app.route("/asset")
def asset():
    """A stylesheet, image or font of a saved page: our own copy if we hold it, else on to the Wayback Machine while we fetch it."""
    ts, fl, u = request.args.get("t", ""), request.args.get("f", ""), request.args.get("u", "")
    if not assets.valid(ts, fl, u) or not assets.signed(DATA, ts, fl, u, request.args.get("s", "")):
        abort(404)
    hit = assets.lookup(DATA, ts, fl, u)
    if not hit:
        assets.queue(DATA, ts, fl, u)
        r = redirect(WB + ts + fl + "/" + u, 302)
        r.headers["Cache-Control"] = "no-store"
        r.headers.update(ASSET_HEADERS)
        return r
    path, meta = hit
    with open(path, "rb") as f:
        body = f.read()
    if meta["ct"] == "text/css":
        body = assets.css_to_cache(DATA, decode(body, "text/css"), u, ts, request.script_root).encode("utf-8")
        ctype = "text/css; charset=utf-8"
    else:
        ctype = meta["ct"]
    r = Response(body, content_type=ctype)
    r.headers["Cache-Control"] = "public, max-age=86400"
    r.headers.update(ASSET_HEADERS)
    return r


@app.route("/site/", defaults={"path": ""})
@app.route("/site/<path:path>")
def site(path):
    v = request.args.get("v", "before")
    v = v if v in ("before", "after", "live") else "before"
    t = request.args.get("t", "")
    row = find(path)
    if not row:
        return site_missing(path, None, t)
    copies = copy_rows(row)
    order = [k for k in ("before", "after", "live") if k in copies]
    if not order:
        return site_missing(path, row, t)
    note = ""
    if v not in copies:
        fb = order[0]
        note = "There is no copy of this page %s, so this is the copy %s (%s)." % (ERA_NOTE[v], ERA_NOTE[fb], fmt_ts(copies[fb][1], False))
        v = fb
    file, ts, ctype = copies[v]
    if row["kind"] == "page" or ctype.lower().startswith("text/html"):
        s = make_rewriter(row, ts, v, "site")(decode(open(file, "rb").read(), ctype))
        bar = site_bar(row, v, ts, copies, note)
        s, n = re.subn(r"(<body[^>]*>)", lambda m: m.group(1) + bar, s, count=1, flags=re.I)
        if not n:
            s = bar + s
        js = '<script src="%s" data-root="%s/site" data-v="%s" defer></script>' % (escape(url_for("static", filename="site.js")), escape(request.script_root), v)
        s, n = re.subn(r"</body>", lambda m: js + "</body>", s, count=1, flags=re.I)
        if not n:
            s += js
        r = Response(s, mimetype="text/html")
        r.headers["Cache-Control"] = "public, max-age=600"
        r.headers["Content-Security-Policy"] = SITE_CSP
        r.headers["X-Content-Type-Options"] = "nosniff"
        return r
    name = urllib.parse.unquote(row["path"].rsplit("/", 1)[-1]) or None
    ext = file.rsplit(".", 1)[-1].lower()
    ct = {"pdf": "application/pdf", "css": "text/css", "svg": "image/svg+xml"}.get(ext, (ctype or "").split(";")[0] or None)
    return send_file(file, mimetype=ct, max_age=86400 * 7, download_name=name, as_attachment=False)


def site_missing(path, row, t):
    """The rebuilt site holds no copy of this address: say so, and offer the Wayback Machine, the live site and the search."""
    p = "/" + path.lstrip("/")
    target = "https://%s%s" % (HOST, urllib.parse.quote(urllib.parse.unquote(p), safe=PATH_SAFE + "%"))
    ts = t if re.fullmatch(r"\d{8,14}", t or "") else (row["last_ok_pre"] if row and row["last_ok_pre"] else row["last_ok"] if row and row["last_ok"] else "2025")
    return render_template("site_missing.html", row=row, path=p, target=target, wb_near="%s%s/%s" % (WB, ts, target),
                           wb_cal="https://web.archive.org/web/*/" + target, near=fmt_ts(ts, False) if len(ts) >= 8 else ""), 404


def to_wayback(path, t, row=None):
    """No copy of ours: hand over to the Wayback Machine's own copy, near the date of the page that linked here."""
    p = "/" + path.lstrip("/")
    q = request.query_string.decode("latin-1")
    q = re.sub(r"(?:^|&)(?:v|t)=[^&]*", "", q).lstrip("&")
    target = "https://%s%s%s" % (HOST, urllib.parse.quote(urllib.parse.unquote(p), safe=PATH_SAFE + "%"), ("?" + q) if q else "")
    ts = t if re.fullmatch(r"\d{8,14}", t or "") else (row["last_ok_pre"] if row and row["last_ok_pre"] else row["last_ok"] if row else "2025")
    return redirect("%s%s/%s" % (WB, ts, target), 302)


@app.route("/live-asset/<path:p>")
def live_asset(p):
    r = db().execute("select * from lv.live_asset where path=? and status=200", ("/" + p,)).fetchone()
    if not r or not r["file"]:
        abort(404)
    return send_file(os.path.join(DATA, r["file"]), mimetype=(r["ctype"] or "").split(";")[0] or None, max_age=86400)


# ---------------------------------------------------------------- compare two copies
def text_of(file, ctype):
    if file.endswith(".pdf"):
        return "", ""
    return textlib.page_text(open(file, "rb").read())


@app.route("/compare/<path:path>")
def compare(path):
    row = find(path)
    if not row:
        abort(404)
    copies = copy_rows(row)
    order = [k for k in ("before", "after", "live") if k in copies]
    a = request.args.get("a", order[0] if order else "")
    b = request.args.get("b", order[1] if len(order) > 1 else "")
    if a not in copies or b not in copies or a == b or row["kind"] != "page":
        return render_template("compare.html", r=row, copies=copies, a=a, b=b, diff=None, ta="", tb=""), 200
    ta, xa = text_of(copies[a][0], copies[a][2])
    tb, xb = text_of(copies[b][0], copies[b][2])
    wa, wb = re.findall(r"\S+|\n", xa[:80000]), re.findall(r"\S+|\n", xb[:80000])
    sm = difflib.SequenceMatcher(None, wa, wb, autojunk=False)
    out, added, removed = [], 0, 0
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            seg = " ".join(wa[i1:i2])
            if len(wa[i1:i2]) > 60:
                seg = " ".join(wa[i1:i1 + 25]) + " [… unchanged …] " + " ".join(wa[i2 - 25:i2])
            out.append(escape(seg))
        else:
            if i2 > i1:
                removed += i2 - i1
                out.append(Markup("<del>%s</del>") % " ".join(wa[i1:i2]))
            if j2 > j1:
                added += j2 - j1
                out.append(Markup("<ins>%s</ins>") % " ".join(wb[j1:j2]))
    diff = Markup(" ".join(str(x) for x in out).replace("\n", "<br>"))
    return render_template("compare.html", r=row, copies=copies, a=a, b=b, diff=diff, ta=ta, tb=tb, added=added, removed=removed, same=(added + removed == 0))


# ---------------------------------------------------------------- the site as a folder tree
@app.route("/tree/", defaults={"path": ""})
@app.route("/tree/<path:path>")
def tree(path):
    prefix = "/" + path.strip("/") + ("/" if path.strip("/") else "")
    show, tk, sec, year, q, sort = filters()
    kinds = TYPES[tk][1]
    cats = SHOW[show][1]
    kq, cq = ",".join("?" * len(kinds)), ",".join("?" * len(cats))
    lo, hi = prefix, prefix + "\U0010ffff"
    rows = db().execute("""select path, cat, kind, title, last_ok, id, alias_of from page where path >= ? and path < ? and kind in (%s) and cat in (%s)
                           and (alias_of is null)""" % (kq, cq), [lo, hi] + list(kinds) + list(cats)).fetchall()
    folders, files = {}, []
    for r in rows:
        rest = r["path"][len(prefix):]
        if radial.is_folder(rest):
            seg = rest.split("/", 1)[0]
            f = folders.setdefault(seg, {"n": 0, "cats": {}})
            f["n"] += 1
            f["cats"][r["cat"]] = f["cats"].get(r["cat"], 0) + 1
        else:
            files.append(r)
    if not rows and path:
        # maybe an address with no children
        pass
    files.sort(key=lambda r: r["path"].lower())
    folders = sorted(folders.items(), key=lambda kv: (-kv[1]["n"], kv[0].lower()))
    crumbs = [("Site", url_for("tree"))]
    acc = ""
    for seg in [s for s in path.strip("/").split("/") if s]:
        acc += seg + "/"
        crumbs.append((urllib.parse.unquote(seg), url_for("tree", path=acc)))
    graph = radial.build(rows, prefix)
    nodes, links = radial.layout(graph)
    hub = radial.short(urllib.parse.unquote(path.strip("/").split("/")[-1]), 10) + "/" if path.strip("/") else "Site"
    return render_template("tree.html", nodes=nodes, links=links, total=graph["cats"], count=graph["n"], hub=hub, ORDER=radial.ORDER, prefix=prefix, folders=folders[:400], nfold=len(folders), files=files[:400], nfiles=len(files), crumbs=crumbs,
                           show=show, tk=tk, here=db().execute("select * from page where urlkey=?", (key_of(prefix.rstrip("/") or "/"),)).fetchone())


# ---------------------------------------------------------------- about, sitemap
@app.route("/about")
def about():
    cs = counts()
    meta = {r[0]: r[1] for r in db().execute("select k, v from meta")} if True else {}
    return render_template("about.html", cs=cs, lv=live_info(), meta=meta)


@app.route("/sitemap.xml")
def sitemap():
    base = request.host_url.rstrip("/") + request.script_root
    n = db().execute("select count(*) from page where kind='page' and alias_of is null").fetchone()[0]
    parts = ["%s/sitemap-main.xml" % base] + ["%s/sitemap-%d.xml" % (base, i) for i in range(1, n // 40000 + 2)]
    x = '<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n%s</sitemapindex>\n' % "".join("<sitemap><loc>%s</loc></sitemap>\n" % p for p in parts)
    return Response(x, mimetype="application/xml")


@app.route("/sitemap-main.xml")
def sitemap_main():
    base = request.host_url.rstrip("/") + request.script_root
    urls = [base + "/", base + "/about", base + "/site/"] + [base + url_for("browse", show=s) for s in SHOW] + [base + url_for("tree")]
    return Response('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n%s</urlset>\n' % "".join("<url><loc>%s</loc></url>\n" % escape(u) for u in urls), mimetype="application/xml")


@app.route("/sitemap-<int:n>.xml")
def sitemap_n(n):
    base = request.host_url.rstrip("/") + request.script_root
    rows = db().execute("select path from page where kind='page' and alias_of is null order by id limit 40000 offset ?", ((n - 1) * 40000,)).fetchall()
    return Response('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n%s</urlset>\n' % "".join(
        "<url><loc>%s</loc></url>\n" % escape(base + url_for("history", path=r[0].lstrip("/"))) for r in rows), mimetype="application/xml")


@app.errorhandler(404)
def nf(e):
    return render_template("404.html"), 404
