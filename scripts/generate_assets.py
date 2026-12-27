#!/usr/bin/env python3
"""Deterministic visual asset generator for SCHEMA ZERO.

Outputs source PNGs to /assets_src and Android resources to app/src/main/res/drawable*.
"""
import math
import os
import random

from PIL import Image, ImageDraw

import portraits
from artkit import (CRIMSON, GREEN, INK, PAPER, RES, SRC, TAPE, YELLOW, Ink, distress, font, torn_edge)

DRAWABLE = os.path.join(RES, "drawable")
NODPI = os.path.join(RES, "drawable-nodpi")


def hexc(c, a=None):
    s = "%02X%02X%02X" % c
    return "#" + (("%02X" % a) if a is not None else "") + s


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def vector(w, h, body, vw=None, vh=None):
    return ('<vector xmlns:android="http://schemas.android.com/apk/res/android"\n'
            f'    android:width="{w}dp" android:height="{h}dp"\n'
            f'    android:viewportWidth="{vw or w}" android:viewportHeight="{vh or h}">\n{body}</vector>\n')


def path(d, fill=None, stroke=None, width=2.0, alpha=None, cap="round"):
    a = [f'android:pathData="{d}"']
    a.append(f'android:fillColor="{fill}"' if fill else 'android:fillColor="#00000000"')
    if stroke:
        a += [f'android:strokeColor="{stroke}"', f'android:strokeWidth="{width}"',
              f'android:strokeLineCap="{cap}"', 'android:strokeLineJoin="round"']
    if alpha is not None:
        a.append(f'android:fillAlpha="{alpha}"')
    return "    <path " + " ".join(a) + " />\n"


def poly_d(pts, close=True):
    return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + ("Z" if close else "")


# ---------------------------------------------------------------- portraits
def gen_portraits():
    os.makedirs(os.path.join(SRC, "portraits"), exist_ok=True)
    os.makedirs(NODPI, exist_ok=True)
    for name in portraits.PORTRAITS:
        img = portraits.render(name).convert("RGB")
        assert img.size == (512, 512)
        img.save(os.path.join(SRC, "portraits", name + ".png"))
        img.save(os.path.join(NODPI, name + ".webp"), "WEBP", quality=88, method=6)
    return len(portraits.PORTRAITS)


# ---------------------------------------------------------------- stamps
def stamp(name, lines, color, w=560, h=240, angle=-7, seed=1, sub=None):
    ss = 2
    img = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    m = 14 * ss
    d.rounded_rectangle([m, m, w * ss - m, h * ss - m], radius=18 * ss, outline=color + (255,), width=10 * ss)
    d.rounded_rectangle([m + 18 * ss, m + 18 * ss, w * ss - m - 18 * ss, h * ss - m - 18 * ss], radius=8 * ss,
                        outline=color + (255,), width=3 * ss)
    n = len(lines)
    size = (86 if n == 1 else 62) * ss
    f = font("inter_bold", size)
    while max(d.textlength(t, font=f) for t in lines) > (w - 110) * ss:
        size -= 2 * ss
        f = font("inter_bold", size)
    total = n * size * 1.05
    y = (h * ss - total) / 2 + size * 0.52 - (10 * ss if sub else 0)
    for t in lines:
        d.text((w * ss / 2, y), t, font=f, fill=color + (255,), anchor="mm")
        y += size * 1.05
    if sub:
        d.text((w * ss / 2, h * ss - m - 40 * ss), sub, font=font("jetbrains_mono_semibold", 17 * ss), fill=color + (255,), anchor="mm")
    img = img.rotate(angle, resample=Image.BICUBIC, expand=True).resize(
        (int((w + 60)), int((h + 90))), Image.LANCZOS)
    img = distress(img, seed, 0.30)
    save_raster(name, img, "stamps")


