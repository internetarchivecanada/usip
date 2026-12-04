"""Text of a saved page or document, for search and for comparing two copies. Standard library only."""
import html as htmlmod, re

SUFFIX = re.compile(r"\s*(?:[|–—-]|:)\s*(?:Donald J\. Trump Institute of Peace|(?:the )?United States Institute of Peace|U\.S\. Institute of Peace|USIP)\s*$", re.I)
MAXCHARS = 300_000


def clean(t):
    t = htmlmod.unescape(t)
    t = re.sub(r"[ \t\f\v\r ]+", " ", t)
    return re.sub(r"\n\s*\n+", "\n", t).strip()


def nice_title(t):
    if not t:
        return t
    for _ in range(3):
        n = SUFFIX.sub("", t)
        if n == t:
            break
        t = n
    return t.strip() or t


def page_text(b):
    """(title, main text). Menus, headers, footers, scripts and styles are left out."""
    s = b.decode("utf-8", "replace") if isinstance(b, bytes) else b
    t = re.search(r"<title[^>]*>(.*?)</title>", s, re.S | re.I)
    title = nice_title(clean(re.sub(r"\s+", " ", t.group(1)))) if t else ""
    s = re.sub(r"(?is)<!--.*?-->", " ", s)
    s = re.sub(r"(?is)<(script|style|noscript|nav|header|footer|form|svg|template)\b.*?</\1>", " ", s)
    m = (re.search(r"(?is)<main\b[^>]*>(.*?)</main>", s) or re.search(r'(?is)id=["\']main-content["\'][^>]*>(.*)', s)
         or re.search(r'(?is)<a id="main-content"></a>(.*)', s) or re.search(r"(?is)<body[^>]*>(.*)", s))
    body = m.group(1) if m else s
    body = re.sub(r"(?is)<div[^>]+(?:region-footer|breadcrumb|block-menu|menu--)[^>]*>.*$", " ", body) if len(body) > 40000 else body
    body = re.sub(r"(?i)<br\s*/?>|</(p|div|li|h\d|tr|section|article)>", "\n", body)
    return title, clean(re.sub(r"<[^>]+>", " ", body))[:MAXCHARS]
