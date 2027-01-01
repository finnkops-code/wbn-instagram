"""LinkedIn visual: monthly site growth (GA4 users + sessions), current month projected from its run rate.

Usage: python tools/linkedin_growth.py <ga4_daily.csv from finnkops-code/wbn-data> <out.png> [first-month YYYY-MM]
"""
import calendar
import sys
from pathlib import Path

import pandas as pd
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bot import MARGIN, ON_DARK, ON_DARK_2, PETROL_DEEP, PETROL_LINE, RED, RED_BRIGHT, WHITE, W, H, draw_chevrons, font

SESS = (226, 59, 59)    # #E23B3B  (validated pair on the dark petrol surface)
USERS = (79, 163, 217)  # #4FA3D9


def monthly(csv, first):
    d = pd.read_csv(csv, parse_dates=["date"])
    d["m"] = d.date.dt.to_period("M")
    g = d.groupby("m").agg(users=("activeUsers", "sum"), sessions=("sessions", "sum"), days=("date", "nunique"),
                           last=("date", "max"))
    g = g[g.index >= pd.Period(first)]
    rows = []
    for m, r in g.iterrows():
        n = calendar.monthrange(m.year, m.month)[1]
        partial = r["last"].day < n
        k = n / r["last"].day if partial else 1
        rows.append(dict(label=m.strftime("%b").upper(), users=int(r.users), sessions=int(r.sessions),
                         users_p=int(round(r.users * k)), sessions_p=int(round(r.sessions * k)), partial=partial,
                         through=r["last"]))
    return rows


def hatch(w, h, color):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for x in range(-h, w, 12):
        d.line([(x, h), (x + h, 0)], fill=color + (255,), width=3)
    return im


def bar(canvas, x, w, y_base, h_solid, h_total, color):
    d = ImageDraw.Draw(canvas)
    top = y_base - h_total
    if h_total > h_solid:  # projected part: outline + hatch
        ph = int(h_total - h_solid)
        m = Image.new("L", (int(w), ph + 4), 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, int(w) - 1, ph + 3], radius=4, fill=255)
        hat = hatch(int(w), ph + 4, color)
        canvas.paste(hat, (int(x), int(top)), Image.composite(hat.getchannel("A"), m, m))
        d.rounded_rectangle([x, top, x + w, top + ph + 4], radius=4, outline=color, width=2)
    if h_solid > 0:
        d.rounded_rectangle([x, y_base - h_solid, x + w, y_base], radius=4, fill=color)
        d.rectangle([x, y_base - min(h_solid, 6), x + w, y_base], fill=color)


def fmt(n):
    return f"{n / 1000:.1f}K".replace(".0K", "K") if n >= 1000 else str(n)


