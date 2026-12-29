"""The three pictures on the explorer's home page: the old home page as the rebuilt site shows it before Jan 20, 2025,
after it, and as the live site was last read.

    python3 tools/make_home_shots.py [https://wayback-labs.sf.archive.org/usip] [app/static] [before after live]

Each is a picture of <root>/site/ (?v=after, ?v=live) in a 1280 px wide window, with the explorer's own bar left off the
top, saved as home-before.jpg (1040 wide), home-after.jpg and home-live.jpg (680 wide). It needs Playwright
(`pip install playwright`, then `playwright install chromium`).

The newer home page has a video behind its heading. The picture waits for that video and for the page's own typefaces,
then shows the video stopped two seconds in, so the same copy always gives the same picture. If the video cannot be
loaded, the picture would be a flat grey panel: the script then leaves the file it found and says so, and ends with
status 1. Name the pictures to make (before, after, live) to leave the others alone.
Run it again when the home page's copies change; the dates beside the pictures are read from the copies themselves.
"""
import os
import sys

from playwright.sync_api import Error, sync_playwright

WIDTH, HEIGHT = 1280, 800     # the part of the page in the picture, in page pixels, below the explorer's bar
FRAME = 2.0                   # seconds into a background video
SHOTS = {"before": ("", 1040, 74), "after": ("?v=after", 680, 72), "live": ("?v=live", 680, 72)}

# Typefaces first, then every video in the picture: stopped at FRAME, or reported as having no frame to show.
READY = """async frame => {
  const cap = (p, ms) => Promise.race([p, new Promise(r => setTimeout(r, ms))]);
  await cap(document.fonts.ready, 15000);
  const bar = document.getElementById('usip-site-bar');
  const out = {bar: bar ? Math.ceil(bar.getBoundingClientRect().bottom + scrollY) : 0, videos: 0, blank: 0};
  for (const v of document.querySelectorAll('video')) {
    const r = v.getBoundingClientRect();
    if (r.width < 200 || r.height < 100) continue;
    out.videos++;
    if (v.readyState < 2 && !v.error)
      await cap(new Promise(r => { v.addEventListener('loadeddata', r, {once: true}); v.addEventListener('error', r, {once: true}); }), 30000);
    if (v.readyState < 2) { out.blank++; continue; }
    v.pause();
    if (v.duration > frame) {
      const seeked = new Promise(r => v.addEventListener('seeked', r, {once: true}));
      v.currentTime = frame;
      await cap(seeked, 15000);
    }
  }
  await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  return out;
}"""


def main(root="https://wayback-labs.sf.archive.org/usip", out="app/static", *names):
    left = 0
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for name in names or SHOTS:
            query, width, quality = SHOTS[name]
            dest = os.path.join(out, "home-%s.jpg" % name)
            page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT + 200}, device_scale_factor=width / WIDTH)
            try:
                page.goto(root.rstrip("/") + "/site/" + query, wait_until="domcontentloaded", timeout=60000)
                page.wait_for_load_state("load", timeout=30000)
            except Error:
                pass          # an old page can wait a long time on one slow file; what has loaded is in the picture
            state = page.evaluate(READY, FRAME)
            if state["blank"]:
                left += 1
                print("left %s as it was: the page's background video did not load, so the picture would be a grey panel" % dest)
            else:
                page.screenshot(path=dest, type="jpeg", quality=quality, clip={"x": 0, "y": state["bar"], "width": WIDTH, "height": HEIGHT})
                print("wrote", dest, "(video stopped at %g s)" % FRAME if state["videos"] else "")
            page.close()
        browser.close()
    return 1 if left else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
