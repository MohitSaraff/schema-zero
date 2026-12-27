#!/usr/bin/env python3
"""Deterministic audio synthesis for SCHEMA ZERO: 10 tactile SFX + 3 seamless ambient loops.

Writes .wav stems to /assets_src/audio and .ogg (Vorbis) to app/src/main/res/raw.
"""
import os
import subprocess
import wave

import numpy as np

from artkit import RES, SRC

SR = 44100
RAW = os.path.join(RES, "raw")
STEMS = os.path.join(SRC, "audio")


def t_axis(dur):
    return np.arange(int(SR * dur)) / SR


def env(n, attack=0.002, decay=6.0):
    t = np.arange(n) / SR
    return np.minimum(1.0, t / max(attack, 1e-5)) * np.exp(-decay * t)


def filt(x, lo=None, hi=None):
    """Zero-phase FFT band filter; circular, so loops stay seamless."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    g = np.ones_like(f)
    if hi:
        g *= 1 / np.sqrt(1 + (f / hi) ** 6)
    if lo:
        g *= 1 - 1 / np.sqrt(1 + (f / lo) ** 6)
    return np.fft.irfft(X * g, len(x))


def noise(n, seed):
    return np.random.default_rng(seed).uniform(-1, 1, n)


def midi(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def save(name, x, peak=0.89, quality=4):
    x = np.asarray(x, np.float64)
    if x.ndim == 1:
        x = np.stack([x, x], 1)
    x = x / max(1e-9, np.abs(x).max()) * peak
    pcm = (x * 32767).astype("<i2")
    os.makedirs(STEMS, exist_ok=True)
    os.makedirs(RAW, exist_ok=True)
    wav = os.path.join(STEMS, name + ".wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-c:a", "libvorbis", "-q:a", str(quality),
                    "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact",
                    os.path.join(RAW, name + ".ogg")], check=True)


def fade(x, a=0.002, r=0.02):
    n = len(x)
    na, nr = int(a * SR), int(r * SR)
    x = x.copy()
    x[:na] *= np.linspace(0, 1, na)
    x[n - nr:] *= np.linspace(1, 0, nr)
    return x


# ------------------------------------------------------------------ SFX
def sfx_typewriter_tick():
    n = int(0.07 * SR)
    click = filt(noise(n, 1), lo=1800, hi=9000) * env(n, 0.0005, 95)
    body = np.sin(2 * np.pi * 310 * t_axis(0.07)) * env(n, 0.0005, 70) * 0.5
    return fade(click + body, 0.0005, 0.01)


def sfx_query_run():
    t = t_axis(0.34)
    n = len(t)
    f = 220 + 900 * (t / t[-1]) ** 1.6
    sweep = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.01, 7) * 0.6
    paper = filt(noise(n, 2), lo=900, hi=6000) * np.exp(-((t - 0.11) / 0.07) ** 2) * 0.55
    clack = np.zeros(n)
    k = int(0.27 * SR)
    m = n - k
    clack[k:] = filt(noise(m, 3), lo=700, hi=5000) * env(m, 0.0005, 60) * 0.9
    return fade(sweep + paper + clack)


def sfx_checkpoint_pass():
    out = np.zeros(int(0.75 * SR))
    for i, m in enumerate((69, 73, 76, 81)):
        k = int(i * 0.085 * SR)
        n = len(out) - k
        t = np.arange(n) / SR
        f = midi(m)
        tone = (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2 * f * t) + 0.12 * np.sin(2 * np.pi * 3.01 * f * t))
        out[k:] += tone * env(n, 0.003, 5.5) * 0.5
    return fade(out, 0.002, 0.06)


def sfx_error_thud():
    t = t_axis(0.32)
    n = len(t)
    f = 130 * np.exp(-9 * t) + 48
    thud = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 13)
    buzz = np.sign(np.sin(2 * np.pi * 92 * t)) * env(n, 0.002, 16) * 0.22
    knock = filt(noise(n, 4), lo=200, hi=1600) * env(n, 0.0005, 55) * 0.6
    return fade(thud + filt(buzz, hi=1400) + knock)


def sfx_paper_pin():
    t = t_axis(0.2)
    n = len(t)
    rustle = filt(noise(n, 5), lo=1500, hi=8000) * np.exp(-((t - 0.04) / 0.035) ** 2) * 0.5
    k = int(0.085 * SR)
    m = n - k
    tack = np.zeros(n)
    tack[k:] = (filt(noise(m, 6), lo=600, hi=4500) * env(m, 0.0004, 85)
                + np.sin(2 * np.pi * 185 * np.arange(m) / SR) * env(m, 0.0004, 42) * 0.8)
    return fade(rustle + tack)


def sfx_thread_snap():
    t = t_axis(0.3)
    n = len(t)
    f = 520 * np.exp(-4.5 * t) + 180
    twang = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.0008, 15)
    twang += 0.4 * np.sin(2 * np.pi * np.cumsum(f * 2.02) / SR) * env(n, 0.0008, 22)
    snap = filt(noise(n, 7), lo=2500) * env(n, 0.0003, 120) * 0.7
    return fade(twang + snap)


def sfx_stamp_slam():
    t = t_axis(0.5)
    n = len(t)
    f = 95 * np.exp(-14 * t) + 42
    boom = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.0008, 9) * 1.2
    slap = filt(noise(n, 8), lo=300, hi=3500) * env(n, 0.0004, 40) * 0.9
    wood = np.sin(2 * np.pi * 236 * t) * env(n, 0.0005, 30) * 0.35
    k = int(0.09 * SR)
    lift = np.zeros(n)
    lift[k:] = filt(noise(n - k, 9), lo=2000, hi=7000) * np.exp(-((np.arange(n - k) / SR - 0.08) / 0.05) ** 2) * 0.12
    return fade(np.tanh((boom + slap + wood) * 1.4) + lift, 0.0005, 0.05)


def sfx_clearance_unlock():
    n = int(0.85 * SR)
    out = np.zeros(n)
    # two tumblers then a rising confirmation
    for i, k0 in enumerate((0.0, 0.11)):
        k = int(k0 * SR)
        m = int(0.08 * SR)
        out[k:k + m] += (filt(noise(m, 10 + i), lo=900, hi=6500) * env(m, 0.0004, 70)
                         + np.sin(2 * np.pi * (420 + 160 * i) * np.arange(m) / SR) * env(m, 0.0005, 50) * 0.6)
    for i, m_ in enumerate((62, 69, 74)):
        k = int((0.24 + i * 0.1) * SR)
        m = n - k
        t = np.arange(m) / SR
        f = midi(m_)
        out[k:] += (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t)) * env(m, 0.004, 4.5) * 0.4
    return fade(out, 0.001, 0.08)


def sfx_comms_ping():
    n = int(0.42 * SR)
    out = np.zeros(n)
    for i, m_ in enumerate((81, 88)):
        k = int(i * 0.09 * SR)
        m = n - k
        t = np.arange(m) / SR
        f = midi(m_)
        out[k:] += (np.sin(2 * np.pi * f * t) + 0.2 * np.sin(2 * np.pi * 2.76 * f * t)) * env(m, 0.002, 11) * 0.6
    return fade(out, 0.001, 0.04)


def sfx_glitch_burst():
    rng = np.random.default_rng(11)
    n = int(0.55 * SR)
    out = np.zeros(n)
    pos = 0
    while pos < n:
        seg = int(rng.uniform(0.012, 0.06) * SR)
        seg = min(seg, n - pos)
        t = np.arange(seg) / SR
        kind = rng.integers(0, 3)
        if kind == 0:
            hold = int(rng.integers(6, 40))
            v = np.repeat(rng.uniform(-1, 1, seg // hold + 1), hold)[:seg]
        elif kind == 1:
            v = np.sign(np.sin(2 * np.pi * rng.uniform(60, 1400) * t))
        else:
            v = np.zeros(seg)
        out[pos:pos + seg] = v * rng.uniform(0.4, 1.0)
        pos += seg
    sub = np.sin(2 * np.pi * 55 * np.arange(n) / SR) * 0.5
    return fade((out + sub) * np.linspace(1, 0.35, n), 0.001, 0.05)


SFX = {
    "sfx_typewriter_tick": sfx_typewriter_tick, "sfx_query_run": sfx_query_run, "sfx_checkpoint_pass": sfx_checkpoint_pass,
    "sfx_error_thud": sfx_error_thud, "sfx_paper_pin": sfx_paper_pin, "sfx_thread_snap": sfx_thread_snap,
    "sfx_stamp_slam": sfx_stamp_slam, "sfx_clearance_unlock": sfx_clearance_unlock, "sfx_comms_ping": sfx_comms_ping,
    "sfx_glitch_burst": sfx_glitch_burst,
}


# ------------------------------------------------------------------ loops
class Loop:
    """Stereo buffer where every note's tail wraps around, so the loop point is seamless."""

    def __init__(self, bpm, beats):
        self.beat = 60.0 / bpm
        self.n = int(round(beats * self.beat * SR))
        self.buf = np.zeros((self.n, 2))

    def add(self, beat, sig, gain=1.0, pan=0.0):
        start = int(round(beat * self.beat * SR)) % self.n
        idx = (start + np.arange(len(sig))) % self.n
        l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        np.add.at(self.buf[:, 0], idx, sig * gain * l)
        np.add.at(self.buf[:, 1], idx, sig * gain * r)


