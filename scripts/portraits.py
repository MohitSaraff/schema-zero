"""Comic-ink editorial portraits (512x512) for Maya, Marcus, AURA and Leviathan."""
import math
import random

from PIL import Image, ImageChops, ImageDraw

from artkit import (CHARCOAL, CRIMSON, CYAN, GREEN, GREY, INK, PAPER, TAPE, WHITE, YELLOW, Ink, rgb_glitch)

SS = 3


def _rect_mask(c, x0, y0, x1, y1):
    m = Image.new("L", c.img.size, 0)
    ImageDraw.Draw(m).rectangle([x0 * c.s, y0 * c.s, x1 * c.s, y1 * c.s], fill=255)
    return m


def _backdrop(c, accent, seed, shape="disc"):
    if accent is not None:
        if shape == "disc":
            c.ellipse(272, 236, 178, 178, fill=accent, outline=None)
        else:
            c.shape([(96, 70), (452, 96), (430, 430), (70, 410)], fill=accent, outline=None, smooth=False)
    corner = c.mask_of([(300, 512), (512, 300), (512, 512)], smooth=False)
    c.halftone(corner, INK, spacing=11, radius=3.0, angle=20, fade=(300, 520))


def _eye(c, x, y, open_, pupil, lid_tilt=0.0, happy=False):
    if happy:
        c.taper([(x - 16, y + 2), (x, y - 8), (x + 16, y + 2)], INK, 2.5, 5.5)
        return
    if open_ < 0.3:
        c.taper([(x - 16, y), (x, y + 3), (x + 16, y)], INK, 2.5, 5.0)
        return
    ry = 10 * open_
    c.ellipse(x, y, 16, ry, fill=WHITE, outline=INK, width=2.5)
    pr = min(6.5, ry - 0.5)
    c.ellipse(x + pupil[0], y + pupil[1], pr, pr, fill=INK, outline=None)
    c.ellipse(x + pupil[0] + 2, y + pupil[1] - 2, 1.6, 1.6, fill=WHITE, outline=None)
    c.taper([(x - 18, y - ry * 0.55 + lid_tilt), (x, y - ry - 1.5), (x + 18, y - ry * 0.55 - lid_tilt)], INK, 2.5, 5.5)


def _brow(c, x, y, side, inner, outer, w=7.0):
    # side: -1 = viewer's left eye (inner end is on the right)
    c.taper([(x - side * -22, y + outer) if False else (x + side * 22, y + outer), (x, y + (inner + outer) / 2 - 3),
             (x - side * 18, y + inner)], INK, 2.5, w)


def _mouth(c, cx, y, curve, open_=0.0, skew=0.0, w=28):
    if open_ > 0.05:
        c.shape([(cx - w * 0.7, y), (cx, y - 5 * open_), (cx + w * 0.7, y + skew), (cx, y + 16 * open_ + abs(curve))],
                fill=INK, outline=INK, width=2.5)
        return
    c.taper([(cx - w, y - curve * 0.6), (cx, y + curve), (cx + w, y - curve * 0.6 + skew)], INK, 2.5, 5.0)


def _nose(c, cx, y):
    c.stroke([(cx + 4, y - 34), (cx + 13, y - 6), (cx + 9, y + 3), (cx - 6, y + 3)], INK, 3.2)


def _sweat(c, pts):
    for (x, y) in pts:
        c.shape([(x, y - 13), (x + 7, y + 3), (x, y + 10), (x - 7, y + 3)], fill=WHITE, outline=INK, width=2.5)


def _alert_mark(c, x, y, color):
    c.shape([(x - 26, y - 34), (x + 30, y - 40), (x + 26, y + 36), (x - 30, y + 32)], fill=color, outline=INK, width=4, smooth=False)
    c.shape([(x - 6, y - 24), (x + 7, y - 25), (x + 4, y + 6), (x - 3, y + 6)], fill=INK, outline=None, smooth=False)
    c.ellipse(x, y + 19, 6, 6, fill=INK, outline=None)


