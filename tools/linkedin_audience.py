"""LinkedIn B2B awareness visual: audience growth on the site (GA4) + newsletter subscribers.

Usage: python tools/linkedin_audience.py <ga4_daily.csv> <out.png> <first YYYY-MM> <subs "Oct:8,Nov:33,Dec:845">
Subscriber counts are passed in (cumulative, end of month) so no subscriber data lives in this repo.
"""
import calendar
import sys
from pathlib import Path

import pandas as pd
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bot import (MARGIN, ON_DARK, ON_DARK_2, PETROL_DEEP, PETROL_LINE, PETROL_MID, RED, RED_BRIGHT, WHITE, W, H,
                 draw_chevrons, font)

GOLD = (222, 184, 96)


def fmt(n):
    return f"{n / 1000:.1f}K".replace(".0K", "K") if n >= 1000 else f"{n:,}"


def monthly(csv, first):
    d = pd.read_csv(csv, parse_dates=["date"])
    d["m"] = d.date.dt.to_period("M")
    g = d.groupby("m").agg(s=("sessions", "sum"), last=("date", "max"))
    out = []
    for m, r in g[g.index >= pd.Period(first)].iterrows():
        n = calendar.monthrange(m.year, m.month)[1]
        k = n / r["last"].day
        out.append((m.strftime("%b").upper(), int(round(r.s * k)), r["last"].day < n))
    return out


def card(c, box, fill=PETROL_MID, r=22):
    sh = Image.new("RGBA", c.size, (0, 0, 0, 0))
    x0, y0, x1, y1 = box
    ImageDraw.Draw(sh).rounded_rectangle([x0 + 6, y0 + 12, x1 + 6, y1 + 12], radius=r, fill=(0, 0, 0, 90))
    c.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
    ImageDraw.Draw(c).rounded_rectangle(box, radius=r, fill=fill)


