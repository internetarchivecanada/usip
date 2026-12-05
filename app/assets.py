"""A local copy of the stylesheets, images and fonts that the saved pages load from the Wayback Machine.

A saved page needs dozens of small files, and the Wayback Machine's replay is sometimes slow to answer for each of them (seconds,
now and then half a minute), so a page can be slow to draw. The first time a file is asked for we send the visitor on to the Wayback
Machine exactly as before, and fetch the file in the background. From then on we serve our own copy.

What is kept is only what the Wayback Machine returned for that address and month, unchanged (the stylesheets get their own
addresses pointed at this cache when they are served). Nothing here runs the old site's scripts: only stylesheets, images and
fonts are accepted, whatever else the address returns is dropped. Every fetch goes to web.archive.org and nowhere else."""
import hashlib, hmac, json, os, re, threading, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

WB = "https://web.archive.org/web/"
UA = "WaybackMachineLabs-USIP-rebuild/1.0 (local copy of page styles and images)"
MAX_BYTES = 8 * 1024 * 1024
RETRY_AFTER = 3600          # seconds before an address that failed is tried again
FLAVORS = ("cs_", "im_")    # stylesheets, and images and fonts
OK_TYPE = re.compile(
    r"^(text/css|image/(png|jpe?g|gif|webp|avif|bmp|x-icon|vnd\.microsoft\.icon|svg\+xml)|font/[\w.+-]+|"
    r"application/(font-[\w-]+|x-font-[\w-]+|vnd\.ms-fontobject|octet-stream|binary))$", re.I)
TS = re.compile(r"^\d{14}$")
WAYBACK_URL = re.compile(r"^(?:https?:)?//web\.archive\.org/web/(\d{14})[a-z_]*/(https?:.+)$", re.I)

_pool = ThreadPoolExecutor(max_workers=3)
_inflight = set()
_lock = threading.Lock()


def valid(ts, flavor, url):
    return bool(TS.match(ts or "")) and flavor in FLAVORS and 0 < len(url or "") <= 2000 \
        and re.match(r"^https?://[^\s\x00-\x1f]+$", url) is not None


def key(ts, flavor, url):
    """One file per address, kind and month: pages saved in the same month share their stylesheets."""
    return hashlib.sha256(("%s|%s|%s" % (ts[:6], flavor, url)).encode("utf-8")).hexdigest()


def _paths(root, k):
    d = os.path.join(root, "assets", k[:2])
    return d, os.path.join(d, k + ".body"), os.path.join(d, k + ".json")


def lookup(root, ts, flavor, url):
    """(path of the kept file, its details), or None if we do not hold it."""
    _d, body, meta = _paths(root, key(ts, flavor, url))
    try:
        with open(meta, "r", encoding="utf-8") as f:
            m = json.load(f)
        if m.get("ok") and os.path.exists(body):
            return body, m
    except (OSError, ValueError):
        pass
    return None


def queue(root, ts, flavor, url):
    """Fetch it in the background, unless that is already under way or failed less than an hour ago."""
    k = key(ts, flavor, url)
    _d, _body, meta = _paths(root, k)
    try:
        with open(meta, "r", encoding="utf-8") as f:
            m = json.load(f)
        if m.get("ok") or time.time() - m.get("tried", 0) < RETRY_AFTER:
            return False
    except (OSError, ValueError):
        pass
    with _lock:
        if k in _inflight or len(_inflight) > 500:
            return False
        _inflight.add(k)
    _pool.submit(_fill, root, ts, flavor, url, k)
    return True