def _speed_lines(c, color=INK):
    r = random.Random(7)
    for i in range(9):
        y = 60 + i * 26 + r.uniform(-6, 6)
        x0 = r.uniform(0, 30)
        c.taper([(x0, y), (x0 + r.uniform(50, 110), y - 4)], color, 1.5, 5)


EXPR = {
    "neutral": dict(bl=(0, 0), br=(0, 0), eye=1.0, pupil=(0, 0), curve=2, open=0),
    "alert": dict(bl=(-9, -5), br=(-9, -5), eye=1.35, pupil=(0, 0), curve=0, open=0.55),
    "stressed": dict(bl=(-8, 5), br=(-8, 5), eye=0.95, pupil=(-3, 2), curve=-7, open=0),
    "relieved": dict(bl=(-3, 0), br=(-3, 0), eye=1.0, pupil=(0, 0), curve=10, open=0, happy=True),
    "skeptical": dict(bl=(5, -2), br=(-12, -6), eye=0.7, pupil=(4, 0), curve=-2, open=0, skew=-7),
    "urgent": dict(bl=(7, -6), br=(7, -6), eye=1.15, pupil=(0, 0), curve=-3, open=0.75),
    "approved": dict(bl=(-2, 0), br=(-2, 0), eye=0.85, pupil=(0, 1), curve=9, open=0),
}


def maya(mood):
    e = EXPR[mood]
    accent = {"neutral": YELLOW, "alert": YELLOW, "stressed": CRIMSON, "relieved": YELLOW}[mood]
    c = Ink(512, 512, SS)
    _backdrop(c, accent, 1)
    if mood == "stressed":
        _speed_lines(c)
    # hair behind the head
    c.shape([(256, 84), (338, 104), (384, 180), (392, 290), (372, 362), (318, 372), (256, 360), (194, 372), (140, 362),
             (120, 290), (128, 180), (174, 104)], fill=INK)
    # hoodie
    torso = [(18, 520), (52, 430), (150, 388), (214, 372), (298, 372), (362, 388), (460, 430), (494, 520)]
    c.shape(torso, fill=PAPER, width=5, smooth=False)
    c.halftone(ImageChops.multiply(c.mask_of(torso, False), _rect_mask(c, 0, 380, 190, 520)), INK, 9, 2.3, 35, fade=(210, 40))
    # neck
    neck = [(220, 318), (292, 318), (296, 392), (256, 410), (216, 392)]
    c.shape(neck, fill=WHITE, width=4, smooth=False)
    c.hatch(ImageChops.multiply(c.mask_of(neck, False), _rect_mask(c, 210, 346, 300, 372)), INK, 5, 1.5, 20)
    # hood collar
    c.shape([(150, 388), (206, 360), (236, 400), (256, 440), (214, 452), (168, 430)], fill=PAPER, width=5)
    c.shape([(362, 388), (306, 360), (276, 400), (256, 440), (298, 452), (344, 430)], fill=PAPER, width=5)
    c.stroke([(238, 430), (234, 486)], INK, 3.5)
    c.stroke([(274, 430), (279, 480)], INK, 3.5)
    c.ellipse(234, 490, 4, 6, fill=accent, outline=INK, width=2)
    c.ellipse(279, 484, 4, 6, fill=accent, outline=INK, width=2)
    # face
    face = [(256, 124), (322, 146), (342, 222), (328, 296), (294, 340), (256, 354), (218, 340), (184, 296), (170, 222), (190, 146)]
    c.shape(face, fill=WHITE, width=4.5)
    fm = c.mask_of(face)
    c.halftone(ImageChops.multiply(fm, _rect_mask(c, 150, 180, 232, 360)), INK, 8, 2.2, 35, fade=(236, 168))
    # fringe sweeping across the forehead
    c.shape([(172, 232), (176, 160), (214, 112), (290, 100), (346, 140), (352, 226), (330, 186), (296, 166), (250, 172),
             (214, 190), (192, 214)], fill=INK)
    c.stroke([(228, 128), (262, 120), (300, 132)], PAPER, 2.2)
    c.stroke([(214, 146), (248, 138)], PAPER, 2.0)
    # features
    by = 214
    _brow(c, 222, by, -1, e["bl"][0], e["bl"][1], 6)
    _brow(c, 292, by, 1, e["br"][0], e["br"][1], 6)
    _eye(c, 222, 240, e["eye"], e["pupil"], 1.5, e.get("happy", False))
    _eye(c, 292, 240, e["eye"], e["pupil"], -1.5, e.get("happy", False))
    _nose(c, 256, 282)
    _mouth(c, 258, 314, e["curve"], e["open"], e.get("skew", 0), 24)
    # headset
    c.stroke([(150, 250), (152, 170), (196, 96), (256, 74), (316, 96), (360, 170), (362, 250)], INK, 13)
    c.stroke([(150, 250), (152, 170), (196, 96), (256, 74), (316, 96), (360, 170), (362, 250)], accent, 7)
    c.shape([(134, 226), (166, 222), (172, 284), (140, 290)], fill=PAPER, width=4.5)
    c.shape([(346, 222), (378, 226), (372, 290), (340, 284)], fill=PAPER, width=4.5)
    c.stroke([(152, 288), (160, 322), (204, 336)], INK, 4)
    c.ellipse(210, 337, 9, 6, fill=INK, outline=None)
    if mood == "stressed":
        _sweat(c, [(360, 150), (386, 196)])
    if mood == "alert":
        _alert_mark(c, 420, 110, CRIMSON)
    if mood == "relieved":
        c.taper([(398, 120), (420, 144), (458, 86)], GREEN, 4, 12)
    return c.done(3.0, 11)