def main(csv, out, first, subs, sub_note="Newsletter: active subscribers, end of month."):
    rows = monthly(csv, first)
    subs = [(k.strip().upper(), int(v)) for k, v in (p.split(":") for p in subs.split(","))]
    c = Image.new("RGBA", (W, H), PETROL_DEEP + (255,))
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(g)
    gd.ellipse([500, -250, 1400, 550], fill=RED + (80,))
    gd.ellipse([-300, 800, 500, 1500], fill=PETROL_MID + (200,))
    c.alpha_composite(g.filter(ImageFilter.GaussianBlur(150)))
    d = ImageDraw.Draw(c)
    d.rectangle([0, 0, W, 6], fill=RED)

    # header
    x = draw_chevrons(d, MARGIN, 76, RED_BRIGHT)
    d.text((x + 10, 77), "AUDIENCE UPDATE · 2026", font=font("figtree-800", 22), fill=ON_DARK, anchor="lm")
    f = font("oswald-700", 92)
    d.text((MARGIN, 112), "OUR AUDIENCE", font=f, fill=WHITE)
    d.text((MARGIN, 208), "KEEPS GROWING.", font=f, fill=RED_BRIGHT)

    # --- website card with area chart
    cx0, cy0, cx1, cy1 = MARGIN, 350, W - MARGIN, 880
    card(c, (cx0, cy0, cx1, cy1))
    d = ImageDraw.Draw(c)
    d.text((cx0 + 36, cy0 + 40), "WEBSITE", font=font("figtree-800", 20), fill=ON_DARK_2)
    d.text((cx0 + 36, cy0 + 66), "Monthly sessions", font=font("oswald-600", 34), fill=WHITE)
    last, firstm = rows[-1], rows[0]
    d.text((cx1 - 36, cy0 + 100), fmt(last[1]), font=font("oswald-700", 84), fill=WHITE, anchor="rs")
    d.text((cx1 - 36, cy0 + 132), f"IN {last[0]}{'*' if last[2] else ''}  ·  ×{last[1] / firstm[1]:.0f} SINCE {firstm[0]}",
           font=font("figtree-800", 19), fill=GOLD, anchor="rs")
    px0, px1, py0, py1 = cx0 + 60, cx1 - 60, cy0 + 190, cy1 - 80
    vmax = max(v for _, v, _ in rows) * 1.1
    pts = [(px0 + i * (px1 - px0) / (len(rows) - 1), py1 - v / vmax * (py1 - py0)) for i, (_, v, _) in enumerate(rows)]
    for k in range(1, 4):
        y = py1 - k * (py1 - py0) / 4
        d.line([(px0, y), (px1, y)], fill=PETROL_LINE, width=1)
    area = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ad = ImageDraw.Draw(area)
    poly = [(px0, py1)] + pts + [(px1, py1)]
    ad.polygon(poly, fill=RED_BRIGHT + (255,))
    grad = Image.new("L", (W, H), 0)
    gdr = ImageDraw.Draw(grad)
    for y in range(int(py0) - 40, int(py1) + 1):
        gdr.line([(0, y), (W, y)], fill=int(150 * (1 - (y - py0 + 40) / (py1 - py0 + 40)) + 20))
    area.putalpha(Image.composite(grad, Image.new("L", (W, H), 0), area.getchannel("A")))
    c.alpha_composite(area)
    d = ImageDraw.Draw(c)
    d.line(pts, fill=RED_BRIGHT, width=5, joint="curve")
    d.line([(px0, py1), (px1, py1)], fill=ON_DARK_2, width=2)
    for i, ((lab, v, _), (x_, y_)) in enumerate(zip(rows, pts)):
        big = i == len(rows) - 1
        rr = 10 if big else 7
        d.ellipse([x_ - rr, y_ - rr, x_ + rr, y_ + rr], fill=RED_BRIGHT, outline=WHITE, width=3)
        if i >= len(rows) - 3 or i == 0:
            d.text((x_, y_ - 20), fmt(v), font=font("figtree-800", 21), fill=WHITE, anchor="ms")
        d.text((x_, py1 + 30), lab, font=font("oswald-600", 24), fill=WHITE if big else ON_DARK, anchor="mm")

    # --- newsletter card + reach card
    ny0, ny1 = 910, 1170
    mid = W / 2 + 10
    card(c, (MARGIN, ny0, mid - 14, ny1))
    d = ImageDraw.Draw(c)
    d.text((MARGIN + 32, ny0 + 38), "NEWSLETTER", font=font("figtree-800", 20), fill=ON_DARK_2)
    d.text((MARGIN + 32, ny0 + 160), fmt(subs[-1][1]), font=font("oswald-700", 96), fill=WHITE, anchor="ls")
    d.text((MARGIN + 34, ny0 + 184), "subscribers, every Mon & Thu", font=font("figtree-700", 21), fill=ON_DARK)
    prev = subs[-2]
    d.text((MARGIN + 34, ny0 + 214), f"×{subs[-1][1] / prev[1]:.0f} vs end of {prev[0].title()} ({prev[1]})",
           font=font("figtree-800", 20), fill=GOLD)

    card(c, (mid + 14, ny0, W - MARGIN, ny1), fill=RED)
    d = ImageDraw.Draw(c)
    rx = mid + 46
    d.text((rx, ny0 + 38), "FOR BRANDS", font=font("figtree-800", 20), fill=(255, 215, 215))
    for i, t in enumerate(["AD SLOTS", "OPEN FOR 2027"]):
        d.text((rx, ny0 + 62 + i * 48), t, font=font("oswald-700", 42), fill=WHITE)
    for i, t in enumerate(["Website display", "Newsletter partner slot", "Partner content"]):
        d.text((rx, ny0 + 168 + i * 25), "›  " + t, font=font("figtree-700", 19), fill=WHITE)

    # footer
    d.text((MARGIN, 1232), "worldbaseballnews.org/partners", font=font("figtree-800", 28), fill=WHITE)
    note = "Sessions: Google Analytics 4, bot traffic excluded."
    if last[2]:
        note = f"*{last[0].title()} includes an estimate for the final day. " + note
    d.text((MARGIN, 1282), note, font=font("figtree-500", 16), fill=ON_DARK_2)
    d.text((MARGIN, 1304), sub_note, font=font("figtree-500", 16), fill=ON_DARK_2)
    c.convert("RGB").save(out, "PNG")
    return rows


if __name__ == "__main__":
    for r in main(*sys.argv[1:6]):
        print(*r)
