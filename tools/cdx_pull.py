#!/usr/bin/env python3
"""Pull the Wayback Machine capture index for a host, page by page, into gzip files.

Usage: cdx_pull.py <query> <outdir> [workers]
  query   e.g. "url=www.usip.org&matchType=host"
Resumable: pages already on disk are skipped. Never prints bodies.
"""
import gzip, os, sys, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor

BASE = "https://web.archive.org/cdx/search/cdx?"
FL = "urlkey,timestamp,original,mimetype,statuscode,digest,length"
UA = "wayback-labs-rebuild/1.0 (Internet Archive; info@archive.org)"


def get(url, timeout=300):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        body = r.read()
        if r.headers.get("Content-Encoding") == "gzip":
            body = gzip.decompress(body)
        return body


def looks_ok(body):
    if not body.strip():
        return True  # an empty page is possible at the end
    head = body[:400].lstrip()
    if head.startswith(b"<"):
        return False  # an HTML error page
    first = body.split(b"\n", 1)[0].split(b" ")
    return len(first) == 7


def pull(args):
    query, outdir, page = args
    path = os.path.join(outdir, "page-%05d.gz" % page)
    if os.path.exists(path):
        return page, "have"
    url = BASE + query + "&fl=" + FL + "&page=%d" % page
    wait = 5
    for attempt in range(12):
        try:
            body = get(url)
            if looks_ok(body):
                tmp = path + ".tmp"
                with gzip.open(tmp, "wb") as f:
                    f.write(body)
                os.replace(tmp, path)
                return page, "ok %d lines" % body.count(b"\n")
            err = "not index rows"
        except Exception as e:  # noqa
            err = type(e).__name__ + " " + str(e)[:80]
        time.sleep(wait)
        wait = min(wait * 2, 300)
    return page, "FAILED " + err


def main():
    query, outdir = sys.argv[1], sys.argv[2]
    workers = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    os.makedirs(outdir, exist_ok=True)
    n = int(get(BASE + query + "&showNumPages=true").strip())
    print("pages", n, flush=True)
    with open(os.path.join(outdir, "numpages.txt"), "w") as f:
        f.write("%d\n%s\n" % (n, query))
    done = 0
    with ThreadPoolExecutor(workers) as ex:
        for page, msg in ex.map(pull, [(query, outdir, p) for p in range(n)]):
            done += 1
            if not msg.startswith("have") and (done % 25 == 0 or msg.startswith("FAILED")):
                print(time.strftime("%H:%M:%S"), done, "/", n, "page", page, msg, flush=True)
    print("finished", flush=True)


if __name__ == "__main__":
    main()
