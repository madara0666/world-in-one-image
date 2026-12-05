#!/usr/bin/env python3
"""
THE WORLD IN ONE IMAGE -- deterministic newspaper-poster generator.

Draws a 1024x1024 front-page style poster with Pillow and writes it as a PNG.
Fully deterministic: no randomness, no timestamps, no network access.
Running it twice produces byte-identical output.

Usage:
    python3 main.py [output_path]      (default: /output/entry.png)
"""

import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

# --------------------------------------------------------------------------
# Palette
# --------------------------------------------------------------------------
CREAM = (244, 236, 216)      # #f4ecd8 paper
INK = (26, 26, 26)           # near-black
NAVY = (22, 50, 79)          # #16324f
RED = (179, 49, 42)          # #b3312a
YELLOW = (242, 194, 48)      # trefoil disc
ORANGE = (224, 122, 42)      # flame
SAND = (217, 184, 120)       # desert
GRAY = (120, 128, 138)       # buildings
LIGHT_GRAY = (198, 200, 196)
GREEN = (74, 110, 60)        # continents
HEAT = (214, 96, 74)         # heat shading

W = H = 1024

# --------------------------------------------------------------------------
# Fonts: first existing path in the chain wins (all bold sans faces).
# --------------------------------------------------------------------------
FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def load_font(size):
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def text_w(draw, text, font):
    return draw.textlength(text, font=font)


def fit_font(draw, text, max_width, start_size, min_size=12):
    """Largest font (<= start_size) whose single-line width fits max_width."""
    size = start_size
    while size > min_size:
        font = load_font(size)
        if text_w(draw, text, font) <= max_width:
            return font
        size -= 2
    return load_font(min_size)


def wrap_text(draw, text, font, max_width):
    """Greedy word wrap; returns a list of lines."""
    words = text.split()
    lines = []
    current = ""
    for word in words:
        trial = word if not current else current + " " + word
        if text_w(draw, trial, font) <= max_width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def draw_centered(draw, cx, y, text, font, fill):
    w = text_w(draw, text, font)
    draw.text((cx - w / 2, y), text, font=font, fill=fill)


# --------------------------------------------------------------------------
# Icons. Each takes (draw, img, x0, y0) where (x0, y0) is the top-left of a
# 454 x 96 icon zone inside a panel.
# --------------------------------------------------------------------------

def icon_radiation(draw, img, x0, y0):
    # Factory: main block + two chimneys along the bottom of the zone.
    base_y = y0 + 92
    draw.rectangle([x0 + 30, base_y - 34, x0 + 250, base_y], fill=GRAY, outline=INK, width=3)
    draw.rectangle([x0 + 55, base_y - 62, x0 + 75, base_y - 34], fill=GRAY, outline=INK, width=3)
    draw.rectangle([x0 + 105, base_y - 54, x0 + 123, base_y - 34], fill=GRAY, outline=INK, width=3)
    for i in range(5):  # windows
        wx = x0 + 150 + i * 19
        draw.rectangle([wx, base_y - 24, wx + 10, base_y - 12], fill=CREAM)
    draw.line([x0 + 10, base_y, x0 + 300, base_y], fill=INK, width=3)
    # Radiation trefoil on a yellow disc, right of the factory.
    cx, cy, r = x0 + 360, y0 + 46, 42
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=YELLOW, outline=INK, width=3)
    for start in (240, 0, 120):  # blades centred up / lower-right / lower-left
        draw.pieslice([cx - 30, cy - 30, cx + 30, cy + 30], start, start + 60, fill=INK)
    draw.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=INK)


def icon_phone_fake(draw, img, x0, y0):
    # Rotary telephone, left side.
    base_y = y0 + 88
    draw.rounded_rectangle([x0 + 40, base_y - 30, x0 + 230, base_y], radius=8,
                           fill=NAVY, outline=INK, width=3)
    # Handset: thick arc plus end blocks.
    draw.arc([x0 + 45, y0 + 2, x0 + 225, y0 + 62], 180, 360, fill=INK, width=13)
    draw.rectangle([x0 + 38, y0 + 22, x0 + 66, base_y - 44], fill=INK)
    draw.rectangle([x0 + 204, y0 + 22, x0 + 232, base_y - 44], fill=INK)
    # Dial.
    dcx, dcy = x0 + 135, base_y - 42
    draw.ellipse([dcx - 21, dcy - 21, dcx + 21, dcy + 21], fill=CREAM, outline=INK, width=3)
    for k in range(8):
        a = math.radians(k * 45)
        hx, hy = dcx + 13 * math.cos(a), dcy + 13 * math.sin(a)
        draw.ellipse([hx - 2.5, hy - 2.5, hx + 2.5, hy + 2.5], fill=INK)
    draw.ellipse([dcx - 5, dcy - 5, dcx + 5, dcy + 5], fill=INK)
    # FAKE stamp: drawn on its own layer, rotated, pasted over the phone.
    # Sized/placed so the rotated stamp stays inside the icon zone.
    stamp = Image.new("RGBA", (180, 74), (0, 0, 0, 0))
    sd = ImageDraw.Draw(stamp)
    sd.rectangle([5, 5, 175, 69], outline=RED + (255,), width=6)
    sfont = load_font(46)
    draw_centered(sd, 90, 13, "FAKE", sfont, RED + (255,))
    stamp = stamp.rotate(12, expand=True, resample=Image.BICUBIC)
    img.paste(stamp, (x0 + 245, y0 - 4), stamp)


