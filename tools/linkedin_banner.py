"""LinkedIn banners in the homepage style: dot world map with every league, logo, tagline.

Writes two files: personal profile (1584x396) and company page (1128x191, rendered at 2x = 2256x382).
The left-bottom corner is kept clear: LinkedIn puts the profile photo / page logo there.
"""
import json
import sys
from io import BytesIO
from pathlib import Path

import cairosvg
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bot import ON_DARK, PETROL_DEEP, PETROL_MID, RED, RED_BRIGHT, ROOT, WHITE, draw_chevrons, font  # noqa: E402

LEAGUES = json.loads((ROOT / "assets" / "leagues_geo.json").read_text(encoding="utf-8"))
LAT_MAX, LAT_MIN = 74, -56  # homepage map projection (1800 x 650)


def banner(w, h, out, text_x, map_box, logo=True, top=0.20):
    s = h / 396  # type scale relative to the personal banner
    c = Image.new("RGBA", (w, h), PETROL_DEEP + (255,))
    g = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(g)
    gd.ellipse([w * 0.45, -h * 0.8, w * 1.2, h * 1.6], fill=PETROL_MID + (255,))
    gd.ellipse([w * 0.62, h * 0.1, w * 0.95, h * 1.3], fill=RED + (70,))
    c.alpha_composite(g.filter(ImageFilter.GaussianBlur(int(120 * s))))

    # homepage dot map, cropped to the inhabited latitudes
    mx, my, mw = map_box
    scale = mw / 1800
    svg = (ROOT / "assets" / "world.svg").read_bytes()
    m = Image.open(BytesIO(cairosvg.svg2png(bytestring=svg, output_width=int(1800 * scale)))).convert("RGBA")
    a = m.getchannel("A").point(lambda v: int(v * 0.85))
    m.putalpha(a)
    c.alpha_composite(m, (int(mx), int(my)))

    def pos(lat, lon):
        return mx + (lon + 180) / 360 * mw, my + (LAT_MAX - lat) / (LAT_MAX - LAT_MIN) * 650 * scale

    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gl = ImageDraw.Draw(glow)
    r = max(3, 5 * s * (mw / w) * 1.6)
    for lg in LEAGUES:
        x, y = pos(*lg["geo"])
        gl.ellipse([x - r * 2.6, y - r * 2.6, x + r * 2.6, y + r * 2.6], fill=RED_BRIGHT + (120,))
    c.alpha_composite(glow.filter(ImageFilter.GaussianBlur(max(2, int(r * 1.4)))))
    d = ImageDraw.Draw(c)
    for lg in LEAGUES:
        x, y = pos(*lg["geo"])
        d.ellipse([x - r, y - r, x + r, y + r], fill=RED_BRIGHT, outline=WHITE, width=max(1, int(r / 3)))

    # left fade so the text sits on calm petrol
    f = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    fd = ImageDraw.Draw(f)
    edge = text_x + 760 * s
    for x in range(int(edge)):
        t = 1 - max(0, (x - text_x * 0.6) / (edge - text_x * 0.6))
        fd.line([(x, 0), (x, h)], fill=PETROL_DEEP + (int(235 * min(1, t * 1.4)),))
    c.alpha_composite(f)

    d = ImageDraw.Draw(c)
    d.rectangle([0, 0, w, max(3, int(6 * s))], fill=RED)
    y = h * top
    x = text_x
    if logo:
        lg = Image.open(ROOT / "assets" / "wbn-logo.png").convert("RGBA")
        ls = int(64 * s)
        lg = lg.resize((ls, ls), Image.LANCZOS)
        d.ellipse([x - 2, y - 2, x + ls + 2, y + ls + 2], fill=WHITE)
        c.alpha_composite(lg, (int(x), int(y)))
        d.text((x + ls + 16 * s, y + ls * 0.30), "WORLD BASEBALL", font=font("oswald-600", int(17 * s)), fill=WHITE,
               anchor="lm")
        d.text((x + ls + 16 * s, y + ls * 0.74), "NEWS", font=font("oswald-700", int(30 * s)), fill=RED_BRIGHT,
               anchor="lm")
        y += ls + 26 * s
    f_big = font("oswald-700", int(62 * s))
    d.text((x, y), "EVERY LEAGUE.", font=f_big, fill=WHITE)
    tw = d.textlength("EVERY LEAGUE. ", font=f_big)
    d.text((x + tw, y), "ONE HOME.", font=f_big, fill=RED_BRIGHT)
    y += 82 * s
    cx = draw_chevrons(d, x, y + 12 * s, RED_BRIGHT) if s >= 0.9 else x
    d.text((cx + (10 * s if s >= 0.9 else 0), y + 12 * s), "40+ LEAGUES  ·  5 CONTINENTS  ·  WORLDBASEBALLNEWS.ORG",
           font=font("figtree-800", int(19 * s)), fill=ON_DARK, anchor="lm")
    c.convert("RGB").save(out, "PNG")


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "posts"
    out.mkdir(parents=True, exist_ok=True)
    # personal profile: photo covers the bottom-left ~ 400 px, so text starts to its right
    banner(1584, 396, out / "linkedin-banner-profile-1584x396.png", text_x=470, map_box=(560, -20, 1100), top=0.22)
    # company page (2x): logo sits bottom-left, so text starts right of it
    banner(2256, 382, out / "linkedin-banner-company-1128x191@2x.png", text_x=520, map_box=(1080, -30, 1240),
           logo=False, top=0.30)
    print("ok")
