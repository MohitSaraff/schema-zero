"""Shared drawing helpers for the SCHEMA ZERO paper-dossier look (Pillow + numpy)."""
import math
import os
import random

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "app", "src", "main", "res")
SRC = os.path.join(ROOT, "assets_src")
FONT_DIR = os.path.join(RES, "font")

DESK = (235, 228, 212)
DESK_EDGE = (223, 214, 195)
GRID = (221, 212, 192)
PAPER = (250, 248, 243)
WHITE = (255, 255, 255)
INK = (24, 24, 27)
YELLOW = (245, 199, 49)
CRIMSON = (200, 62, 43)
TAPE = (227, 213, 179)
CYAN = (43, 168, 184)
GREEN = (58, 140, 98)
GREY = (150, 146, 138)
CHARCOAL = (18, 18, 20)
SURFACE = (27, 27, 31)


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name + ".ttf"), int(size))


def serif(size, weight="semibold"):
    return font("newsreader_" + weight, size)


def mono(size, weight="medium"):
    return font("jetbrains_mono_" + weight, size)


def sans(size, weight="semibold"):
    return font("inter_" + weight, size)


def spline(pts, closed=True, steps=14):
    """Catmull-Rom spline through pts -> dense polyline."""
    n = len(pts)
    out = []
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        p0 = pts[(i - 1) % n] if closed or i > 0 else pts[i]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if closed or i + 2 < n else pts[min(i + 1, n - 1)]
        for s in range(steps):
            t = s / steps
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                       + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                       + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, y))
    if not closed:
        out.append(pts[-1])
    return out


def scale(pts, s):
    return [(x * s, y * s) for x, y in pts]


