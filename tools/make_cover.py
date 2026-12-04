"""Tile cover (1200x630) for USIP.org, Rebuilt, in the layout of the other Wayback Labs tiles.

    python3 tools/make_cover.py <out.jpg> <shot1> <year1> <shot2> <year2> ... (six screenshots, with the label for each)

Screenshots: the home page at different times, headless or pane screenshots (any size; they are cropped to fit).
"""
import sys
from PIL import Image, ImageDraw, ImageFont

NAVY, GOLD, BG, INK, GREY, RED = (20, 35, 58), (201, 162, 39), (251, 250, 247), (30, 30, 30), (87, 86, 84), (150, 45, 25)
SERIF = "/System/Library/Fonts/Supplemental/Georgia Bold.ttf"
SANS = "/System/Library/Fonts/Helvetica.ttc"


def font(path, size, index=0):
    return ImageFont.truetype(path, size, index=index)


def wrap(d, text, f, width):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= width:
            cur = t
        else:
            lines.append(cur)
            cur = w
    return lines + [cur]


def frame(im, w, h):
    im = im.convert("RGB")
    s = max(w / im.width, h / im.height)
    im = im.resize((max(w, round(im.width * s)), max(h, round(im.height * s))), Image.LANCZOS)
    return im.crop((0, 0, w, h))


def main(out, *pairs):
    W, H = 1200, 630
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 14), fill=NAVY)
    d.rectangle((0, 14, W, 17), fill=GOLD)
    fh, fs, ff, fl = font(SERIF, 46), font(SANS, 21), font(SANS, 16, 1), font(SANS, 15, 1)
    y = 70
    for line in wrap(d, "USIP.org, rebuilt: before and after January 20, 2025", fh, 420):
        d.text((56, y), line, font=fh, fill=NAVY)
        y += 58
    y += 12
    for line in wrap(d, "www.usip.org from Wayback Machine copies and the live web: what was online, what has gone since, what is new, and everything that was ever there", fs, 410):
        d.text((56, y), line, font=fs, fill=GREY)
        y += 31
    gx0, gy0, gap, cols, rows = 520, 72, 12, 3, 2
    tw, th = (1152 - gx0 - gap * (cols - 1)) // cols, (520 - gy0 - gap * (rows - 1)) // rows
    shots = list(zip(pairs[0::2], pairs[1::2]))
    for k, (path, label) in enumerate(shots[:6]):
        x = gx0 + (k % cols) * (tw + gap)
        yy = gy0 + (k // cols) * (th + gap)
        tile = frame(Image.open(path), tw, th)
        im.paste(tile, (x, yy))
        d.rectangle((x - 1, yy - 1, x + tw, yy + th), outline=(200, 200, 200))
        lw = int(d.textlength(label, font=fl)) + 18
        post = "2026" in label
        d.rectangle((x + 8, yy + th - 30, x + 8 + lw, yy + th - 8), fill=(RED if post else NAVY))
        d.text((x + 17, yy + th - 27), label, font=fl, fill=(255, 255, 255))
    d.rectangle((56, 555, 1152, 557), fill=GOLD)
    left, red = "WWW.USIP.ORG · 1996 TO TODAY · ", "GONE, ADDED AND STILL THERE SINCE JAN 20, 2025"
    d.text((56, 577), left, font=ff, fill=GREY)
    d.text((56 + d.textlength(left, font=ff), 577), red, font=ff, fill=RED)
    t = "INTERNET ARCHIVE"
    d.text((1152 - d.textlength(t, font=ff), 577), t, font=ff, fill=GREY)
    im.save(out, quality=88)


if __name__ == "__main__":
    main(*sys.argv[1:])