def _fill(root, ts, flavor, url, k):
    d, body, meta = _paths(root, k)
    try:
        os.makedirs(d, exist_ok=True)
        try:
            os.chmod(d, 0o2775)
        except OSError:
            pass
        req = urllib.request.Request(WB + ts + flavor + "/" + url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=60) as r:
            ctype = (r.headers.get("Content-Type") or "").split(";")[0].strip().lower()
            data = r.read(MAX_BYTES + 1)
            final = r.geturl()
        if len(data) > MAX_BYTES or not data or not OK_TYPE.match(ctype) or not final.startswith(WB):
            raise ValueError("not a file we keep (%s, %d bytes)" % (ctype, len(data)))
        if ctype == "application/octet-stream" or ctype == "application/binary":
            ctype = "application/octet-stream"
        tmp = body + ".%d.tmp" % threading.get_ident()
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, body)
        try:
            os.chmod(body, 0o664)
        except OSError:
            pass
        m = {"ok": True, "ct": ctype, "url": url, "t": ts, "f": flavor, "got": int(time.time()), "n": len(data)}
    except Exception as e:   # whatever went wrong, record it and free the slot: the visitor already went on to the Wayback Machine
        m = {"ok": False, "tried": time.time(), "why": "%s: %s" % (type(e).__name__, str(e)[:160])}
    try:
        with open(meta + ".tmp", "w", encoding="utf-8") as f:
            json.dump(m, f)
        os.replace(meta + ".tmp", meta)
        try:
            os.chmod(meta, 0o664)
        except OSError:
            pass
    except OSError:
        pass
    finally:
        with _lock:
            _inflight.discard(k)


_key = None


def _secret(root):
    """A secret kept beside the data, made on first use: only addresses this site wrote itself are signed, so a visitor cannot make
    the server fetch addresses of their own choosing."""
    global _key
    if _key is None:
        kp = os.path.join(root, "asset.key")
        try:
            fd = os.open(kp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o640)   # made once; readable by the group the services share
            with os.fdopen(fd, "wb") as f:
                f.write(os.urandom(32))
        except FileExistsError:
            pass
        with open(kp, "rb") as f:        # if this cannot be read the request fails: a key kept only in memory would not match other processes
            k = f.read()
        if len(k) < 32:
            raise RuntimeError("asset.key is too short")
        _key = k
    return _key


def sign(root, ts, flavor, url):
    return hmac.new(_secret(root), ("%s|%s|%s" % (ts, flavor, url)).encode("utf-8"), hashlib.sha256).hexdigest()[:24]


def signed(root, ts, flavor, url, sig):
    return hmac.compare_digest(sign(root, ts, flavor, url), sig or "")


def asset_url(root, script_root, ts, flavor, url):
    return script_root + "/asset?" + urllib.parse.urlencode({"t": ts, "f": flavor, "u": url, "s": sign(root, ts, flavor, url)})


CSS_URL = re.compile(r"""url\(\s*(["']?)([^"')]+)\1\s*\)""", re.I)
CSS_IMPORT = re.compile(r"""@import\s+(["'])([^"']+)\1""", re.I)


def unwrap(u):
    """An address the Wayback Machine already rewrote inside a stylesheet, back to the original address and its capture time."""
    m = WAYBACK_URL.match(u)
    return (m.group(2), m.group(1)) if m else (u, None)


def css_to_cache(root, css, base_url, ts, script_root):
    """Point the addresses inside a kept stylesheet at this cache (images, fonts and other stylesheets it loads)."""
    def target(u, flavor):
        u = u.strip()
        if not u or u.startswith(("#", "data:", "about:")):
            return u
        absu = urllib.parse.urljoin(base_url, u)
        orig, t2 = unwrap(absu)
        if not re.match(r"^https?://", orig):
            return u
        return asset_url(root, script_root, t2 or ts, flavor, orig)

    def one(m):
        before = css[max(0, m.start() - 12):m.start()].lower()
        flavor = "cs_" if before.rstrip().endswith("@import") else "im_"
        return "url(" + m.group(1) + target(m.group(2), flavor).replace(")", "%29") + m.group(1) + ")"
    css = CSS_URL.sub(one, css)
    css = CSS_IMPORT.sub(lambda m: "@import " + m.group(1) + target(m.group(2), "cs_") + m.group(1), css)
    return css
