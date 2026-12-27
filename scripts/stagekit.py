"""Frame-by-frame motion-dossier stage used by generate_story_videos.py."""
import math
import os
import random
import subprocess
import wave

import numpy as np
from PIL import Image, ImageDraw

from artkit import (CHARCOAL, CRIMSON, DESK, GREY, INK, PAPER, SRC, TAPE, WHITE, YELLOW, font, graph_desk, paper_grain,
                    rgb_glitch, torn_edge)

SR = 44100
KEYWORDS = {"SELECT", "FROM", "WHERE", "JOIN", "ON", "GROUP", "BY", "HAVING", "ORDER", "LIMIT", "WITH", "AS", "AND", "OR",
            "BEGIN", "TRANSACTION", "COMMIT", "ROLLBACK", "UPDATE", "SET", "DELETE", "DROP", "TABLE", "INSERT", "INTO",
            "VALUES", "COUNT", "SUM"}


def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))


def ease_out(p):
    p = clamp(p)
    return 1 - (1 - p) ** 3


def ease_back(p):
    p = clamp(p)
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (p - 1) ** 3 + c1 * (p - 1) ** 2


def typed(s, t, t0, cps=28):
    return s[:max(0, int((t - t0) * cps))]


class Stage:
    def __init__(self, w=720, h=1280, fps=24):
        self.W, self.H, self.fps = w, h, fps
        self.K = w / 720.0
        self._cache = {}
        self.desk = paper_grain(graph_desk(w, h, int(36 * self.K)).convert("RGBA"), 2.5, 1).convert("RGB")
        term = Image.new("RGB", (w, h), CHARCOAL)
        d = ImageDraw.Draw(term)
        for y in range(0, h, max(3, int(4 * self.K))):
            d.line([0, y, w, y], fill=(26, 24, 27), width=1)
        yy, xx = np.mgrid[0:h, 0:w]
        v = np.clip(np.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2)) - 0.55, 0, 1)[..., None]
        a = np.asarray(term).astype(np.float32)
        a = a * (1 - v * 0.55) + np.array((90, 20, 16), np.float32) * (v * 0.55)
        self.term = Image.fromarray(a.astype(np.uint8))

    # ---------------------------------------------------------------- basics
    def p(self, v):
        return int(round(v * self.K))

    def f(self, name, size):
        return font(name, max(6, self.p(size)))

    def new(self, dark=False):
        return (self.term if dark else self.desk).copy()

    def cached(self, key, make):
        if key not in self._cache:
            self._cache[key] = make()
        return self._cache[key]

    def paste(self, frame, img, x, y, alpha=1.0, center=False):
        px, py = self.p(x), self.p(y)
        if center:
            px -= img.width // 2
            py -= img.height // 2
        if alpha < 0.999:
            img = img.copy()
            img.putalpha(img.getchannel("A").point(lambda v: int(v * clamp(alpha))))
        frame.paste(img, (px, py), img)

    # ---------------------------------------------------------------- paper
    def card(self, w, h, fill=PAPER, shadow=8, border=3):
        def make():
            s = self.p(shadow)
            img = Image.new("RGBA", (self.p(w) + s, self.p(h) + s), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            d.rectangle([s, s, self.p(w) + s - 1, self.p(h) + s - 1], fill=INK + (255,))
            d.rectangle([0, 0, self.p(w) - 1, self.p(h) - 1], fill=fill + (255,), outline=INK + (255,), width=self.p(border))
            return img
        return self.cached(("card", w, h, fill, shadow), make).copy()

    def tape(self, frame, cx, cy, angle=-8, w=120, h=36, seed=1):
        def make():
            r = random.Random(seed)
            W, Hh = self.p(w), self.p(h)
            img = Image.new("RGBA", (W, Hh), (0, 0, 0, 0))
            left = [(r.uniform(0, W * 0.04), y) for y in range(Hh, -1, -max(2, Hh // 6))]
            right = [(W - r.uniform(0, W * 0.04), y) for y in range(0, Hh + 1, max(2, Hh // 6))]
            ImageDraw.Draw(img).polygon(left + right, fill=TAPE + (200,))
            return img.rotate(angle, resample=Image.BICUBIC, expand=True)
        self.paste(frame, self.cached(("tape", angle, w, h, seed), make), cx, cy, center=True)

    def banner(self, text, sub=None, size=74, angle=-3, seed=3, fill=PAPER, ink=INK, width=None):
        """Torn-paper title strip with tape, rotated. Returns RGBA."""
        def make():
            f = self.f("newsreader_bold", size)
            tw = int(ImageDraw.Draw(Image.new("RGB", (4, 4))).textlength(text, font=f))
            W = max(tw + self.p(110), self.p(width or 0))
            Hh = self.p(size * 1.75 + (38 if sub else 0))
            s = self.p(9)
            img = Image.new("RGBA", (W + s + self.p(40), Hh + s + self.p(60)), (0, 0, 0, 0))
            ox, oy = self.p(20), self.p(30)
            top = torn_edge(W, self.p(11), seed, self.p(13))
            bot = torn_edge(W, self.p(11), seed + 1, self.p(13))
            poly = [(ox + min(W, x), oy + y) for x, y in top] + [(ox + min(W, x), oy + Hh - y) for x, y in reversed(bot)]
            d = ImageDraw.Draw(img)
            d.polygon([(x + s, y + s) for x, y in poly], fill=INK + (255,))
            d.polygon(poly, fill=fill + (255,))
            d.line(poly + [poly[0]], fill=INK + (255,), width=self.p(3))
            cy = oy + Hh / 2 - (self.p(18) if sub else 0)
            d.text((ox + W / 2, cy), text, font=f, fill=ink + (255,), anchor="mm")
            if sub:
                d.text((ox + W / 2, oy + Hh - self.p(40)), sub, font=self.f("jetbrains_mono_semibold", 21), fill=ink + (255,), anchor="mm")
            r = random.Random(seed)
            tp = Image.new("RGBA", (self.p(130), self.p(38)), TAPE + (205,)).rotate(r.uniform(-9, 9), expand=True, resample=Image.BICUBIC)
            img.paste(tp, (ox + W // 2 - tp.width // 2, oy - tp.height // 2), tp)
            return img.rotate(angle, resample=Image.BICUBIC, expand=True)
        return self.cached(("banner", text, sub, size, angle, seed, fill), make)

    def drop_banner(self, frame, t, t0, text, y, sub=None, **kw):
        """Banner that drops in from above at t0."""
        if t < t0:
            return
        img = self.banner(text, sub, **kw)
        e = ease_back((t - t0) / 0.45)
        yy = -img.height / self.K + (y + img.height / self.K) * e
        self.paste(frame, img, 360 - img.width / self.K / 2, yy - img.height / self.K / 2 + 0)

    # ---------------------------------------------------------------- text
    def text(self, frame, x, y, s, name="jetbrains_mono_medium", size=26, fill=INK, anchor="la"):
        ImageDraw.Draw(frame).text((self.p(x), self.p(y)), s, font=self.f(name, size), fill=fill, anchor=anchor)

    def width(self, s, name, size):
        return ImageDraw.Draw(Image.new("RGB", (4, 4))).textlength(s, font=self.f(name, size)) / self.K

    def highlight(self, frame, x, y, w, h, p=1.0, color=YELLOW):
        if p <= 0:
            return
        d = ImageDraw.Draw(frame)
        d.rectangle([self.p(x), self.p(y), self.p(x + w * clamp(p)), self.p(y + h)], fill=color)

    def sql(self, frame, x, y, line, size=27, fill=INK, cursor=False):
        """Monospace SQL with yellow highlighter behind keywords."""
        f = self.f("jetbrains_mono_semibold", size)
        d = ImageDraw.Draw(frame)
        cx = self.p(x)
        cw = d.textlength("M", font=f)
        i = 0
        word = ""
        tokens = []
        for ch in line:
            if ch.isalnum() or ch == "_":
                word += ch
            else:
                if word:
                    tokens.append(word)
                    word = ""
                tokens.append(ch)
        if word:
            tokens.append(word)
        in_str = False
        for tok in tokens:
            w = cw * len(tok)
            if tok == "'":
                in_str = not in_str
                d.text((cx, self.p(y)), tok, font=f, fill=CRIMSON)
            elif in_str:
                d.text((cx, self.p(y)), tok, font=f, fill=CRIMSON)
            elif tok.upper() in KEYWORDS and tok.isupper():
                d.rectangle([cx - self.p(2), self.p(y + size * 0.08), cx + w + self.p(2), self.p(y + size * 1.22)], fill=YELLOW)
                d.text((cx, self.p(y)), tok, font=f, fill=INK)
            else:
                d.text((cx, self.p(y)), tok, font=f, fill=fill)
            cx += w
        if cursor:
            d.rectangle([cx + self.p(2), self.p(y + 2), cx + self.p(2) + cw * 0.6, self.p(y + size * 1.2)], fill=fill)

    def circle(self, frame, cx, cy, rx, ry, p=1.0, color=CRIMSON, width=5, seed=2):
        """Hand-drawn double ellipse drawn progressively."""
        r = random.Random(seed)
        d = ImageDraw.Draw(frame)
        for k in range(2):
            pts = []
            n = 48
            upto = int(n * clamp(p * 1.15 - k * 0.15))
            for i in range(upto + 1):
                a = -2.0 + i * (2 * math.pi + 0.45) / n
                pts.append((self.p(cx + (rx + r.uniform(-3, 3) - k * 5) * math.cos(a)),
                            self.p(cy + (ry + r.uniform(-2, 2) - k * 3) * math.sin(a))))
            if len(pts) > 1:
                d.line(pts, fill=color, width=self.p(width), joint="curve")

    def arrow(self, frame, pts, p=1.0, color=CRIMSON, width=5):
        from artkit import spline
        poly = spline(pts, False, 12)
        upto = max(2, int(len(poly) * clamp(p)))
        px = [(self.p(x), self.p(y)) for x, y in poly[:upto]]
        d = ImageDraw.Draw(frame)
        d.line(px, fill=color, width=self.p(width), joint="curve")
        if p >= 1.0:
            (x1, y1), (x0, y0) = px[-1], px[-4]
            a = math.atan2(y1 - y0, x1 - x0)
            L = self.p(24)
            for da in (2.6, -2.6):
                d.line([x1, y1, x1 + L * math.cos(a + da), y1 + L * math.sin(a + da)], fill=color, width=self.p(width))

    # ---------------------------------------------------------------- pictures
    def portrait(self, name, size=300, border=4, shadow=8):
        def make():
            im = Image.open(os.path.join(SRC, "portraits", name + ".png")).convert("RGB").resize((self.p(size), self.p(size)), Image.LANCZOS)
            s = self.p(shadow)
            out = Image.new("RGBA", (im.width + s, im.height + s), (0, 0, 0, 0))
            d = ImageDraw.Draw(out)
            d.rectangle([s, s, out.width - 1, out.height - 1], fill=INK + (255,))
            out.paste(im, (0, 0))
            d.rectangle([0, 0, im.width - 1, im.height - 1], outline=INK + (255,), width=self.p(border))
            return out
        return self.cached(("portrait", name, size), make)

    def slide_portrait(self, frame, t, t0, name, x, y, size=300, from_left=True):
        if t < t0:
            return
        e = ease_back((t - t0) / 0.5)
        start = -size - 20 if from_left else 740
        self.paste(frame, self.portrait(name, size), start + (x - start) * e, y)

    def picture(self, sub, name, width):
        def make():
            im = Image.open(os.path.join(SRC, sub, name + ".png")).convert("RGBA")
            w = self.p(width)
            return im.resize((w, int(im.height * w / im.width)), Image.LANCZOS)
        return self.cached(("pic", sub, name, width), make)

    def stamp(self, frame, t, t0, name, cx, cy, width=460):
        """Rubber stamp slam at t0. Returns the camera shake offset to apply."""
        if t < t0 - 0.16:
            return 0
        base = self.picture("stamps", name, width)
        if t < t0:
            q = (t - (t0 - 0.16)) / 0.16
            sc = 2.4 - 1.4 * q * q
            im = base.resize((int(base.width * sc), int(base.height * sc)), Image.BILINEAR)
            self.paste(frame, im, cx, cy, alpha=0.25 + 0.75 * q, center=True)
            return 0
        self.paste(frame, base, cx, cy, center=True)
        dt = t - t0
        return int(self.p(14) * math.exp(-dt * 16) * math.cos(dt * 90)) if dt < 0.3 else 0

    def dialogue(self, frame, t, t0, speaker, line, y=940, h=230, cps=30, dark=False):
        """Torn dialogue slip with a typewriter line."""
        if t < t0:
            return
        e = ease_out((t - t0) / 0.35)
        card = self.card(620, h, fill=PAPER if not dark else (27, 27, 31))
        yy = 1300 + (y - 1300) * e
        self.paste(frame, card, 50, yy)
        self.tape(frame, 80, yy + 4, -24, 110, 32, seed=7)
        ink = INK if not dark else (236, 236, 239)
        self.text(frame, 84, yy + 30, speaker, "inter_bold", 20, CRIMSON if dark else INK)
        d = ImageDraw.Draw(frame)
        d.line([self.p(84), self.p(yy + 62), self.p(84 + self.width(speaker, "inter_bold", 20)), self.p(yy + 62)], fill=YELLOW if not dark else CRIMSON, width=self.p(4))
        shown = typed(line, t, t0 + 0.3, cps)
        words, lines, cur = shown.split(" "), [], ""
        for wd in words:
            if self.width(cur + " " + wd, "jetbrains_mono_medium", 25) > 550 and cur:
                lines.append(cur)
                cur = wd
            else:
                cur = (cur + " " + wd).strip()
        lines.append(cur)
        for i, ln in enumerate(lines):
            self.text(frame, 84, yy + 82 + i * 36, ln, "jetbrains_mono_medium", 25, ink)

    # ---------------------------------------------------------------- transitions
    def tear(self, frame, dark_frame, p, seed=5):
        """Rip the paper desk open along a diagonal, revealing dark_frame underneath."""
        if p <= 0:
            return frame
        if p >= 1:
            return dark_frame
        r = random.Random(seed)
        W, H = self.W, self.H
        half = p * W * 0.95
        left, right = [], []
        y = -40
        while y < H + 40:
            cx = W * 0.5 + (y - H / 2) * 0.22
            left.append((cx - half + r.uniform(-18, 18) * self.K, y))
            right.append((cx + half + r.uniform(-18, 18) * self.K, y))
            y += r.uniform(22, 50) * self.K
        poly = left + right[::-1]
        rim = Image.new("L", (W, H), 0)
        dr = ImageDraw.Draw(rim)
        dr.polygon(poly, fill=255)
        dr.line(poly + [poly[0]], fill=255, width=self.p(16))
        out = frame.copy()
        out.paste(Image.new("RGB", (W, H), WHITE), (0, 0), rim)
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).polygon(poly, fill=255)
        out.paste(dark_frame, (0, 0), m)
        return out

    def glitch(self, frame, amount, seed):
        return rgb_glitch(frame, seed, amount) if amount > 0.02 else frame

    def fade(self, frame, t, dur, fin=0.35, fout=0.5, color=(0, 0, 0)):
        k = min(clamp(t / fin), clamp((dur - t) / fout))
        if k >= 0.999:
            return frame
        return Image.blend(Image.new("RGB", frame.size, color), frame, k)

    def shake(self, frame, dy):
        if not dy:
            return frame
        out = frame.copy()
        out.paste(frame, (0, dy))
        return out


# -------------------------------------------------------------------- audio
def _load(name):
    with wave.open(os.path.join(SRC, "audio", name + ".wav")) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768
    return a.reshape(-1, 2)


def mix_audio(path, dur, beds=(), events=()):
    n = int(dur * SR)
    out = np.zeros((n, 2), np.float32)
    for name, t0, t1, gain in beds:
        src = _load(name)
        a, b = int(t0 * SR), min(n, int(t1 * SR))
        seg = np.resize(src, (b - a, 2)) if len(src) < b - a else src[:b - a]
        if len(src) < b - a:
            reps = (b - a) // len(src) + 1
            seg = np.concatenate([src] * reps)[:b - a]
        e = np.ones(b - a, np.float32)
        fi, fo = min(int(0.6 * SR), (b - a) // 2), min(int(0.9 * SR), (b - a) // 2)
        e[:fi] = np.linspace(0, 1, fi)
        e[-fo:] = np.linspace(1, 0, fo)
        out[a:b] += seg * e[:, None] * gain
    for t, name, gain in events:
        src = _load(name)
        a = int(t * SR)
        if a >= n:
            continue
        b = min(n, a + len(src))
        out[a:b] += src[:b - a] * gain
    out = np.tanh(out * 1.1) * 0.9
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((out * 32767).astype("<i2").tobytes())


def ticks(t0, text, cps=28, gain=0.22, every=3):
    """Typewriter tick events for a line typed from t0."""
    return [(t0 + i / cps, "sfx_typewriter_tick", gain) for i in range(0, len(text), every)]


def encode(stage, draw, dur, out_path, wav_path, crf=26):
    n = int(round(dur * stage.fps))
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{stage.W}x{stage.H}",
           "-r", str(stage.fps), "-i", "-", "-i", wav_path, "-c:v", "libx264", "-preset", "slow", "-pix_fmt", "yuv420p",
           "-crf", str(crf), "-movflags", "+faststart", "-c:a", "aac", "-b:a", "96k", "-t", f"{dur:.3f}",
           "-map_metadata", "-1", "-fflags", "+bitexact", out_path]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        frame = draw(i / stage.fps)
        if frame.mode != "RGB":
            frame = frame.convert("RGB")
        proc.stdin.write(frame.tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg failed for " + out_path)