def crest():
    c = Ink(400, 400, 3, bg=None)
    c.ellipse(200, 200, 186, 186, fill=PAPER, outline=INK, width=9)
    c.ellipse(200, 200, 166, 166, fill=None, outline=INK, width=2.5)
    for k in range(16):
        a = k * math.pi / 8
        r0, r1 = 62, (112 if k % 2 == 0 else 92)
        c.shape([(200 + r0 * math.cos(a - 0.11), 180 + r0 * math.sin(a - 0.11)),
                 (200 + r1 * math.cos(a), 180 + r1 * math.sin(a)),
                 (200 + r0 * math.cos(a + 0.11), 180 + r0 * math.sin(a + 0.11))], fill=INK, outline=None, smooth=False)
    c.ellipse(200, 180, 52, 52, fill=YELLOW, outline=INK, width=6)
    c.rect(20, 236, 380, 400, fill=PAPER, outline=None)
    c.stroke([(52, 238), (348, 238)], INK, 5, smooth=False)
    c.text((200, 276), "HELIOS AI", "newsreader_bold", 46, INK, "mm")
    c.text((200, 316), "INCIDENT DESK", "jetbrains_mono_semibold", 17, INK, "mm")
    c.ellipse(200, 200, 186, 186, fill=None, outline=INK, width=9)
    img = c.done()
    mask = Image.new("L", (400, 400), 0)
    ImageDraw.Draw(mask).ellipse([10, 10, 390, 390], fill=255)
    img.putalpha(mask)
    save_raster("crest_helios_ai", img, "stamps")


def badge(name, tier, label, color):
    c = Ink(300, 340, 3, bg=None)
    shield = [(150, 14), (280, 52), (280, 180), (236, 268), (150, 326), (64, 268), (20, 180), (20, 52)]
    c.shape(shield, fill=PAPER, outline=INK, width=9, smooth=False)
    inner = [(150, 40), (256, 72), (256, 176), (218, 250), (150, 296), (82, 250), (44, 176), (44, 72)]
    c.shape(inner, fill=color, outline=INK, width=3, smooth=False)
    c.text((150, 132), tier, "newsreader_bold", 104, INK, "mm")
    c.rect(40, 196, 260, 240, fill=INK, outline=None)
    c.text((150, 218), label, "jetbrains_mono_extrabold", 30, PAPER, "mm")
    save_raster(name, c.done(), "stamps")


def save_raster(name, img, sub):
    os.makedirs(os.path.join(SRC, sub), exist_ok=True)
    img.save(os.path.join(SRC, sub, name + ".png"))
    img.save(os.path.join(NODPI, name + ".webp"), "WEBP", quality=90, method=6)


def gen_stamps():
    stamp("stamp_agent_isolated", ["AGENT", "ISOLATED"], CRIMSON, seed=1, angle=-8)
    stamp("stamp_clearance_granted", ["CLEARANCE", "GRANTED"], GREEN, seed=2, angle=-5)
    stamp("stamp_tamper_detected", ["TAMPER", "DETECTED"], CRIMSON, seed=3, angle=6)
    stamp("stamp_access_revoked", ["ACCESS", "REVOKED"], CRIMSON, seed=4, angle=-10)
    stamp("stamp_case_closed", ["CASE CLOSED"], INK, seed=5, angle=-6, h=200, sub="HELIOS AI // INCIDENT DESK")
    crest()
    badge("badge_l1_read", "L1", "READ", TAPE)
    badge("badge_l2_audit", "L2", "AUDIT", YELLOW)
    badge("badge_l3_kernel", "L3", "KERNEL", CRIMSON)
    return 9