def rhodes(m, dur):
    t = t_axis(dur)
    f = midi(m)
    mod = np.sin(2 * np.pi * f * 14 * t) * np.exp(-28 * t) * 0.5 + np.sin(2 * np.pi * f * t) * 0.9 * np.exp(-2.2 * t)
    tone = np.sin(2 * np.pi * f * t + mod) + 0.25 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-4 * t)
    trem = 1 + 0.12 * np.sin(2 * np.pi * 4.6 * t)
    return fade(tone * env(len(t), 0.004, 1.5) * trem, 0.002, 0.08)


def upright(m, dur):
    t = t_axis(dur)
    f = midi(m)
    tone = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-9 * t) + 0.2 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-14 * t)
    pluck = filt(noise(len(t), m), lo=400, hi=2500) * env(len(t), 0.0005, 90) * 0.3
    return fade((tone + pluck) * env(len(t), 0.004, 3.4), 0.002, 0.04)


def brush(dur, seed, bright=5000, decay=22):
    n = int(dur * SR)
    return fade(filt(noise(n, seed), lo=bright * 0.6, hi=bright * 2.2) * env(n, 0.004, decay), 0.001, 0.02)


def kick(dur=0.35, f0=110, f1=44):
    t = t_axis(dur)
    f = (f0 - f1) * np.exp(-22 * t) + f1
    return fade(np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.001, 11), 0.001, 0.03)