def main(csv, out, first="2026-06", title=("GET ON", "BOARD NOW."), lead_label=None):
    rows = monthly(csv, first)
    last, prev, base = rows[-1], rows[-2], rows[0]
    canvas = Image.new("RGBA", (W, H), PETROL_DEEP + (255,))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([560, 300, 1500, 1200], fill=RED + (60,))
    canvas.alpha_composite(glow.filter(ImageFilter.GaussianBlur(150)))
    d = ImageDraw.Draw(canvas)
    d.rectangle([0, 0, W, 6], fill=RED)
    x = draw_chevrons(d, MARGIN, 82, RED_BRIGHT)
    lab = "WORLD BASEBALL NEWS · GROWTH"
    f_chip = font("figtree-800", 22)
    lw = d.textlength(lab, font=f_chip)
    d.rounded_rectangle([x + 8, 63, x + 8 + lw + 28, 101], radius=8, fill=RED)
    d.text((x + 22, 82), lab, font=f_chip, fill=WHITE, anchor="lm")
    f = font("oswald-700", 104)
    d.text((MARGIN, 120), title[0], font=f, fill=WHITE)
    d.text((MARGIN, 228), title[1], font=f, fill=RED_BRIGHT)
    d.text((MARGIN, 372), f"Monthly visitors on worldbaseballnews.org, {base['label'].title()}–{last['label'].title()} 2026",
           font=font("figtree-700", 26), fill=ON_DARK)

    # headline numbers
    star = "*" if last["partial"] else ""
    stats = [(fmt(last["sessions_p"]), f"SESSIONS IN {last['label']}{star}"),
             (f"×{last['sessions_p'] / base['sessions']:.0f}", f"SINCE {base['label']}"),
             (f"+{(last['sessions_p'] / prev['sessions'] - 1) * 100:.0f}%", f"VS {prev['label']}")]
    cw = (W - 2 * MARGIN) / 3
    for i, (v, l) in enumerate(stats):
        cx = MARGIN + i * cw
        if i:
            d.line([(cx, 440), (cx, 540)], fill=PETROL_LINE, width=2)
        tx = cx + (26 if i else 0)
        d.text((tx, 510), v, font=font("oswald-700", 76), fill=WHITE, anchor="ls")
        d.text((tx + 2, 546), l, font=font("figtree-800", 20), fill=ON_DARK_2, anchor="ls")

    # chart
    top, base_y = 650, 1150
    left, right = MARGIN + 70, W - MARGIN
    vmax = max(max(r["sessions_p"], r["users_p"]) for r in rows)
    step = 5000
    ymax = (vmax // step + 1) * step
    sc = (base_y - top) / ymax
    f_ax = font("figtree-700", 19)
    for v in range(0, ymax + 1, step):
        y = base_y - v * sc
        d.line([(left, y), (right, y)], fill=PETROL_LINE, width=1)
        d.text((left - 14, y), fmt(v) if v else "0", font=f_ax, fill=ON_DARK_2, anchor="rm")
    gw = (right - left) / len(rows)
    bw = min(40, gw * 0.3)
    for i, r in enumerate(rows):
        cx = left + gw * (i + 0.5)
        bar(canvas, cx - bw - 1, bw, base_y, r["sessions"] * sc, r["sessions_p"] * sc, SESS)
        bar(canvas, cx + 1, bw, base_y, r["users"] * sc, r["users_p"] * sc, USERS)
        d = ImageDraw.Draw(canvas)
        d.text((cx, base_y + 30), r["label"], font=font("oswald-600", 24), fill=WHITE if r is last else ON_DARK, anchor="mm")
        if i >= len(rows) - 3:
            d.text((cx - bw / 2 - 1, base_y - r["sessions_p"] * sc - 16), fmt(r["sessions_p"]),
                   font=font("figtree-800", 20), fill=WHITE, anchor="ms")
    # legend
    ly = 600
    lx = left
    f_l = font("figtree-800", 20)
    legend = [("Sessions", SESS, False), ("Users", USERS, False)]
    if any(r["partial"] and r["through"].day < 28 for r in rows):
        legend.append(("Projected", ON_DARK, True))
    for name, col, proj in legend:
        if proj:
            canvas.alpha_composite(hatch(22, 22, ON_DARK), (int(lx), ly - 11))
            d.rectangle([lx, ly - 11, lx + 22, ly + 11], outline=ON_DARK, width=2)
        else:
            d.rounded_rectangle([lx, ly - 11, lx + 22, ly + 11], radius=4, fill=col)
        d.text((lx + 32, ly), name, font=f_l, fill=WHITE, anchor="lm")
        lx += 32 + d.textlength(name, font=f_l) + 34

    if last["partial"] and last["through"].day >= 28:
        note = (f"*{last['label'].title()} through the {last['through'].day}th, final day(s) estimated. "
                "Users = daily active users summed per month. Source: Google Analytics 4.")
    elif last["partial"]:
        note = (f"*{last['label'].title()} projected from the run rate through {last['through']:%b} {last['through'].day}. "
                "Users = daily active users summed per month. Source: Google Analytics 4.")
    else:
        note = "Users = daily active users summed per month. Source: Google Analytics 4."
    d.text((MARGIN, 1238), note, font=font("figtree-500", 17), fill=ON_DARK_2)
    d.text((MARGIN, H - 54), "worldbaseballnews.org/partners", font=font("figtree-700", 22), fill=ON_DARK, anchor="ls")
    canvas.convert("RGB").save(out, "PNG")
    return rows


if __name__ == "__main__":
    rows = main(sys.argv[1], sys.argv[2], *(sys.argv[3:4]))
    for r in rows:
        print(r["label"], r["sessions"], r["users"], "->", r["sessions_p"], r["users_p"] if r["partial"] else "")