# ---------------------------------------------------------------- paper vectors
def gen_paper_vectors():
    os.makedirs(os.path.join(SRC, "paper"), exist_ok=True)
    n = 0
    # torn edges: 360 x 14 strips, paper below (top) / above (bottom) the tear
    for name, seed, top in (("torn_edge_top", 31, True), ("torn_edge_bottom", 47, False)):
        edge = torn_edge(360, 10, seed, 9)
        pts = ([(x, y) for x, y in edge] + [(360, 14), (0, 14)]) if top else \
              ([(0, 0), (360, 0)] + [(x, 14 - y) for x, y in reversed(edge)])
        pts = [(min(360.0, max(0.0, x)), y) for x, y in pts]
        write(os.path.join(DRAWABLE, name + ".xml"), vector(360, 14, path(poly_d(pts), fill=hexc(PAPER))))
        img = Image.new("RGBA", (1440, 56), (0, 0, 0, 0))
        ImageDraw.Draw(img).polygon([(x * 4, y * 4) for x, y in pts], fill=PAPER + (255,))
        img.save(os.path.join(SRC, "paper", name + ".png"))
        n += 1
    # masking tape at 3 angles
    for i, ang in enumerate((-8, 4, -32)):
        r = random.Random(60 + i)
        w, h = 96, 30
        left = [(r.uniform(0, 4), y) for y in range(h, -1, -5)]
        right = [(w - r.uniform(0, 4), y) for y in range(0, h + 1, 5)]
        base = left + right
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        rot = [((x - w / 2) * ca - (y - h / 2) * sa + 60, (x - w / 2) * sa + (y - h / 2) * ca + 40) for x, y in base]
        body = path(poly_d(rot), fill=hexc(TAPE), alpha=0.75)
        mid = [((x - w / 2) * ca - (y - h / 2) * sa + 60, (x - w / 2) * sa + (y - h / 2) * ca + 40) for x, y in ((6, 9), (w - 6, 9))]
        body += path(poly_d(mid, False), stroke="#33FFFFFF", width=3)
        write(os.path.join(DRAWABLE, f"tape_{i + 1}.xml"), vector(120, 80, body))
        img = Image.new("RGBA", (480, 320), (0, 0, 0, 0))
        ImageDraw.Draw(img).polygon([(x * 4, y * 4) for x, y in rot], fill=TAPE + (191,))
        img.save(os.path.join(SRC, "paper", f"tape_{i + 1}.png"))
        n += 1
    # hand-drawn red circle (two wobbly passes) and curved arrow
    r = random.Random(5)
    loops = []
    for k in range(2):
        pts = []
        for i in range(0, 41):
            a = -1.9 + i * (2 * math.pi + 0.5) / 40
            pts.append((100 + (86 + r.uniform(-4, 4) - k * 5) * math.cos(a), 50 + (38 + r.uniform(-2.5, 2.5) - k * 3) * math.sin(a)))
        loops.append(pts)
    body = "".join(path(poly_d(p, False), stroke=hexc(CRIMSON), width=3.2) for p in loops)
    write(os.path.join(DRAWABLE, "ink_circle_red.xml"), vector(200, 100, body))
    arrow = ("M8,70 C40,20 100,6 150,34", "M132,18 L152,35 L126,44")
    body = "".join(path(d, stroke=hexc(CRIMSON), width=3.6) for d in arrow)
    write(os.path.join(DRAWABLE, "ink_arrow_red.xml"), vector(160, 80, body))
    img = Image.new("RGBA", (800, 400), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for p in loops:
        d.line([(x * 4, y * 4) for x, y in p], fill=CRIMSON + (255,), width=13, joint="curve")
    img.save(os.path.join(SRC, "paper", "ink_circle_red.png"))
    return n + 2


# ---------------------------------------------------------------- icons (24dp, 2dp ink strokes)
I = "#18181B"
ICONS = {
    "ic_pin": [("M9,3 L15,3 L14,9 L17,13 L7,13 L10,9 Z", "s"), ("M12,13 L12,21", "s")],
    "ic_table": [("M3,5 H21 V19 H3 Z", "s"), ("M3,10 H21 M3,14.5 H21 M9,5 V19 M15,5 V19", "s")],
    "ic_bar": [("M3,21 H21", "s"), ("M5,21 V12 H9 V21 M10,21 V5 H14 V21 M15,21 V9 H19 V21", "s")],
    "ic_line": [("M3,3 V21 H21", "s"), ("M6,16 L10,10 L14,13 L20,5", "s"), ("M20,5 m-1.5,0 a1.5,1.5 0 1,0 3,0 a1.5,1.5 0 1,0 -3,0", "f")],
    "ic_pie": [("M12,3 A9,9 0 1,0 21,12 L12,12 Z", "s"), ("M15,3.5 A8,8 0 0,1 20.5,9 L15,9 Z", "f")],
    "ic_kpi": [("M3,5 H21 V19 H3 Z", "s"), ("M7,15 V10 L9,9 M13,15 H17 V12 H13 V9 H17", "s")],
    "ic_thread": [("M7,4 H17 M7,20 H17 M8,4 V20 M16,4 V20", "s"), ("M8,8 L16,10 M8,12 L16,14 M8,16 L16,18", "s"),
                  ("M16,18 C20,18 21,21 22,22", "s")],
    "ic_note": [("M4,4 H20 V14 L14,20 H4 Z", "s"), ("M20,14 H14 V20", "s"), ("M8,9 H16 M8,13 H11", "s")],
    "ic_lock": [("M5,11 H19 V21 H5 Z", "s"), ("M8,11 V8 A4,4 0 0,1 16,8 V11", "s"), ("M12,15 V17.5", "s")],
    "ic_unlock": [("M5,11 H19 V21 H5 Z", "s"), ("M8,11 V8 A4,4 0 0,1 15.5,6", "s"), ("M12,15 V17.5", "s")],
    "ic_radar": [("M12,3 A9,9 0 1,0 21,12", "s"), ("M12,7.5 A4.5,4.5 0 1,0 16.5,12", "s"), ("M12,12 L19,5", "s"),
                 ("M12,12 m-1.5,0 a1.5,1.5 0 1,0 3,0 a1.5,1.5 0 1,0 -3,0", "f")],
    "ic_run": [("M7,4 L20,12 L7,20 Z", "f"), ("M7,4 L20,12 L7,20 Z", "s")],
    "ic_schema": [("M9,3 H15 V8 H9 Z M3,16 H9 V21 H3 Z M15,16 H21 V21 H15 Z", "s"), ("M12,8 V12 M6,16 V12 H18 V16", "s")],
    "ic_manual": [("M5,3 H17 L19,5 V21 H5 Z", "s"), ("M8,3 V21", "s"), ("M11,9 L13.5,11.5 L11,14 M14.5,14 H16.5", "s")],
    "ic_archive": [("M12,3 A9,9 0 1,0 12,21 A9,9 0 1,0 12,3 Z", "s"), ("M12,10.5 A1.5,1.5 0 1,0 12,13.5 A1.5,1.5 0 1,0 12,10.5 Z", "f"),
                   ("M12,5.5 A1.3,1.3 0 1,0 12,8.1 A1.3,1.3 0 1,0 12,5.5 Z M12,15.9 A1.3,1.3 0 1,0 12,18.5 A1.3,1.3 0 1,0 12,15.9 Z "
                    "M6.8,10.7 A1.3,1.3 0 1,0 6.8,13.3 A1.3,1.3 0 1,0 6.8,10.7 Z M17.2,10.7 A1.3,1.3 0 1,0 17.2,13.3 A1.3,1.3 0 1,0 17.2,10.7 Z", "s1"),
                   ("M18,20 H22", "s")],
    "ic_board": [("M3,4 H21 V20 H3 Z", "s"), ("M6,8 H11 V12 H6 Z M14,13 H18 V17 H14 Z", "s"), ("M11,10 C13,10 14,11 16,13", "r")],
    "ic_comms": [("M3,5 H21 V16 H11 L6,20 V16 H3 Z", "s"), ("M7,9 H17 M7,12.5 H13", "s")],
    "ic_dossier": [("M3,7 H9 L11,5 H21 V20 H3 Z", "s"), ("M3,10 H21", "s"), ("M7,14 H14 M7,17 H11", "s")],
    "ic_query": [("M3,4 H21 V20 H3 Z", "s"), ("M7,9 L10,12 L7,15 M12,15 H17", "s")],
    "ic_settings": [("M4,7 H20 M4,12 H20 M4,17 H20", "s"), ("M9,5 V9 M15,10 V14 M7,15 V19", "s3")],
    "ic_zoom": [("M10.5,4 A6.5,6.5 0 1,0 10.5,17 A6.5,6.5 0 1,0 10.5,4 Z", "s"), ("M15.5,15.5 L21,21 M8,10.5 H13 M10.5,8 V13", "s")],
    "ic_fit": [("M4,9 V4 H9 M15,4 H20 V9 M20,15 V20 H15 M9,20 H4 V15", "s"), ("M9,9 H15 V15 H9 Z", "s")],
    "ic_select": [("M5,3 L5,18 L9,14.5 L12,21 L14.5,20 L11.5,13.5 L17,13.5 Z", "s")],
    "ic_daily": [("M4,6 H20 V20 H4 Z", "s"), ("M4,10 H20 M8,3 V7 M16,3 V7", "s"), ("M13,12 L10,15.5 H13 L11,19", "r")],
}


def gen_icons():
    for name, parts in ICONS.items():
        body = ""
        for d, kind in parts:
            if kind == "f":
                body += path(d, fill=I)
            elif kind == "r":
                body += path(d, stroke=hexc(CRIMSON), width=2)
            elif kind == "s1":
                body += path(d, stroke=I, width=1.4)
            elif kind == "s3":
                body += path(d, stroke=I, width=3.4)
            else:
                body += path(d, stroke=I, width=2)
        write(os.path.join(DRAWABLE, name + ".xml"), vector(24, 24, body))
    return len(ICONS)


def gen_launcher():
    grid = "".join(path(f"M{x},0 V108", stroke="#DDD4C0", width=1, cap="butt") + path(f"M0,{x} H108", stroke="#DDD4C0", width=1, cap="butt")
                   for x in range(6, 108, 12))
    write(os.path.join(DRAWABLE, "ic_launcher_background.xml"),
          vector(108, 108, path("M0,0 H108 V108 H0 Z", fill="#EBE4D4") + grid))
    fg = ""
    fg += path("M33,35 H79 V79 H33 Z", fill=I)                      # offset shadow
    fg += path("M29,31 H75 V75 H29 Z", fill="#FAF8F3", stroke=I, width=2.5)
    fg += path("M34,39 H58 V47 H34 Z", fill="#F5C731")               # highlighter
    fg += path("M36,43 H56", stroke=I, width=2.6)
    fg += path("M36,53 H68 M36,60 H62", stroke=I, width=2.2)
    fg += path("M36,67 H50", stroke=I, width=2.2)
    # red zero ring
    fg += path("M62,56 C71,54 77,60 76,68 C75,76 67,79 61,76 C55,73 54,62 62,56", stroke="#C83E2B", width=3.2)
    # tape
    fg += path("M43,26 L62,28 L61,36 L42,34 Z", fill="#E3D5B3", alpha=0.9)
    write(os.path.join(DRAWABLE, "ic_launcher_foreground.xml"), vector(108, 108, fg))
    adaptive = ('<?xml version="1.0" encoding="utf-8"?>\n<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
                '    <background android:drawable="@drawable/ic_launcher_background" />\n'
                '    <foreground android:drawable="@drawable/ic_launcher_foreground" />\n</adaptive-icon>\n')
    write(os.path.join(RES, "mipmap-anydpi-v26", "ic_launcher.xml"), adaptive)
    write(os.path.join(RES, "mipmap-anydpi-v26", "ic_launcher_round.xml"), adaptive)
    # legacy (API 24-25) launcher: layer the two vectors
    write(os.path.join(DRAWABLE, "ic_launcher_legacy.xml"),
          '<?xml version="1.0" encoding="utf-8"?>\n<layer-list xmlns:android="http://schemas.android.com/apk/res/android">\n'
          '    <item android:drawable="@drawable/ic_launcher_background" />\n'
          '    <item android:drawable="@drawable/ic_launcher_foreground" />\n</layer-list>\n')


def main():
    p = gen_portraits()
    s = gen_stamps()
    v = gen_paper_vectors()
    i = gen_icons()
    gen_launcher()
    print(f"OK: {p} portraits, {s} stamps/crests/badges, {v} paper vectors, {i} icons, adaptive launcher")


if __name__ == "__main__":
    main()