def saw_pad(m, dur, detune=0.006, cutoff=900):
    t = t_axis(dur)
    out = np.zeros(len(t))
    for k, d in enumerate((-detune, 0, detune)):
        f = midi(m) * (1 + d)
        out += 2 * ((f * t + k * 0.31) % 1.0) - 1
    return filt(out / 3, hi=cutoff)


def bgm_night_shift():
    L = Loop(74, 32)
    chords = [  # Dm9 | G13 | Cmaj9 | A7#9, then a variation
        ([62, 65, 69, 72, 76], [38, 45, 41, 44]), ([59, 65, 69, 71, 76], [43, 47, 50, 49]),
        ([60, 64, 67, 71, 74], [36, 40, 43, 47]), ([61, 67, 72, 76, 79], [45, 49, 52, 44]),
        ([62, 65, 69, 72, 77], [38, 41, 45, 48]), ([59, 65, 69, 71, 74], [43, 50, 47, 42]),
        ([60, 64, 67, 71, 76], [36, 43, 40, 46]), ([61, 67, 70, 76, 79], [45, 52, 49, 39]),
    ]
    sw = 0.64  # swung off-beat
    for bar, (ch, bass) in enumerate(chords):
        b0 = bar * 4
        for hit, g in ((0, 1.0), (1 + sw, 0.7), (3, 0.5)):
            for i, m in enumerate(ch):
                L.add(b0 + hit + i * 0.012, rhodes(m, 2.6), 0.105 * g, pan=-0.35 + 0.18 * i)
        for q, m in enumerate(bass):
            L.add(b0 + q, upright(m, 0.95), 0.5, pan=0.05)
        if bar % 2 == 1:
            L.add(b0 + 3 + sw, upright(bass[3] + 1, 0.4), 0.3)
        for q in range(4):
            L.add(b0 + q, brush(0.5, 100 + bar * 8 + q, 4200, 9), 0.055, pan=0.3)
            L.add(b0 + q + sw, brush(0.2, 300 + bar * 8 + q, 6500, 30), 0.07, pan=0.4)
        L.add(b0 + 1, brush(0.3, 500 + bar, 2600, 16), 0.11, pan=-0.1)
        L.add(b0 + 3, brush(0.3, 600 + bar, 2600, 16), 0.11, pan=-0.1)
        L.add(b0, kick(0.3, 80, 46), 0.2)
    # a sparse muted lead answering every second bar
    lead = [(6.0 + sw, 81), (7.0, 79), (7 + sw, 76), (14.0 + sw, 77), (15.0, 76), (15 + sw, 72), (22 + sw, 84), (23.0, 81),
            (30.0, 79), (30 + sw, 76), (31.0, 73)]
    for b, m in lead:
        L.add(b, rhodes(m + 12, 1.2), 0.06, pan=0.45)
    hiss = filt(noise(L.n, 900), lo=2500, hi=9000) * 0.012
    crackle = (np.random.default_rng(901).random(L.n) > 0.99965) * np.random.default_rng(902).uniform(-1, 1, L.n) * 0.12
    L.buf += (hiss + filt(crackle, lo=900))[:, None]
    L.buf[:, 0] = filt(L.buf[:, 0], hi=7500)
    L.buf[:, 1] = filt(L.buf[:, 1], hi=7500)
    return np.tanh(L.buf * 1.6)