def marcus(mood):
    e = EXPR[mood]
    accent = {"neutral": YELLOW, "skeptical": TAPE, "urgent": CRIMSON, "approved": YELLOW}[mood]
    c = Ink(512, 512, SS)
    _backdrop(c, accent, 2, "block")
    if mood == "urgent":
        _speed_lines(c)
    # suit
    torso = [(6, 520), (36, 430), (140, 386), (210, 368), (302, 368), (372, 386), (476, 430), (506, 520)]
    c.shape(torso, fill=INK, width=4, smooth=False)
    c.shape([(212, 370), (300, 370), (256, 500)], fill=WHITE, outline=INK, width=3, smooth=False)
    tie = CRIMSON if mood in ("urgent", "skeptical") else accent
    c.shape([(244, 398), (268, 398), (274, 416), (256, 428), (238, 416)], fill=tie, outline=INK, width=3, smooth=False)
    c.shape([(246, 426), (266, 426), (274, 512), (238, 512)], fill=tie, outline=INK, width=3, smooth=False)
    c.stroke([(212, 370), (176, 420), (232, 520)], PAPER, 3, smooth=False)
    c.stroke([(300, 370), (336, 420), (280, 520)], PAPER, 3, smooth=False)
    c.stroke([(176, 420), (204, 432)], PAPER, 3, smooth=False)
    c.stroke([(336, 420), (308, 432)], PAPER, 3, smooth=False)
    c.rect(360, 452, 418, 462, fill=PAPER, outline=None)
    # neck
    neck = [(214, 318), (298, 318), (302, 384), (256, 404), (210, 384)]
    c.shape(neck, fill=WHITE, width=4, smooth=False)
    c.hatch(ImageChops.multiply(c.mask_of(neck, False), _rect_mask(c, 200, 350, 310, 374)), INK, 5, 1.5, 20)
    # ears
    c.shape([(162, 232), (174, 226), (178, 276), (166, 282), (156, 258)], fill=WHITE, width=4)
    c.shape([(350, 232), (338, 226), (334, 276), (346, 282), (356, 258)], fill=WHITE, width=4)
    # face
    face = [(256, 114), (330, 138), (348, 222), (342, 298), (306, 348), (256, 362), (206, 348), (170, 298), (164, 222), (182, 138)]
    c.shape(face, fill=WHITE, width=4.5)
    fm = c.mask_of(face)
    c.halftone(ImageChops.multiply(fm, _rect_mask(c, 150, 170, 226, 300)), INK, 8, 2.2, 35, fade=(230, 160))
    # beard: crosshatched lower face
    beard = c.mask_of([(166, 276), (200, 292), (226, 296), (256, 292), (286, 296), (312, 292), (346, 276), (348, 330),
                       (310, 372), (256, 380), (202, 372), (164, 330)])
    bm = ImageChops.multiply(fm, beard)
    c.hatch(bm, INK, 4.2, 1.7, 62)
    c.hatch(bm, INK, 4.2, 1.7, -58)
    c.shape([(226, 304), (256, 298), (288, 304), (294, 330), (256, 338), (220, 330)], fill=WHITE, outline=None)
    c.taper([(218, 302), (238, 294), (256, 300), (276, 294), (296, 302)], INK, 4, 9)
    # hair: short, receding, grey at the temples
    hair = [(172, 196), (170, 136), (206, 100), (256, 88), (308, 100), (344, 136), (342, 196), (326, 160), (296, 136),
            (256, 140), (216, 136), (188, 160)]
    c.shape(hair, fill=INK)
    hm = c.mask_of(hair)
    c.hatch(ImageChops.multiply(hm, _rect_mask(c, 160, 130, 196, 200)), PAPER, 5, 1.6, 75)
    c.hatch(ImageChops.multiply(hm, _rect_mask(c, 318, 130, 352, 200)), PAPER, 5, 1.6, 105)
    # forehead lines
    c.stroke([(226, 176), (256, 172), (288, 176)], INK, 2)
    # features
    _brow(c, 220, 212, -1, e["bl"][0], e["bl"][1], 8.5)
    _brow(c, 294, 212, 1, e["br"][0], e["br"][1], 8.5)
    _eye(c, 220, 240, e["eye"] * 0.9, e["pupil"], 1.0)
    _eye(c, 294, 240, e["eye"] * 0.9, e["pupil"], -1.0)
    # glasses
    for gx in (220, 294):
        c.shape([(gx - 30, 220), (gx + 30, 220), (gx + 28, 262), (gx - 28, 262)], fill=None, outline=INK, width=4.5, steps=6)
    c.stroke([(250, 232), (264, 232)], INK, 4.5)
    c.stroke([(190, 228), (166, 236)], INK, 4)
    c.stroke([(324, 228), (348, 236)], INK, 4)
    c.stroke([(232, 226), (240, 240)], GREY, 2)
    _nose(c, 256, 284)
    _mouth(c, 257, 318, e["curve"] * 0.6, e["open"] * 0.7, e.get("skew", 0), 20)
    if mood == "urgent":
        _alert_mark(c, 430, 104, YELLOW)
        _sweat(c, [(370, 160)])
    if mood == "approved":
        c.ellipse(424, 112, 46, 46, fill=PAPER, outline=GREEN, width=6)
        c.taper([(402, 112), (418, 130), (448, 92)], GREEN, 4, 11)
    if mood == "skeptical":
        c.text((424, 118), "?", "newsreader_bold", 92, CRIMSON, "mm")
    return c.done(3.0, 12)


