"""Visual: total GA4 users per calendar month (unique users per month, from the Data Hub tab ga4_monthly).

Usage: python tools/monthly_users.py <ga4_monthly.csv from finnkops-code/wbn-data> <out.png> [first YYYY-MM] [last YYYY-MM]
"""
import sys
from datetime import date
from pathlib import Path

import pandas as pd
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bot import MARGIN, ON_DARK, ON_DARK_2, PETROL_DEEP, PETROL_LINE, RED, RED_BRIGHT, WHITE, W, H, draw_chevrons, font

BAR = RED_BRIGHT


def fmt(n):
    return f"{n / 1000:.1f}K".replace(".0K", "K") if n >= 1000 else f"{n:,}"


def main(csv, out, first="2026-07", last="2026-12"):
    d = pd.read_csv(csv, dtype={"month": str})
    d = d[(d.month >= first) & (d.month <= last)].reset_index(drop=True)
    rows = [(date(int(m[:4]), int(m[5:7]), 1).strftime("%b").upper(), int(u)) for m, u in zip(d.month, d.totalUsers)]
    (fl, fu), (ll, lu), (pl, pu) = rows[0], rows[-1], rows[-2]

    c = Image.new("RGBA", (W, H), PETROL_DEEP + (255,))
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(g).ellipse([560, 300, 1500, 1200], fill=RED + (60,))
    c.alpha_composite(g.filter(ImageFilter.GaussianBlur(150)))
    dr = ImageDraw.Draw(c)
    dr.rectangle([0, 0, W, 6], fill=RED)
    x = draw_chevrons(dr, MARGIN, 82, RED_BRIGHT)
    lab = "WORLD BASEBALL NEWS · GROWTH"
    f_chip = font("figtree-800", 22)
    lw = dr.textlength(lab, font=f_chip)
    dr.rounded_rectangle([x + 8, 63, x + 8 + lw + 28, 101], radius=8, fill=RED)
    dr.text((x + 22, 82), lab, font=f_chip, fill=WHITE, anchor="lm")
    f = font("oswald-700", 104)
    dr.text((MARGIN, 120), "MONTHLY", font=f, fill=WHITE)
    dr.text((MARGIN, 228), "VISITORS.", font=f, fill=RED_BRIGHT)
    dr.text((MARGIN, 372), f"Total users per month on worldbaseballnews.org, {fl.title()}–{ll.title()} 2026",
            font=font("figtree-700", 26), fill=ON_DARK)

    stats = [(fmt(lu), f"USERS IN {ll}"), (f"×{lu / fu:.0f}", f"SINCE {fl}"), (f"{(lu / pu - 1) * 100:+.0f}%", f"VS {pl}")]
    cw = (W - 2 * MARGIN) / 3
    for i, (v, l) in enumerate(stats):
        cx = MARGIN + i * cw
        if i:
            dr.line([(cx, 440), (cx, 540)], fill=PETROL_LINE, width=2)
        tx = cx + (26 if i else 0)
        dr.text((tx, 510), v, font=font("oswald-700", 76), fill=WHITE, anchor="ls")
        dr.text((tx + 2, 546), l, font=font("figtree-800", 20), fill=ON_DARK_2, anchor="ls")

    top, base = 640, 1150
    left, right = MARGIN + 70, W - MARGIN
    vmax = max(u for _, u in rows)
    step = 2500 if vmax <= 15000 else 5000
    ymax = (vmax // step + 1) * step
    sc = (base - top) / ymax
    for v in range(0, ymax + 1, step):
        y = base - v * sc
        dr.line([(left, y), (right, y)], fill=PETROL_LINE, width=1)
        dr.text((left - 14, y), fmt(v) if v else "0", font=font("figtree-700", 19), fill=ON_DARK_2, anchor="rm")
    gw = (right - left) / len(rows)
    bw = gw * 0.56
    for i, (m, u) in enumerate(rows):
        cx = left + gw * (i + 0.5)
        h = u * sc
        dr.rounded_rectangle([cx - bw / 2, base - h, cx + bw / 2, base], radius=4, fill=BAR)
        dr.rectangle([cx - bw / 2, base - min(h, 6), cx + bw / 2, base], fill=BAR)
        dr.text((cx, base - h - 14), fmt(u), font=font("figtree-800", 22), fill=WHITE, anchor="ms")
        dr.text((cx, base + 30), m, font=font("oswald-600", 26), fill=WHITE if i == len(rows) - 1 else ON_DARK,
                anchor="mm")
    dr.text((MARGIN, 1238), "Total users = unique users per calendar month. Source: Google Analytics 4.",
            font=font("figtree-500", 17), fill=ON_DARK_2)
    dr.text((MARGIN, H - 54), "worldbaseballnews.org", font=font("figtree-700", 22), fill=ON_DARK, anchor="ls")
    c.convert("RGB").save(out, "PNG")
    return rows


if __name__ == "__main__":
    for r in main(*sys.argv[1:]):
        print(*r)
