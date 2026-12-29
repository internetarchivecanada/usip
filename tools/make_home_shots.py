"""The three pictures on the explorer's home page: the old home page as the rebuilt site shows it before Jan 20, 2025,
after it, and as the live site was last read.

    python3 tools/make_home_shots.py [https://wayback-labs.sf.archive.org/usip] [app/static]

Each is a headless Chrome screenshot of <root>/site/ (?v=after, ?v=live), 1280 wide, with the explorer's own bar cut off
the top, saved as home-before.jpg (1040 wide), home-after.jpg and home-live.jpg (680 wide). Scripts are not run on the
rebuilt pages, so a background video on the newer home page does not play and shows as its plain backdrop.
Run it again when the home page's copies change; the dates beside the pictures are read from the copies themselves.
"""
import os
import subprocess
import sys
import tempfile
from PIL import Image

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
BAR = 98            # height of the explorer's bar at this width, in pixels
SHOTS = (("before", "", 1040, 74), ("after", "?v=after", 680, 72), ("live", "?v=live", 680, 72))


def main(root="https://wayback-labs.sf.archive.org/usip", out="app/static"):
    with tempfile.TemporaryDirectory() as tmp:
        for name, query, width, quality in SHOTS:
            png = os.path.join(tmp, name + ".png")
            # --timeout stops a page that never goes quiet (the newer home page waits on its video)
            subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--user-data-dir=" + os.path.join(tmp, "profile-" + name),
                            "--window-size=1280,1000", "--timeout=12000", "--screenshot=" + png, root.rstrip("/") + "/site/" + query],
                           check=False, timeout=90, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            im = Image.open(png).convert("RGB").crop((0, BAR, 1280, BAR + 800))
            im = im.resize((width, width * 800 // 1280), Image.LANCZOS)
            im.save(os.path.join(out, "home-%s.jpg" % name), quality=quality, optimize=True, progressive=True)
            print("wrote", os.path.join(out, "home-%s.jpg" % name))


if __name__ == "__main__":
    main(*sys.argv[1:3])