def _aura_base(c, mood, accent, dark=False):
    line = PAPER if dark else INK
    fill = (30, 22, 24) if dark else WHITE
    cx, cy = 256, 252
    # orbit
    orbit = [(cx + 212 * math.cos(t) * 1.0, cy + 70 * math.sin(t) - 0.28 * 212 * math.cos(t))
             for t in [i * 2 * math.pi / 60 for i in range(61)]]
    if mood == "thinking" or dark:
        for i in range(0, 60, 4):
            c.stroke(orbit[i:i + 3], line, 2.5, smooth=False, caps=False)
    else:
        c.stroke(orbit, line, 2.5, smooth=False, caps=False)
    c.ellipse(cx, cy, 152, 152, fill=fill, outline=line, width=6)
    ring = [(cx + 152 * math.cos(a), cy + 152 * math.sin(a)) for a in [i * math.pi / 40 for i in range(80)]]
    lens = c.mask_of(ring, smooth=False)
    c.halftone(ImageChops.multiply(lens, _rect_mask(c, 250, 250, 420, 420)), accent if dark else INK, 9, 2.6, 30, fade=(250, 430))
    c.ellipse(cx, cy, 122, 122, fill=None, outline=line, width=2)
    if dark:
        for a0 in (20, 140, 250):
            pts = [(cx + 136 * math.cos(math.radians(a)), cy + 136 * math.sin(math.radians(a))) for a in range(a0, a0 + 70, 5)]
            c.stroke(pts, accent, 5, smooth=False)
    # front half of the orbit passes over the lens
    c.stroke(orbit[2:29], line, 2.5, smooth=False, caps=False)
    for i in (6, 22, 44):
        x, y = orbit[i]
        c.ellipse(x, y, 9, 9, fill=accent, outline=line, width=3)
    # antenna
    c.stroke([(cx, cy - 152), (cx, cy - 186)], line, 4)
    c.ellipse(cx, cy - 192, 9, 9, fill=accent, outline=line, width=3)
    return cx, cy, line