def icon_missile(draw, img, x0, y0):
    # Desert band + simple base blocks.
    draw.rectangle([x0 + 6, y0 + 68, x0 + 448, y0 + 96], fill=SAND)
    draw.rectangle([x0 + 26, y0 + 50, x0 + 92, y0 + 72], fill=GRAY, outline=INK, width=2)
    draw.rectangle([x0 + 110, y0 + 56, x0 + 168, y0 + 72], fill=GRAY, outline=INK, width=2)
    draw.rectangle([x0 + 330, y0 + 48, x0 + 342, y0 + 72], fill=GRAY, outline=INK, width=2)
    draw.rectangle([x0 + 320, y0 + 40, x0 + 352, y0 + 50], fill=GRAY, outline=INK, width=2)
    draw.line([x0 + 6, y0 + 72, x0 + 448, y0 + 72], fill=INK, width=2)
    # Missile drawn directly with polygon maths (pointing up-left), sized to
    # stay inside the icon zone. u = nose direction, p = perpendicular.
    tx, ty = x0 + 268, y0 + 70                      # tail centre
    ux, uy = -0.94, -0.34
    px_, py_ = -uy, ux

    def pt(along, perp):
        return (tx + ux * along + px_ * perp, ty + uy * along + py_ * perp)

    # Flame (behind the tail).
    draw.polygon([pt(0, 13), pt(-42, 0), pt(0, -13)], fill=ORANGE)
    draw.polygon([pt(0, 7), pt(-26, 0), pt(0, -7)], fill=YELLOW)
    # Tail fins.
    draw.polygon([pt(6, 10), pt(0, 27), pt(-18, 12)], fill=GRAY, outline=INK)
    draw.polygon([pt(6, -10), pt(0, -27), pt(-18, -12)], fill=GRAY, outline=INK)
    # Body + nose cone.
    draw.polygon([pt(128, 12), pt(165, 0), pt(128, -12), pt(0, -12), pt(0, 12)],
                 fill=NAVY, outline=INK)
    draw.polygon([pt(140, 8), pt(165, 0), pt(140, -8)], fill=RED)
    # Anchor symbol, top-right.
    ax, ay = x0 + 408, y0 + 8
    draw.ellipse([ax - 6, ay, ax + 6, ay + 12], outline=NAVY, width=3)
    draw.line([ax, ay + 12, ax, ay + 46], fill=NAVY, width=4)
    draw.line([ax - 13, ay + 22, ax + 13, ay + 22], fill=NAVY, width=4)
    draw.arc([ax - 17, ay + 24, ax + 17, ay + 58], 0, 180, fill=NAVY, width=4)
    draw.polygon([(ax - 17, ay + 40), (ax - 24, ay + 30), (ax - 8, ay + 32)], fill=NAVY)
    draw.polygon([(ax + 17, ay + 40), (ax + 24, ay + 30), (ax + 8, ay + 32)], fill=NAVY)


def icon_chart_bank(draw, img, x0, y0):
    # Falling line chart, left half.
    ox, oy = x0 + 36, y0 + 88
    draw.line([ox, y0 + 8, ox, oy], fill=INK, width=3)
    draw.line([ox, oy, x0 + 218, oy], fill=INK, width=3)
    pts = [(ox + 8, y0 + 24), (ox + 48, y0 + 36), (ox + 84, y0 + 30),
           (ox + 118, y0 + 54), (ox + 152, y0 + 66), (ox + 178, y0 + 82)]
    draw.line(pts, fill=RED, width=5, joint="curve")
    ex, ey = pts[-1]
    draw.polygon([(ex + 14, ey + 4), (ex - 4, ey - 8), (ex - 2, ey + 12)], fill=RED)
    # Bank building, right half.
    bx = x0 + 268
    draw.polygon([(bx + 8, y0 + 30), (bx + 168, y0 + 30), (bx + 88, y0 + 4)], fill=NAVY)
    draw.rectangle([bx, y0 + 34, bx + 176, y0 + 40], fill=NAVY)
    for i in range(4):
        cx0 = bx + 16 + i * 40
        draw.rectangle([cx0, y0 + 44, cx0 + 14, y0 + 76], fill=LIGHT_GRAY, outline=INK, width=2)
    draw.rectangle([bx - 4, y0 + 78, bx + 180, y0 + 88], fill=NAVY)