class Ink:
    """A supersampled canvas addressed in logical units."""

    def __init__(self, w, h, ss=4, bg=PAPER):
        self.w, self.h, self.s = w, h, ss
        self.img = Image.new("RGBA", (w * ss, h * ss), bg + (255,) if bg else (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)

    def _p(self, pts):
        return scale(pts, self.s)

    def shape(self, pts, fill=None, outline=INK, width=4, smooth=True, steps=14):
        poly = spline(pts, True, steps) if smooth else pts
        poly = self._p(poly)
        if fill is not None:
            self.d.polygon(poly, fill=fill)
        if outline is not None and width > 0:
            self.d.line(poly + [poly[0], poly[1]], fill=outline, width=int(width * self.s), joint="curve")
        return poly

    def stroke(self, pts, color=INK, width=4, smooth=True, caps=True):
        poly = self._p(spline(pts, False) if smooth and len(pts) > 2 else pts)
        w = int(width * self.s)
        self.d.line(poly, fill=color, width=w, joint="curve")
        if caps:
            r = w / 2
            for (x, y) in (poly[0], poly[-1]):
                self.d.ellipse([x - r, y - r, x + r, y + r], fill=color)

    def taper(self, pts, color=INK, w0=1.0, w1=5.0):
        """Brush stroke whose width swells from w0 to w1 and back."""
        poly = self._p(spline(pts, False) if len(pts) > 2 else pts)
        n = len(poly)
        for i, (x, y) in enumerate(poly):
            t = i / max(1, n - 1)
            r = (w0 + (w1 - w0) * math.sin(math.pi * t)) * self.s / 2
            self.d.ellipse([x - r, y - r, x + r, y + r], fill=color)

    def ellipse(self, cx, cy, rx, ry, fill=None, outline=INK, width=4):
        s = self.s
        box = [(cx - rx) * s, (cy - ry) * s, (cx + rx) * s, (cy + ry) * s]
        self.d.ellipse(box, fill=fill, outline=outline, width=int(width * s) if outline else 0)

    def rect(self, x0, y0, x1, y1, fill=None, outline=INK, width=4):
        s = self.s
        self.d.rectangle([x0 * s, y0 * s, x1 * s, y1 * s], fill=fill, outline=outline, width=int(width * s) if outline else 0)

    def mask_of(self, pts, smooth=True):
        m = Image.new("L", self.img.size, 0)
        poly = self._p(spline(pts, True) if smooth else pts)
        ImageDraw.Draw(m).polygon(poly, fill=255)
        return m

    def halftone(self, mask, color=INK, spacing=9.0, radius=2.4, angle=35, fade=None):
        """Dot screen clipped to mask. fade=(x0, x1): dots shrink from x1 toward x0."""
        s = self.s
        W, H = self.img.size
        layer = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(layer)
        a = math.radians(angle)
        ca, sa = math.cos(a), math.sin(a)
        sp = spacing * s
        diag = int(math.hypot(W, H) / sp) + 2
        for i in range(-diag, diag):
            for j in range(-diag, diag):
                x = W / 2 + (i * ca - j * sa) * sp
                y = H / 2 + (i * sa + j * ca) * sp
                if not (0 <= x < W and 0 <= y < H):
                    continue
                r = radius * s
                if fade:
                    t = (x / s - fade[0]) / (fade[1] - fade[0])
                    t = max(0.0, min(1.0, t))
                    r *= t
                if r > 0.3 * s:
                    d.ellipse([x - r, y - r, x + r, y + r], fill=255)
        layer = ImageChops.multiply(layer, mask)
        self.img.paste(Image.new("RGBA", (W, H), color + (255,)), (0, 0), layer)

    def hatch(self, mask, color=INK, spacing=7.0, width=1.6, angle=45):
        s = self.s
        W, H = self.img.size
        layer = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(layer)
        a = math.radians(angle)
        dx, dy = math.cos(a), math.sin(a)
        L = math.hypot(W, H)
        k = -int(L / (spacing * s))
        while k * spacing * s < L:
            ox, oy = W / 2 - dy * k * spacing * s, H / 2 + dx * k * spacing * s
            d.line([ox - dx * L, oy - dy * L, ox + dx * L, oy + dy * L], fill=255, width=int(width * s))
            k += 1
        layer = ImageChops.multiply(layer, mask)
        self.img.paste(Image.new("RGBA", (W, H), color + (255,)), (0, 0), layer)

    def paste_masked(self, color, mask):
        self.img.paste(Image.new("RGBA", self.img.size, color + (255,)), (0, 0), mask)

    def text(self, xy, s, f_name, size, fill=INK, anchor="la"):
        f = font(f_name, size * self.s)
        self.d.text((xy[0] * self.s, xy[1] * self.s), s, font=f, fill=fill, anchor=anchor)

    def done(self, grain=0.0, seed=0):
        out = self.img.resize((self.w, self.h), Image.LANCZOS)
        if grain:
            out = paper_grain(out, grain, seed)
        return out


def paper_grain(img, amount=5.0, seed=0):
    rng = np.random.default_rng(seed)
    a = np.asarray(img.convert("RGBA")).astype(np.float32)
    n = rng.normal(0, amount, a.shape[:2])[..., None]
    a[..., :3] = np.clip(a[..., :3] + n, 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def distress(img, seed=0, strength=0.35):
    """Knock irregular holes out of the alpha channel, like a worn rubber stamp."""
    rng = np.random.default_rng(seed)
    w, h = img.size
    small = rng.random((h // 3 + 1, w // 3 + 1)).astype(np.float32)
    tex = Image.fromarray((small * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(0.8))
    t = np.asarray(tex).astype(np.float32) / 255
    fine = rng.random((h, w)).astype(np.float32)
    keep = ((t > strength) & (fine > strength * 0.35)).astype(np.float32)
    a = np.asarray(img).copy()
    a[..., 3] = (a[..., 3] * keep).astype(np.uint8)
    return Image.fromarray(a, "RGBA")


def torn_edge(width, depth, seed, step=14):
    """y-offsets of a torn paper edge across `width`."""
    r = random.Random(seed)
    pts = []
    x = 0
    while x <= width + step:
        pts.append((x, r.uniform(0, depth)))
        x += r.uniform(step * 0.5, step * 1.3)
    return pts


def graph_desk(w, h, cell=32, dark=False):
    base, grid = (DESK, GRID) if not dark else (CHARCOAL, (30, 30, 34))
    img = Image.new("RGB", (w, h), base)
    d = ImageDraw.Draw(img)
    for x in range(0, w, cell):
        d.line([x, 0, x, h], fill=grid, width=1)
    for y in range(0, h, cell):
        d.line([0, y, w, y], fill=grid, width=1)
    if not dark:
        yy, xx = np.mgrid[0:h, 0:w]
        v = np.clip((np.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2)) - 0.75) / 0.7, 0, 1)[..., None]
        a = np.asarray(img).astype(np.float32)
        a = a * (1 - v * 0.5) + np.array(DESK_EDGE, np.float32) * (v * 0.5)
        img = Image.fromarray(a.astype(np.uint8))
    return img


def rgb_glitch(img, seed, amount=1.0):
    """Channel split + displaced horizontal slices."""
    rng = random.Random(seed)
    a = np.asarray(img.convert("RGB")).copy()
    h, w = a.shape[:2]
    sh = int(6 * amount * w / 512)
    out = a.copy()
    out[..., 0] = np.roll(a[..., 0], sh, axis=1)
    out[..., 2] = np.roll(a[..., 2], -sh, axis=1)
    for _ in range(int(7 * amount)):
        y = rng.randrange(0, h - 4)
        hh = rng.randrange(3, max(4, int(h * 0.06)))
        dx = rng.randrange(-int(w * 0.09 * amount) - 1, int(w * 0.09 * amount) + 1)
        out[y:y + hh] = np.roll(out[y:y + hh], dx, axis=1)
    return Image.fromarray(out)
