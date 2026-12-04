#!/usr/bin/env python3
"""Fetch one capture (raw, id_) and print a short summary: title, generator, text start, internal link count.
Usage: wbpeek.py <ts> <url> [more chars]"""
import re, sys, html, urllib.request, urllib.error, gzip
ts, url = sys.argv[1], sys.argv[2]
n = int(sys.argv[3]) if len(sys.argv) > 3 else 700
req = urllib.request.Request(f"https://web.archive.org/web/{ts}id_/{url}", headers={"User-Agent": "wayback-labs-rebuild/1.0", "Accept-Encoding": "identity"})
try:
    r = urllib.request.urlopen(req, timeout=120)
    b = r.read(); final = r.geturl()
except urllib.error.HTTPError as e:
    print("HTTP", e.code); sys.exit()
if b[:2] == b"\x1f\x8b": b = gzip.decompress(b)
s = b.decode("utf-8", "replace")
print("final", final[:120], "bytes", len(b))
t = re.search(r"<title[^>]*>(.*?)</title>", s, re.S | re.I)
print("title:", html.unescape(re.sub(r"\s+", " ", t.group(1))).strip()[:150] if t else None)
g = re.search(r'<meta[^>]+name=["\']generator["\'][^>]+content=["\']([^"\']+)', s, re.I)
print("generator:", g.group(1) if g else None)
txt = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", s)
txt = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", txt))).strip()
print("text:", txt[:n])
links = set(re.findall(r'href=["\']([^"\'#]+)', s))
print("links", len(links))