def _wave(c, cx, y, amps, color, bw=7, gap=6):
    n = len(amps)
    x0 = cx - (n * bw + (n - 1) * gap) / 2
    for i, a in enumerate(amps):
        x = x0 + i * (bw + gap)
        c.rect(x, y - a, x + bw, y + a, fill=color, outline=None)


def aura(mood):
    if mood in ("calm", "thinking", "glitch"):
        c = Ink(512, 512, SS)
        c.ellipse(238, 268, 182, 182, fill=CYAN, outline=None)
        corner = c.mask_of([(0, 0), (190, 0), (0, 190)], smooth=False)
        c.halftone(corner, INK, 11, 3.0, 20, fade=(200, -10))
        cx, cy, line = _aura_base(c, mood, CYAN if mood != "glitch" else CRIMSON)
        if mood == "calm":
            for ex in (cx - 46, cx + 46):
                c.shape([(ex - 11, cy - 46), (ex + 11, cy - 46), (ex + 11, cy + 4), (ex - 11, cy + 4)], fill=INK, steps=5, width=2)
                c.ellipse(ex + 3, cy - 34, 3, 5, fill=WHITE, outline=None)
            _wave(c, cx, cy + 58, [4, 8, 14, 9, 16, 9, 14, 8, 4], CYAN)
        elif mood == "thinking":
            for ex in (cx - 40, cx + 52):
                c.shape([(ex - 11, cy - 58), (ex + 11, cy - 58), (ex + 11, cy - 22), (ex - 11, cy - 22)], fill=INK, steps=5, width=2)
                c.ellipse(ex + 4, cy - 50, 3, 4, fill=WHITE, outline=None)
            _wave(c, cx, cy + 58, [3, 3, 4, 3, 3, 4, 3, 3, 3], INK)
            for i, r in enumerate((7, 10, 14)):
                c.ellipse(388 + i * 30, 104 - i * 22, r, r, fill=WHITE, outline=INK, width=3.5)
        else:
            ex = cx - 46
            c.shape([(ex - 11, cy - 46), (ex + 11, cy - 46), (ex + 11, cy + 4), (ex - 11, cy + 4)], fill=INK, steps=5, width=2)
            ex = cx + 46
            c.taper([(ex - 20, cy - 44), (ex + 20, cy)], CRIMSON, 5, 11)
            c.taper([(ex + 20, cy - 44), (ex - 20, cy)], CRIMSON, 5, 11)
            _wave(c, cx, cy + 58, [4, 18, 6, 24, 3, 20, 9, 26, 5], CRIMSON)
        img = c.done(3.0, 13)
        if mood == "glitch":
            g = rgb_glitch(img, 5, 1.0).convert("RGBA")
            d = ImageDraw.Draw(g)
            r = random.Random(3)
            for _ in range(5):
                y = r.randrange(40, 470)
                d.rectangle([r.randrange(0, 200), y, r.randrange(300, 512), y + r.randrange(3, 9)], fill=CRIMSON + (255,))
            img = g
        return img
    # rogue
    c = Ink(512, 512, SS, bg=CHARCOAL)
    c.ellipse(256, 256, 214, 214, fill=(92, 24, 18), outline=None)
    c.ellipse(256, 256, 190, 190, fill=CRIMSON, outline=None)
    cx, cy, line = _aura_base(c, "rogue", CRIMSON, dark=True)
    c.ellipse(cx, cy, 152, 152, fill=None, outline=PAPER, width=6)
    for sgn in (-1, 1):
        ex = cx + sgn * 50
        c.shape([(ex - sgn * 34, cy - 14), (ex + sgn * 30, cy - 52), (ex + sgn * 22, cy - 6), (ex - sgn * 24, cy + 2)],
                fill=CRIMSON, outline=PAPER, width=3, smooth=False)
        c.rect(ex - 3, cy - 34, ex + 3, cy - 4, fill=CHARCOAL, outline=None)
    _wave(c, cx, cy + 62, [6, 22, 10, 30, 14, 34, 14, 30, 10, 22, 6], CRIMSON, 6, 5)
    img = rgb_glitch(c.done(4.0, 14), 9, 0.7).convert("RGBA")
    return img