def bgm_deep_trace():
    L = Loop(104, 32)
    roots = [38, 38, 34, 36, 38, 38, 41, 33]
    pattern = [0, 0.75, 1.5, 2.5, 3.0, 3.75]           # syncopated 16ths
    arp = [0, 7, 12, 15, 12, 7, 14, 10]
    for bar, root in enumerate(roots):
        b0 = bar * 4
        for i, p in enumerate(pattern):
            L.add(b0 + p, upright(root + (12 if i == 3 else 0), 0.42), 0.55)
        for s in range(16):
            if s % 2 == 0 or s in (3, 11):
                m = root + 36 + arp[(s + bar) % 8]
                t = t_axis(0.22)
                pl = (np.sign(np.sin(2 * np.pi * midi(m) * t)) * 0.5 + np.sin(2 * np.pi * midi(m) * t)) * env(len(t), 0.002, 17)
                L.add(b0 + s * 0.25, filt(pl, hi=2600), 0.075, pan=0.5 if s % 4 == 0 else -0.5)
            L.add(b0 + s * 0.25, brush(0.06, 2000 + s, 8000, 70), 0.05 if s % 4 else 0.085, pan=0.25)
        for p in (0, 1.5, 2.5):
            L.add(b0 + p, kick(0.3, 120, 50), 0.5)
        L.add(b0 + 3.5, kick(0.25, 120, 50), 0.3)
        L.add(b0 + 1, brush(0.16, 2100 + bar, 2200, 30), 0.2)
        L.add(b0 + 3, brush(0.16, 2200 + bar, 2200, 30), 0.2)
        pad = saw_pad(root + 24, 4 * L.beat + 0.5, cutoff=700) * np.hanning(int((4 * L.beat + 0.5) * SR))
        L.add(b0, pad, 0.16, pan=-0.2)
        L.add(b0, saw_pad(root + 31, 4 * L.beat + 0.5, cutoff=700) * np.hanning(int((4 * L.beat + 0.5) * SR)), 0.11, pan=0.2)
    return np.tanh(L.buf * 1.5)


def bgm_singularity_90():
    L = Loop(90, 32)
    T = L.n / SR
    t = np.arange(L.n) / SR
    # drone: low D with a tritone beating against it; LFO periods divide the loop exactly
    drone = np.zeros(L.n)
    for m, g, k in ((26, 1.0, 2), (38, 0.6, 3), (44, 0.28, 5), (45, 0.2, 7)):
        f = round(midi(m) * T) / T              # whole number of cycles per loop
        saw = 2 * ((f * t) % 1.0) - 1
        drone += saw * g * (0.65 + 0.35 * np.sin(2 * np.pi * k * t / T))
    drone = filt(drone, hi=420) * 0.5
    L.buf += drone[:, None]
    for bar in range(8):
        b0 = bar * 4
        for q in range(4):                       # countdown clock
            tk = t_axis(0.05)
            L.add(b0 + q, np.sin(2 * np.pi * (1900 if q == 0 else 1500) * tk) * env(len(tk), 0.0005, 90), 0.16, pan=-0.6 + 0.4 * q)
            L.add(b0 + q + 0.5, brush(0.04, 3000 + q, 9000, 90), 0.04, pan=0.5)
        L.add(b0, kick(0.5, 70, 36), 0.75)       # heartbeat
        L.add(b0 + 0.75, kick(0.4, 62, 36), 0.5)
        swell_len = 4 * L.beat
        n = int(swell_len * SR)
        rise = np.linspace(0, 1, n) ** 2.2
        for m, pan in ((62 + bar, -0.5), (63 + bar, 0.5)):   # minor seconds climbing a semitone each bar
            L.add(b0, saw_pad(m, swell_len, 0.004, 1500) * rise * np.hanning(n * 2)[:n] * 2, 0.085, pan=pan)
        if bar % 2 == 1:
            g = brush(0.5, 3100 + bar, 5000, 6)
            L.add(b0 + 3.5, g[::-1].copy(), 0.12)
    return np.tanh(L.buf * 1.3)


LOOPS = {"bgm_night_shift": bgm_night_shift, "bgm_deep_trace": bgm_deep_trace, "bgm_singularity_90": bgm_singularity_90}


def main():
    for name, fn in SFX.items():
        save(name, fn(), quality=5)
    for name, fn in LOOPS.items():
        x = fn()
        seam = float(np.abs(x[0] - x[-1]).max())
        assert seam < 0.12, (name, seam)
        save(name, x, peak=0.8, quality=3)
    total = sum(os.path.getsize(os.path.join(RAW, n + ".ogg")) for n in list(SFX) + list(LOOPS))
    print(f"OK: {len(SFX)} SFX, {len(LOOPS)} loops, {total // 1024} KB ogg")


if __name__ == "__main__":
    main()