def icon_convoy(draw, img, x0, y0):
    # Skyline with dome + minaret (behind vehicles).
    draw.rectangle([x0 + 250, y0 + 44, x0 + 300, y0 + 74], fill=GRAY)
    draw.pieslice([x0 + 316, y0 + 18, x0 + 386, y0 + 74], 180, 360, fill=GRAY, outline=INK, width=2)
    draw.line([x0 + 351, y0 + 4, x0 + 351, y0 + 20], fill=INK, width=3)
    draw.rectangle([x0 + 404, y0 + 22, x0 + 416, y0 + 74], fill=GRAY)
    draw.polygon([(x0 + 402, y0 + 22), (x0 + 418, y0 + 22), (x0 + 410, y0 + 8)], fill=GRAY)
    draw.line([x0 + 6, y0 + 92, x0 + 448, y0 + 92], fill=INK, width=3)
    # Flags on poles (behind the lead vehicle).
    flag_cols = [RED, NAVY, GREEN]
    for i, col in enumerate(flag_cols):
        fx = x0 + 96 + i * 34
        draw.line([fx, y0 + 18, fx, y0 + 58], fill=INK, width=3)
        draw.rectangle([fx, y0 + 18, fx + 24, y0 + 32], fill=col)
    # Two armoured vehicles.
    for vx, s in ((x0 + 60, 1.0), (x0 + 268, 0.82)):
        wdt, hgt = int(190 * s), int(40 * s)
        vy = y0 + 92 - hgt
        draw.rounded_rectangle([vx, vy, vx + wdt, y0 + 92], radius=int(8 * s),
                               fill=NAVY, outline=INK, width=3)
        draw.polygon([(vx + wdt, vy + 6), (vx + wdt + int(22 * s), y0 + 84),
                      (vx + wdt, y0 + 84)], fill=NAVY, outline=INK)
        tw = int(64 * s)
        draw.rectangle([vx + 52 * s, vy - 14 * s, vx + 52 * s + tw, vy + 2],
                       fill=NAVY, outline=INK, width=2)
        draw.line([vx + 52 * s + tw, vy - 8 * s, vx + 52 * s + tw + 34 * s, vy - 12 * s],
                  fill=INK, width=max(2, int(4 * s)))
        for i in range(3):
            wx = vx + int((30 + i * 62) * s)
            r = int(11 * s)
            draw.ellipse([wx - r, y0 + 92 - 2 * r, wx + r, y0 + 92], fill=INK)
            draw.ellipse([wx - 4, y0 + 92 - r - 4, wx + 4, y0 + 92 - r + 4], fill=CREAM)


def icon_globe(draw, img, x0, y0):
    # Globe.
    cx, cy, r = x0 + 150, y0 + 48, 44
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(168, 200, 224), outline=NAVY, width=4)
    draw.pieslice([cx - r, cy - 6, cx + r, cy + r], 0, 180, fill=HEAT)  # hot lower half
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=NAVY, width=4)
    # Continent blobs.
    draw.ellipse([cx - 30, cy - 28, cx - 6, cy - 8], fill=GREEN)
    draw.ellipse([cx + 4, cy - 20, cx + 28, cy - 2], fill=GREEN)
    draw.ellipse([cx - 12, cy + 12, cx + 10, cy + 30], fill=GREEN)
    draw.arc([cx - r, cy - r, cx + r, cy + r], 90, 270, fill=NAVY, width=2)
    # Heat waves above the globe.
    for i, hx in enumerate((cx - 26, cx, cx + 26)):
        draw.arc([hx - 9, y0 - 2 - i * 2, hx + 9, y0 + 16 - i * 2], 270, 450, fill=RED, width=3)
    # Thermometer, right side.
    tx = x0 + 330
    draw.rounded_rectangle([tx, y0 + 2, tx + 22, y0 + 66], radius=11, fill=CREAM, outline=INK, width=3)
    draw.ellipse([tx - 9, y0 + 56, tx + 31, y0 + 96], fill=RED, outline=INK, width=3)
    draw.rectangle([tx + 7, y0 + 34, tx + 15, y0 + 66], fill=RED)
    for i in range(4):
        ty = y0 + 10 + i * 13
        draw.line([tx + 24, ty, tx + 34, ty], fill=INK, width=2)