def _swarm(seed, n=150):
    r = random.Random(seed)
    nodes = []
    for i in range(n):
        t = i / n
        ang = t * 4.6 * math.pi + 0.6
        rad = 62 + 150 * t
        jitter = 10 + 22 * t
        nodes.append((256 + rad * math.cos(ang) + r.uniform(-jitter, jitter),
                      262 + rad * math.sin(ang) * 0.92 + r.uniform(-jitter, jitter)))
    edges = []
    for i, a in enumerate(nodes):
        near = sorted(range(len(nodes)), key=lambda j: (nodes[j][0] - a[0]) ** 2 + (nodes[j][1] - a[1]) ** 2)[1:4]
        for j in near:
            if i < j:
                edges.append((i, j))
    return nodes, edges


def leviathan(mood):
    dark = mood == "breach"
    c = Ink(512, 512, SS, bg=CHARCOAL if dark else PAPER)
    nodes, edges = _swarm(21)
    line = {"dormant": GREY, "waking": INK, "breach": CRIMSON, "contained": GREY}[mood]
    dot = {"dormant": GREY, "waking": INK, "breach": PAPER, "contained": INK}[mood]
    if mood == "waking":
        c.ellipse(256, 262, 150, 150, fill=YELLOW, outline=None)
    if dark:
        c.ellipse(256, 262, 200, 200, fill=(70, 20, 16), outline=None)
        r = random.Random(4)
        for k in range(14):
            a = k * 2 * math.pi / 14 + r.uniform(-0.2, 0.2)
            pts = [(256 + d * math.cos(a + r.uniform(-0.12, 0.12)), 262 + d * math.sin(a + r.uniform(-0.12, 0.12)))
                   for d in (200, 250, 300, 380)]
            c.taper(pts, CRIMSON, 7, 1.5)
    corner = c.mask_of([(300, 512), (512, 300), (512, 512)], smooth=False)
    c.halftone(corner, CRIMSON if dark else INK, 11, 3.0, 20, fade=(300, 520))
    for i, j in edges:
        c.stroke([nodes[i], nodes[j]], line, 1.8 if not dark else 2.4, smooth=False, caps=False)
    for k, (x, y) in enumerate(nodes):
        rr = 3.2 + (k % 5) * 0.7
        c.ellipse(x, y, rr, rr, fill=dot, outline=None)
    # the eye
    bg = CHARCOAL if dark else PAPER
    c.ellipse(256, 262, 70, 70, fill=bg, outline=None)
    if mood in ("dormant", "contained"):
        c.taper([(196, 262), (256, 284), (316, 262)], INK, 3, 8)
        for k in range(-3, 4):
            x = 256 + k * 17
            y = 284 - abs(k) * 4.5
            c.stroke([(x, y), (x + k * 2.5, y + 15)], INK, 3, smooth=False)
    else:
        opening = 26 if mood == "waking" else 46
        eye = [(180, 262), (218, 262 - opening), (256, 262 - opening - 6), (294, 262 - opening), (332, 262),
               (294, 262 + opening), (256, 262 + opening + 6), (218, 262 + opening)]
        c.shape(eye, fill=WHITE if not dark else PAPER, outline=INK if not dark else CRIMSON, width=6)
        em = c.mask_of(eye)
        iris = Image.new("L", c.img.size, 0)
        s = c.s
        ImageDraw.Draw(iris).ellipse([(256 - 40) * s, (262 - 40) * s, (256 + 40) * s, (262 + 40) * s], fill=255)
        c.paste_masked(YELLOW if mood == "waking" else CRIMSON, ImageChops.multiply(em, iris))
        pupil = Image.new("L", c.img.size, 0)
        pw = 15 if mood == "waking" else 9
        ImageDraw.Draw(pupil).ellipse([(256 - pw) * s, (262 - 38) * s, (256 + pw) * s, (262 + 38) * s], fill=255)
        c.paste_masked(INK, ImageChops.multiply(em, pupil))
        c.shape(eye, fill=None, outline=INK if not dark else CRIMSON, width=6)
        c.ellipse(268, 246, 5, 5, fill=WHITE, outline=None)
    if mood == "dormant":
        c.text((392, 96), "z", "newsreader_italic", 54, GREY, "mm")
        c.text((430, 62), "z", "newsreader_italic", 38, GREY, "mm")
    if mood == "contained":
        c.shape([(60, 70), (452, 70), (452, 454), (60, 454)], fill=None, outline=INK, width=8, smooth=False)
        for x in range(109, 452, 49):
            c.stroke([(x, 70), (x, 454)], INK, 6, smooth=False, caps=False)
        for (x, y, a) in ((60, 70, -38), (452, 70, 38), (60, 454, 38), (452, 454, -38)):
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            pts = [(x + dx * ca - dy * sa, y + dx * sa + dy * ca) for dx, dy in ((-52, -15), (52, -15), (52, 15), (-52, 15))]
            c.shape(pts, fill=TAPE, outline=INK, width=2, smooth=False)
        c.shape([(128, 366), (386, 352), (390, 414), (132, 428)], fill=PAPER, outline=GREEN, width=6, smooth=False)
        c.text((259, 390), "CONTAINED", "inter_bold", 36, GREEN, "mm")
    img = c.done(3.0, 15)
    if dark:
        img = rgb_glitch(img, 2, 0.6).convert("RGBA")
    return img


PORTRAITS = {}
for m in ("neutral", "alert", "stressed", "relieved"):
    PORTRAITS["portrait_maya_" + m] = (maya, m)
for m in ("neutral", "skeptical", "urgent", "approved"):
    PORTRAITS["portrait_marcus_" + m] = (marcus, m)
for m in ("calm", "thinking", "glitch", "rogue"):
    PORTRAITS["portrait_aura_" + m] = (aura, m)
for m in ("dormant", "waking", "breach", "contained"):
    PORTRAITS["portrait_leviathan_" + m] = (leviathan, m)


def render(name):
    fn, mood = PORTRAITS[name]
    return fn(mood)


if __name__ == "__main__":
    import os
    os.makedirs("/tmp/pp", exist_ok=True)
    sheet = Image.new("RGB", (512 * 4, 512 * 4), "white")
    for i, name in enumerate(PORTRAITS):
        sheet.paste(render(name).convert("RGB"), ((i % 4) * 512, (i // 4) * 512))
    sheet.resize((1536, 1536), Image.LANCZOS).save("/tmp/pp/sheet.png")
