"""Shared helpers for the USIP rebuild tools and the site."""
import os, re, urllib.parse

CUT = "20250120000000"          # captures before this are "before January 20, 2025" (UTC)
CUT_DATE = "January 20, 2025"
HOST = "www.usip.org"
DATA = os.environ.get("USIP_DATA", os.path.expanduser("~/tmp/usip-build/data"))
UA = "WaybackMachineLabs-USIP-rebuild/1.0 (Internet Archive research; info@archive.org)"


def surt_path(path):
    """The Wayback Machine's urlkey for www.usip.org + a path (no query)."""
    p = (path or "/").split("?")[0].split("#")[0]
    if not p.startswith("/"):
        p = "/" + p
    p = p.lower()
    if len(p) > 1 and p.endswith("/") and False:
        p = p[:-1]
    return "org,usip)" + p


def mime_group(m):
    m = (m or "").lower()
    if m.startswith("text/html"):
        return "page"
    if m == "application/pdf":
        return "pdf"
    if m.startswith("image/"):
        return "image"
    if m.startswith("audio/"):
        return "audio"
    if m.startswith("video/") or "quicktime" in m:
        return "video"
    if "css" in m or "javascript" in m or "font" in m:
        return "asset"
    if any(x in m for x in ("msword", "ms-powerpoint", "ms-excel", "officedocument", "zip", "stuffit")):
        return "document"
    return "other"


SECTIONS = {
    "publications": "Publications", "pubs": "Publications", "publications-tools": "Publications", "resources": "Resources",
    "library": "Resources", "glossary": "Resources", "guide-participants-peace": "Resources",
    "events": "Events", "oc": "Events",
    "experts": "Experts and staff", "specialists": "Experts and staff", "people": "Experts and staff", "fellows": "Experts and staff",
    "blog": "Blog and commentary", "olivebranch": "Blog and commentary", "peacewatch": "Blog and commentary",
    "press": "Press and news", "newsroom": "Press and news", "newsmedia": "Press and news", "news": "Press and news",
    "projects": "Projects and programs", "programs": "Projects and programs", "research-analysis": "Research and analysis",
    "in-the-field": "In the field", "in_the_field": "In the field",
    "education-training": "Education and training", "training": "Education and training", "academy": "Education and training",
    "ed": "Education and training", "et": "Education and training", "public-education": "Education and training",
    "grants": "Grants and fellowships", "grants-fellowships": "Grants and fellowships",
    "regions": "Countries and regions", "countries-continents": "Countries and regions", "issue-areas": "Issue areas",
    "south-sudan-peace-proces": "Countries and regions", "aboutus": "About USIP", "about": "About USIP", "about-us": "About USIP",
    "category": "Topic listings", "taxonomy": "Topic listings", "node": "Drupal node addresses", "print": "Print versions of pages",
    "virtualdiplomacy": "Virtual Diplomacy", "sites": "Files and images", "files": "Files and images", "media": "Files and images",
    "wp-content": "Files and images", "visit": "Visit USIP", "connect": "Connect",
}


def seg1(path):
    p = re.sub(r"^/index\.php", "", path or "/")
    segs = [s for s in p.split("/") if s]
    return (segs[0].lower() if segs else "")


def section_of(path):
    s = seg1(path)
    if not s:
        return "Home page"
    return SECTIONS.get(s, "Other pages")