PANELS = [
    (icon_radiation, "BLAST AT RUSSIA\u2019S NUCLEAR CITY",
     "5 DEAD IN SAROV \u00b7 NO RADIATION LEAK"),
    (icon_phone_fake, "KREMLIN\u2019S FAKE TRANSCRIPT",
     "LONDON & PARIS: IT\u2019S A LIE"),
    (icon_missile, "HOUTHI STRIKE KILLS SYRIA\u2019S NAVY CHIEF",
     "SAUDI BASE HIT AS IRAN WAR WIDENS"),
    (icon_chart_bank, "US SHEDS 6,000 JOBS",
     "NOVEMBER DIP BEFORE THE FED MEETS"),
    (icon_convoy, "US-LED FORCE READIES TO ENTER GAZA",
     "DEPLOYMENT EXPECTED WITHIN A MONTH"),
    (icon_globe, "STRONGEST EL NI\u00d1O ON RECORD",
     "UN WARNS IT WILL LAST INTO NEXT YEAR"),
]


# --------------------------------------------------------------------------
# Poster assembly
# --------------------------------------------------------------------------

def build_poster():
    img = Image.new("RGB", (W, H), CREAM)
    draw = ImageDraw.Draw(img)

    # Page frame: heavy outer rule + thin inner rule.
    draw.rectangle([10, 10, W - 11, H - 11], outline=INK, width=5)
    draw.rectangle([20, 20, W - 21, H - 21], outline=INK, width=1)

    # Masthead.
    title_font = fit_font(draw, "THE WORLD IN ONE IMAGE", 950, 74)
    draw_centered(draw, W // 2, 30, "THE WORLD IN ONE IMAGE", title_font, NAVY)
    date_font = load_font(27)
    draw_centered(draw, W // 2, 112, "THURSDAY \u00b7 4 DECEMBER 2026", date_font, RED)
    draw.line([36, 106, 300, 106], fill=INK, width=2)
    draw.line([724, 106, 988, 106], fill=INK, width=2)
    draw.line([36, 150, 988, 150], fill=RED, width=4)

    # Panel grid: 2 columns x 3 rows.
    grid_top, grid_bottom = 164, 940
    margin, gap = 30, 12
    col_w = (W - 2 * margin - gap) // 2            # 476
    row_h = (grid_bottom - grid_top - 2 * gap) // 3  # 250

    for idx, (icon_fn, headline, sub) in enumerate(PANELS):
        col, row = idx % 2, idx // 2
        px = margin + col * (col_w + gap)
        py = grid_top + row * (row_h + gap)
        draw.rectangle([px, py, px + col_w, py + row_h], outline=INK, width=3)

        # Icon zone.
        icon_fn(draw, img, px + 11, py + 8)
        draw = ImageDraw.Draw(img)  # refresh after any pastes

        cx = px + col_w // 2
        inner_w = col_w - 28

        # Headline: shrink from 31px until it wraps to at most 3 lines.
        size = 31
        while size > 18:
            hfont = load_font(size)
            lines = wrap_text(draw, headline, hfont, inner_w)
            if len(lines) <= 3:
                break
            size -= 2
        hfont = load_font(size)
        lines = wrap_text(draw, headline, hfont, inner_w)
        line_h = int(size * 1.18)
        hy = py + 116
        for line in lines:
            draw_centered(draw, cx, hy, line, hfont, NAVY)
            hy += line_h

        # Sub-caption in red, up to 2 lines.
        sfont = load_font(19)
        slines = wrap_text(draw, sub, sfont, inner_w)
        sy = hy + 5
        for line in slines[:2]:
            draw_centered(draw, cx, sy, line, sfont, RED)
            sy += 24

    # Footer strip.
    draw.rectangle([20, 952, W - 21, 1003], fill=NAVY)
    footer = "SIX KEY DEVELOPMENTS \u00b7 DECEMBER 4, 2026 \u00b7 GLOBAL NEWS SUMMARY"
    ffont = fit_font(draw, footer, 940, 24, min_size=14)
    bbox = draw.textbbox((0, 0), footer, font=ffont)
    th = bbox[3] - bbox[1]
    draw_centered(draw, W // 2, 952 + (51 - th) // 2 - bbox[1], footer, ffont, CREAM)

    return img


def main():
    out_path = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    out_dir = os.path.dirname(os.path.abspath(out_path))
    os.makedirs(out_dir, exist_ok=True)
    img = build_poster()
    img.save(out_path, format="PNG")
    print("wrote", out_path)


if __name__ == "__main__":
    main()
