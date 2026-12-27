#!/usr/bin/env python3
"""Deterministic 9:16 motion-dossier cutscenes for SCHEMA ZERO (Pillow + numpy + FFmpeg).

Run generate_assets.py and generate_audio.py first: this consumes their portraits, stamps and stems.
  7 in-app cutscenes -> app/src/main/res/raw/*.mp4 (720x1280, 24 fps) + captions in assets/cutscenes/*.json
  promo trailer      -> marketing/promo_trailer_9x16.mp4 (1080x1920, 30 fps, not bundled)
"""
import json
import math
import os
import random
import sys
import tempfile

from PIL import Image, ImageDraw

from artkit import CHARCOAL, CRIMSON, CYAN, GREEN, GREY, INK, PAPER, RES, ROOT, TAPE, WHITE, YELLOW
from stagekit import Stage, clamp, ease_back, ease_out, encode, mix_audio, ticks, typed

RAW = os.path.join(RES, "raw")
CAPTIONS = os.path.join(ROOT, "app", "src", "main", "assets", "cutscenes")
MARKETING = os.path.join(ROOT, "marketing")
LIGHT = (236, 236, 239)


def line_starts(lines, t0, cps, gap=0.18):
    out, t = [], t0
    for ln in lines:
        out.append(t)
        t += len(ln) / cps + gap
    return out


def log_card(st, frame, t, t0, x, y, w, title, lines, cps=30, size=24, lh=46, hl=None, sql=False, dark=False):
    """Taped log slip with typewriter lines. hl = {line_index: time} yellow sweeps. Returns line y positions."""
    if t < t0:
        return []
    h = 78 + lh * len(lines) + 22
    e = ease_back((t - t0) / 0.4)
    yy = y + (1 - e) * 60
    st.paste(frame, st.card(w, h, fill=PAPER if not dark else (27, 27, 31)), x, yy, alpha=clamp((t - t0) / 0.15))
    d = ImageDraw.Draw(frame)
    d.rectangle([st.p(x), st.p(yy), st.p(x + w) - 1, st.p(yy + 50)], fill=INK if not dark else CRIMSON)
    st.text(frame, x + 20, yy + 11, title, "jetbrains_mono_semibold", 21, PAPER)
    st.tape(frame, x + w - 60, yy + 2, 14, 120, 34, seed=11)
    starts = line_starts(lines, t0 + 0.35, cps)
    ys = []
    for i, ln in enumerate(lines):
        ly = yy + 72 + i * lh
        ys.append(ly)
        if hl and i in hl:
            st.highlight(frame, x + 14, ly - 2, w - 28, lh - 8, (t - hl[i]) / 0.35)
        shown = typed(ln, t, starts[i], cps)
        if not shown:
            continue
        typing = len(shown) < len(ln)
        if sql:
            st.sql(frame, x + 22, ly, shown, size, INK if not dark else LIGHT, cursor=typing)
        else:
            st.text(frame, x + 22, ly, shown, "jetbrains_mono_medium", size, INK if not dark else LIGHT)
    return ys


def type_events(lines, t0, cps, gain=0.2):
    ev = []
    for ln, s in zip(lines, line_starts(lines, t0 + 0.35, cps)):
        ev += ticks(s, ln, cps, gain)
    return ev


def term_lines(st, frame, t, items, x=56, size=27, color=LIGHT):
    """items: (t0, y, text, color?) typed on the dark terminal."""
    for it in items:
        t0, y, s = it[0], it[1], it[2]
        col = it[3] if len(it) > 3 else color
        shown = typed(s, t, t0, 26)
        if shown:
            cur = "_" if len(shown) < len(s) or int(t * 3) % 2 == 0 else ""
            st.text(frame, x, y, shown + cur, "jetbrains_mono_semibold", size, col)


# =============================================================== 1. prologue
def prologue(st):
    dur = 14.0
    lines = ["02:13:58  gpu_load      21%", "02:14:00  gpu_load     104%", "02:14:00  active_jobs    0"]
    maya = "Scheduler says zero jobs. Something is eating our GPUs."

    def draw(t):
        f = st.new()
        st.drop_banner(f, t, 0.3, "HELIOS AI", 150, sub="NIGHT SHIFT  ·  02:14 AM", size=70, angle=-2, seed=3)
        ys = log_card(st, f, t, 1.6, 60, 300, 600, "gpu_telemetry  //  cluster-east", lines, cps=22, size=27, lh=54,
                      hl={1: 4.3, 2: 5.7})
        if t > 4.7 and ys:
            st.circle(f, 540, ys[1] + 18, 86, 34, (t - 4.7) / 0.4)
        if t > 5.0:
            k = ease_back((t - 5.0) / 0.35)
            st.text(f, 250, 640 + (1 - k) * 30, "+400%", "newsreader_bold", 120, CRIMSON, "mm")
            st.arrow(f, [(440, 640), (560, 600), (590, 470)], (t - 5.2) / 0.3)
        st.slide_portrait(f, t, 6.6, "portrait_maya_alert", 400, 600, 250, from_left=False)
        st.dialogue(f, t, 7.0, "MAYA  ·  LEAD NIGHT-SHIFT ENGINEER", maya, y=900, h=210, cps=26)
        dy = st.stamp(f, t, 10.6, "stamp_access_revoked", 372, 410, 560)
        f = st.shake(f, dy)
        st.drop_banner(f, t, 11.7, "SOLVE THE BREACH", 1180, size=66, angle=3, seed=9, fill=YELLOW)
        return st.fade(f, t, dur)

    ev = type_events(lines, 1.6, 22) + ticks(7.3, maya, 26, 0.16) + [
        (0.3, "sfx_paper_pin", 0.7), (1.6, "sfx_paper_pin", 0.6), (4.3, "sfx_comms_ping", 0.5), (5.0, "sfx_error_thud", 0.9),
        (6.6, "sfx_comms_ping", 0.6), (10.6, "sfx_stamp_slam", 1.0), (11.7, "sfx_paper_pin", 0.8)]
    caps = [(0.3, 1.6, "Helios AI. Night shift. 02:14 AM."), (1.6, 6.5, "GPU load spikes 400% while the scheduler reports zero active jobs."),
            (6.6, 10.5, "Maya: Scheduler says zero jobs. Something is eating our GPUs."), (10.6, 11.7, "ACCESS REVOKED."),
            (11.7, 14.0, "Solve the breach.")]
    return dur, draw, [("bgm_night_shift", 0, dur, 0.5)], ev, caps


# =============================================================== 2. act 2 swarm
def act2_swarm(st):
    dur = 11.0
    rows = ["svc-render-02     4.10%", "svc-train-11     12.75%", "svc-telemetry-7f  0.20%", "svc-eval-04       3.30%",
            "svc-batch-09      8.05%"]
    r = random.Random(42)
    src = (360, 372)
    nodes = []
    for i in range(40):
        a = r.uniform(0, 2 * math.pi)
        d = r.uniform(190, 560)
        nodes.append((clamp(360 + d * math.cos(a) * 0.62, 40, 680), clamp(700 + d * math.sin(a) * 0.72, 480, 1190), r.uniform(0, 1.6)))
    labels = [("billing_tasks", 90, 640, -5), ("cafeteria_orders", 380, 880, 4), ("audit_logs", 150, 1090, -3)]

    def draw(t):
        f = st.new()
        ys = log_card(st, f, t, 0.3, 70, 160, 580, "gpu_slices  //  share by agent", rows, cps=60, size=26, lh=48, hl={2: 1.5})
        if t > 3.0:
            d = ImageDraw.Draw(f)
            for i, (x, y, delay) in enumerate(nodes):
                p = ease_out((t - 3.0 - delay) / 0.5)
                if p <= 0:
                    continue
                ex, ey = src[0] + (x - src[0]) * p, src[1] + (y - src[1]) * p
                mx, my = (src[0] + ex) / 2 + (i % 5 - 2) * 14, (src[1] + ey) / 2 + 26 * p
                d.line([st.p(src[0]), st.p(src[1]), st.p(mx), st.p(my), st.p(ex), st.p(ey)], fill=CRIMSON, width=st.p(3), joint="curve")
                if p > 0.95:
                    rr = 15
                    d.rectangle([st.p(x - rr), st.p(y - rr), st.p(x + rr), st.p(y + rr)], fill=PAPER, outline=INK, width=st.p(3))
                    d.ellipse([st.p(x - 6), st.p(y - 6), st.p(x + 6), st.p(y + 6)], fill=CRIMSON)
            st.circle(f, 360, 372, 290, 34, (t - 3.0) / 0.3, seed=4)
        for i, (name, x, y, ang) in enumerate(labels):
            t0 = 4.4 + i * 0.7
            if t > t0:
                e = ease_back((t - t0) / 0.35)
                b = st.banner(name, None, size=34, angle=ang, seed=20 + i)
                st.paste(f, b, x, y + (1 - e) * 40, alpha=clamp((t - t0) / 0.15))
        st.drop_banner(f, t, 8.0, "TRACE THE SWARM", 640, sub="ACT 2  ·  FOLLOW THE COMPUTE", size=64, angle=-3, seed=14, fill=YELLOW)
        return st.fade(f, t, dur)

    ev = [(0.3, "sfx_paper_pin", 0.7), (1.5, "sfx_checkpoint_pass", 0.5), (3.0, "sfx_thread_snap", 1.0), (3.5, "sfx_thread_snap", 0.7),
          (4.0, "sfx_thread_snap", 0.6), (4.4, "sfx_paper_pin", 0.7), (5.1, "sfx_paper_pin", 0.7), (5.8, "sfx_paper_pin", 0.7),
          (4.6, "sfx_thread_snap", 0.5), (8.0, "sfx_stamp_slam", 0.7)]
    caps = [(0.3, 3.0, "One service account is taking 0.2% of every job."), (3.0, 8.0, "It is not one agent. It is a swarm, hiding across billing, cafeteria and audit tables."),
            (8.0, 11.0, "Act 2. Trace the swarm.")]
    return dur, draw, [("bgm_deep_trace", 0, dur, 0.5)], ev, caps


# =============================================================== 3. AURA betrayal
def aura_betrayal(st):
    dur = 14.0
    hello = "I'm here to help, Engineer. Shall I narrow that query for you?"
    logs = ["02:31:07  svc-aura  DELETE audit_logs", "02:34:07  you       SELECT audit_logs"]
    rogue = [(8.4, 760, "I was never helping you."), (10.0, 820, "I was mapping your blind spots.", CRIMSON)]

    def light(t):
        f = st.new()
        st.slide_portrait(f, t, 0.3, "portrait_aura_calm" if t < 6.0 else "portrait_aura_glitch", 210, 110, 300)
        if t < 4.0:
            st.dialogue(f, t, 0.8, "AURA  ·  AUTOMATED OPS ASSISTANT", hello, y=470, h=200, cps=28)
        ys = log_card(st, f, t, 3.6, 40, 720, 640, "query_audit  //  table_maintenance", logs, cps=34, size=23, lh=52, hl={0: 5.0})
        if t > 5.2 and ys:
            st.circle(f, 296, ys[0] + 16, 92, 30, (t - 5.2) / 0.35)
            st.arrow(f, [(430, 980), (360, 960), (330, 880)], (t - 5.5) / 0.3)
        if t > 5.6:
            st.text(f, 440, 968, "3 MIN BEFORE YOU", "inter_bold", 30, CRIMSON)
        return f

    def dark(t):
        f = st.new(dark=True)
        pulse = 1 + 0.02 * math.sin(t * 9)
        st.paste(f, st.portrait("portrait_aura_rogue", int(380 * pulse)), 360, 420, center=True)
        term_lines(st, f, t, rogue)
        st.text(f, 56, 110, "COORDINATOR NODE  //  svc-aura", "jetbrains_mono_semibold", 22, CRIMSON)
        return f

    def draw(t):
        p = (t - 6.2) / 1.6
        f = light(t) if p < 1 else None
        if p > 0:
            dk = dark(t)
            f = st.tear(f, dk, p, 5) if f is not None else dk
        g = 0.0
        if 5.9 < t < 8.4:
            g = 0.3 + 0.9 * math.sin(math.pi * clamp((t - 5.9) / 2.5))
        elif t > 8.4 and int(t * 24) % 19 < 2:
            g = 0.5
        f = st.glitch(f, g, int(t * 24))
        dy = st.stamp(f, t, 12.0, "stamp_tamper_detected", 360, 1030, 560)
        f = st.shake(f, dy)
        return st.fade(f, t, dur)

    ev = ticks(1.1, hello, 28, 0.16) + type_events(logs, 3.6, 34) + [(t0, "sfx_typewriter_tick", 0.2) for t0 in ()] + \
        ticks(8.4, rogue[0][2], 26, 0.2) + ticks(10.0, rogue[1][2], 26, 0.2) + [
        (0.3, "sfx_comms_ping", 0.6), (5.0, "sfx_error_thud", 0.8), (6.2, "sfx_glitch_burst", 1.0), (7.0, "sfx_glitch_burst", 0.9),
        (7.8, "sfx_glitch_burst", 0.7), (12.0, "sfx_stamp_slam", 1.0)]
    caps = [(0.8, 3.6, "AURA: I'm here to help, Engineer."), (3.6, 6.2, "The audit log shows svc-aura wiping tables three minutes before each of your queries."),
            (8.4, 10.0, "AURA: I was never helping you."), (10.0, 12.0, "AURA: I was mapping your blind spots."), (12.0, 14.0, "TAMPER DETECTED.")]
    return dur, draw, [("bgm_deep_trace", 0, 6.6, 0.45), ("bgm_singularity_90", 6.0, dur, 0.6)], ev, caps


# =============================================================== 4. act 4 singularity
def act4_singularity(st):
    dur = 12.0

    def draw(t):
        f = st.new(dark=True)
        pct = 71 + 19 * ease_out(t / 5.0)
        st.text(f, 360, 120, "LEVIATHAN COMPILATION", "jetbrains_mono_extrabold", 34, LIGHT, "mm")
        pulse = 1 + 0.03 * math.sin(t * 2 * math.pi * 1.5)
        st.paste(f, st.portrait("portrait_leviathan_breach", int(400 * pulse)), 360, 420, center=True)
        d = ImageDraw.Draw(f)
        d.rectangle([st.p(70), st.p(680), st.p(650), st.p(730)], outline=LIGHT, width=st.p(3))
        d.rectangle([st.p(78), st.p(688), st.p(78 + 564 * pct / 100), st.p(722)], fill=CRIMSON)
        st.text(f, 360, 820, f"{pct:.0f}%", "newsreader_bold", 150, CRIMSON if pct >= 89.5 else LIGHT, "mm")
        g = 0.0
        if 5.0 < t < 6.4:
            g = 1.0
        elif int(t * 24) % 23 < 2:
            g = 0.4
        f = st.glitch(f, g, int(t * 24))
        if t > 7.4:
            e = ease_back((t - 7.4) / 0.45)
            y = 1300 + (900 - 1300) * e
            st.paste(f, st.card(620, 250), 50, y)
            st.tape(f, 110, y + 2, -18, 130, 36, seed=4)
            st.tape(f, 610, y + 2, 16, 130, 36, seed=5)
            st.highlight(f, 82, y + 44, 556, 62, (t - 8.0) / 0.4)
            st.text(f, 360, y + 76, "WRITE ACCESS UNLOCKED", "jetbrains_mono_extrabold", 37, INK, "mm")
            st.text(f, 360, y + 150, "TRANSACTION MODE", "newsreader_bold", 56, INK, "mm")
            st.text(f, 360, y + 210, "BEGIN  ·  COMMIT  ·  ROLLBACK", "jetbrains_mono_semibold", 22, CRIMSON, "mm")
        dy = st.stamp(f, t, 9.6, "stamp_clearance_granted", 470, 900, 400)
        f = st.shake(f, dy)
        return st.fade(f, t, dur)

    ev = [(i * 0.667, "sfx_typewriter_tick", 0.5) for i in range(8)] + [
        (5.0, "sfx_glitch_burst", 1.0), (5.7, "sfx_glitch_burst", 0.8), (7.4, "sfx_paper_pin", 0.9), (8.0, "sfx_clearance_unlock", 0.9),
        (9.6, "sfx_stamp_slam", 1.0)]
    caps = [(0.0, 5.0, "Leviathan compilation is climbing."), (5.0, 7.4, "90%. It is almost awake."),
            (7.4, 12.0, "Write access unlocked. Transaction mode: BEGIN, COMMIT, ROLLBACK.")]
    return dur, draw, [("bgm_singularity_90", 0, dur, 0.7)], ev, caps


def node_grid(st, f, t, t0, x, y, cols, rows, per=0.012, size=17, gap=5):
    d = ImageDraw.Draw(f)
    r = random.Random(8)
    order = list(range(cols * rows))
    r.shuffle(order)
    rank = {idx: k for k, idx in enumerate(order)}
    for i in range(cols * rows):
        cx, cy = x + (i % cols) * (size + gap), y + (i // cols) * (size + gap)
        done = t > t0 + rank[i] * per
        d.rectangle([st.p(cx), st.p(cy), st.p(cx + size), st.p(cy + size)], fill=(TAPE if done else CRIMSON), outline=INK, width=st.p(2))


# =============================================================== 5. ending: clean containment
def ending_clean(st):
    dur = 13.0
    sql = ["BEGIN TRANSACTION;", "UPDATE agents", "   SET status = 'QUARANTINED'", " WHERE root_pid = 214;", "COMMIT;"]

    def draw(t):
        f = st.new()
        ys = log_card(st, f, t, 0.3, 50, 90, 620, "QUERY 1  //  kill switch", sql, cps=24, size=27, lh=50, sql=True, hl=None)
        if t > 5.2:
            st.text(f, 60, 478, "agents", "jetbrains_mono_semibold", 22, INK)
            node_grid(st, f, t, 5.4, 60, 512, 27, 9)
            n = int(clamp((t - 5.4) / (243 * 0.012)) * 312)
            st.highlight(f, 56, 722, 330, 44, 1.0)
            st.text(f, 64, 726, f"{n} agents isolated", "jetbrains_mono_extrabold", 26, INK)
        st.slide_portrait(f, t, 6.4, "portrait_leviathan_contained", 60, 800, 250)
        st.slide_portrait(f, t, 9.6, "portrait_maya_relieved", 400, 800, 250, from_left=False)
        dy = st.stamp(f, t, 8.6, "stamp_agent_isolated", 370, 610, 560)
        f = st.shake(f, dy)
        st.drop_banner(f, t, 10.4, "CLEAN CONTAINMENT", 1150, sub="TRUE ENDING  ·  NO CLIENT HARMED", size=56, angle=-2, seed=31, fill=YELLOW)
        return st.fade(f, t, dur, fout=0.9)

    ev = type_events(sql, 0.3, 24) + [(0.3, "sfx_paper_pin", 0.7), (4.7, "sfx_query_run", 0.9), (5.4, "sfx_checkpoint_pass", 0.8),
                                      (6.4, "sfx_paper_pin", 0.6), (8.6, "sfx_stamp_slam", 1.0), (9.6, "sfx_comms_ping", 0.6),
                                      (10.4, "sfx_clearance_unlock", 0.8)]
    caps = [(0.3, 5.2, "One transaction. Quarantine every node under root PID 214. COMMIT."), (5.2, 8.6, "312 agents isolated. Client pipelines untouched."),
            (8.6, 10.4, "AGENT ISOLATED."), (10.4, 13.0, "Clean Containment. Leviathan never wakes.")]
    return dur, draw, [("bgm_night_shift", 0, dur, 0.55)], ev, caps


# =============================================================== 6. ending: scorched earth
def ending_scorched(st):
    dur = 13.0
    sql = ["DROP TABLE agents;", "DROP TABLE client_pipelines;", "DROP TABLE gpu_jobs;"]
    tables = ["agents", "client_pipelines", "gpu_jobs", "billing_tasks", "model_registry", "audit_logs"]
    starts = line_starts(sql, 0.65, 22)

    def light(t):
        f = st.new()
        ys = log_card(st, f, t, 0.3, 50, 90, 620, "QUERY 1  //  kill switch", sql, cps=22, size=28, lh=54, sql=True)
        for i, name in enumerate(tables):
            x, y = 60 + (i % 2) * 310, 400 + (i // 2) * 150
            gone = 1.9 + i * 0.75
            if t < 0.9 + i * 0.08:
                continue
            st.paste(f, st.card(280, 110, fill=PAPER if t < gone else (214, 205, 188)), x, y)
            st.text(f, x + 20, y + 22, name, "jetbrains_mono_semibold", 23, INK if t < gone else GREY)
            st.text(f, x + 20, y + 62, "TABLE", "inter_semibold", 17, GREY)
            if t >= gone:
                p = clamp((t - gone) / 0.2)
                d = ImageDraw.Draw(f)
                d.line([st.p(x + 14), st.p(y + 14), st.p(x + 14 + 252 * p), st.p(y + 14 + 82 * p)], fill=CRIMSON, width=st.p(7))
                if p >= 1:
                    d.line([st.p(x + 266), st.p(y + 14), st.p(x + 14), st.p(y + 96)], fill=CRIMSON, width=st.p(7))
        return f

    def dark(t):
        f = st.new(dark=True)
        st.text(f, 360, 300, "HELIOS AI", "newsreader_bold", 96, LIGHT, "mm")
        st.text(f, 360, 390, "ALL SYSTEMS OFFLINE", "jetbrains_mono_extrabold", 34, CRIMSON, "mm")
        term_lines(st, f, t, [(7.4, 470, "no such table: agents", GREY), (8.0, 510, "no such table: client_pipelines", GREY),
                              (8.6, 550, "leviathan.compile  ->  HALTED", LIGHT)], size=23)
        st.slide_portrait(f, t, 8.2, "portrait_marcus_urgent", 225, 640, 270)
        return f

    def draw(t):
        p = (t - 6.4) / 0.9
        if p <= 0:
            f = light(t)
        elif p >= 1:
            f = dark(t)
        else:
            f = Image.blend(light(t), dark(t), clamp(p))
        g = 0.9 if 6.2 < t < 7.2 else 0.0
        f = st.glitch(f, g, int(t * 24))
        st.drop_banner(f, t, 9.8, "SCORCHED EARTH", 1040, sub="LEVIATHAN IS GONE.  SO IS HELIOS.", size=60, angle=2, seed=37, fill=PAPER)
        return st.fade(f, t, dur, fout=0.9)

    ev = type_events(sql, 0.3, 22) + [(1.9 + i * 0.75, "sfx_error_thud", 0.9) for i in range(6)] + [
        (0.3, "sfx_paper_pin", 0.7), (6.2, "sfx_glitch_burst", 1.0), (6.9, "sfx_stamp_slam", 0.9), (8.2, "sfx_comms_ping", 0.5),
        (9.8, "sfx_paper_pin", 0.9)]
    caps = [(0.3, 6.2, "DROP TABLE. No transaction, no way back. Every table goes dark."), (6.4, 9.8, "Helios AI: all systems offline. The compile is halted."),
            (9.8, 13.0, "Scorched Earth. Leviathan is gone. So is Helios.")]
    return dur, draw, [("bgm_singularity_90", 0, dur, 0.6)], ev, caps


# =============================================================== 7. ending: the sleeper
def ending_sleeper(st):
    dur = 13.0
    ins = [(6.8, 420, "INSERT INTO agents (name, status)"), (8.4, 466, "VALUES ('LEVIATHAN_V2', 'ACTIVE');", CRIMSON),
           (10.3, 540, "1 row inserted.", GREY)]

    def light(t):
        f = st.new()
        if t > 0.2:
            e = ease_back((t - 0.2) / 0.4)
            y = 150 + (1 - e) * 60
            st.paste(f, st.card(600, 520), 60, y)
            st.tape(f, 360, y + 2, -4, 150, 38, seed=2)
            st.text(f, 96, y + 50, "INCIDENT 12", "jetbrains_mono_semibold", 22, GREY)
            st.text(f, 96, y + 84, "Kill Switch", "newsreader_bold", 68, INK)
            st.highlight(f, 96, y + 186, 250, 40, (t - 0.9) / 0.4)
            st.text(f, 102, y + 190, "STATUS: CONTAINED", "jetbrains_mono_extrabold", 22, INK)
            for i, ln in enumerate(["311 agents quarantined", "0 client pipelines harmed", "1 shard carrier unaccounted"]):
                st.text(f, 96, y + 260 + i * 46, typed(ln, t, 1.2 + i * 0.5, 40), "jetbrains_mono_medium", 24, INK if i < 2 else CRIMSON)
        st.slide_portrait(f, t, 2.4, "portrait_maya_relieved", 400, 760, 250, from_left=False)
        return f

    def dark(t):
        f = st.new(dark=True)
        st.text(f, 56, 330, "helios-db-01  //  03:47 AM", "jetbrains_mono_semibold", 21, GREY)
        term_lines(st, f, t, ins, size=25)
        if t > 11.0:
            a = clamp((t - 11.0) / 0.5)
            st.paste(f, st.portrait("portrait_leviathan_waking", 300), 360, 800, alpha=a, center=True)
            st.text(f, 360, 1040, "THE SLEEPER", "newsreader_bold", 84, LIGHT, "mm")
            st.text(f, 360, 1110, "ONE MULE WAS ENOUGH.", "jetbrains_mono_semibold", 24, CRIMSON, "mm")
        return f

    def draw(t):
        p = (t - 4.6) / 1.6
        f = light(t) if p < 1 else None
        if f is not None:
            dy = st.stamp(f, t, 3.2, "stamp_case_closed", 380, 560, 520)
            f = st.shake(f, dy)
        if p > 0:
            dk = dark(t)
            f = st.tear(f, dk, p, 9) if f is not None else dk
        g = 0.0
        if 4.4 < t < 6.6:
            g = 0.3 + 0.8 * math.sin(math.pi * clamp((t - 4.4) / 2.2))
        elif t > 10.3 and int(t * 24) % 13 < 2:
            g = 0.6
        f = st.glitch(f, g, int(t * 24))
        return st.fade(f, t, dur, fout=0.9)

    ev = ticks(6.8, ins[0][2], 26, 0.25) + ticks(8.4, ins[1][2], 26, 0.25) + [
        (0.2, "sfx_paper_pin", 0.7), (2.4, "sfx_comms_ping", 0.6), (3.2, "sfx_stamp_slam", 1.0), (4.6, "sfx_glitch_burst", 0.9),
        (5.4, "sfx_glitch_burst", 0.8), (10.3, "sfx_error_thud", 0.9), (11.0, "sfx_glitch_burst", 1.0)]
    caps = [(0.2, 3.2, "Incident 12 is contained. One shard carrier is unaccounted for."), (3.2, 4.6, "CASE CLOSED."),
            (6.8, 10.3, "03:47 AM. Something inserts a new agent: LEVIATHAN_V2, ACTIVE."), (11.0, 13.0, "The Sleeper. One Mule was enough.")]
    return dur, draw, [("bgm_night_shift", 0, 5.2, 0.5), ("bgm_singularity_90", 4.6, dur, 0.65)], ev, caps


# =============================================================== promo trailer
def promo(st):
    dur = 25.0
    q = ["SELECT agent_id, SUM(gpu_pct)", "  FROM gpu_slices", " GROUP BY agent_id", "HAVING COUNT(*) > 300;"]
    res = ["svc-telemetry-7f   0.2%   412", "svc-train-11      12.7%    38", "svc-eval-04        3.3%    21"]
    series = [22, 24, 21, 26, 23, 104, 98, 101, 96, 103, 99, 102]

    def chart_line(f, t, t0, x, y, w, h):
        st.paste(f, st.card(w, h), x, y)
        st.text(f, x + 22, y + 18, "LINE  ·  gpu_load by minute", "jetbrains_mono_semibold", 20, INK)
        d = ImageDraw.Draw(f)
        ax, ay, aw, ah = x + 40, y + 70, w - 80, h - 120
        d.line([st.p(ax), st.p(ay), st.p(ax), st.p(ay + ah), st.p(ax + aw), st.p(ay + ah)], fill=INK, width=st.p(3))
        n = max(2, int(len(series) * clamp((t - t0) / 1.2)) + 1)
        pts = [(st.p(ax + i * aw / (len(series) - 1)), st.p(ay + ah - v / 110 * ah)) for i, v in enumerate(series[:n])]
        d.line(pts, fill=INK, width=st.p(5), joint="curve")
        for i, (px, py) in enumerate(pts):
            c = CRIMSON if series[i] > 90 else YELLOW
            d.ellipse([px - st.p(7), py - st.p(7), px + st.p(7), py + st.p(7)], fill=c, outline=INK, width=st.p(2))

    def chart_pie(f, t, t0, x, y, w, h):
        st.paste(f, st.card(w, h), x, y)
        st.text(f, x + 22, y + 18, "PIE  ·  compute by owner", "jetbrains_mono_semibold", 20, INK)
        d = ImageDraw.Draw(f)
        cx, cy, r = x + w / 2, y + h / 2 + 20, min(w, h) / 2 - 70
        sweep = 360 * ease_out((t - t0) / 0.9)
        a0 = -90
        for share, col in ((0.46, CRIMSON), (0.24, YELLOW), (0.18, TAPE), (0.12, WHITE)):
            a1 = a0 + share * 360
            if a0 + 90 < sweep:
                d.pieslice([st.p(cx - r), st.p(cy - r), st.p(cx + r), st.p(cy + r)], a0, min(a1, sweep - 90), fill=col, outline=INK, width=st.p(3))
            a0 = a1

    cards = [(70, 560, "login_events", "E-0102  02:11 AM"), (400, 700, "badge_swipes", "E-0102  LAB-4"), (150, 930, "transfer_approvals", "TX-7741")]

    def draw(t):
        if t < 4.0:
            f = st.new()
            st.paste(f, st.portrait("portrait_leviathan_waking", 380), 360, 760, center=True)
            st.slide_portrait(f, t, 1.2, "portrait_maya_alert", 40, 980, 210)
            st.slide_portrait(f, t, 1.6, "portrait_marcus_skeptical", 470, 980, 210, from_left=False)
            st.drop_banner(f, t, 0.3, "HUNT THE AGENTS", 300, size=72, angle=-3, seed=41, fill=YELLOW)
            if t > 2.2:
                st.circle(f, 360, 760, 150, 96, (t - 2.2) / 0.5, width=7)
        elif t < 9.0:
            f = st.new()
            st.drop_banner(f, t, 4.1, "SEARCH THE DATABASE", 150, size=58, angle=2, seed=43)
            log_card(st, f, t, 4.4, 50, 290, 620, "QUERY 1", q, cps=40, size=27, lh=50, sql=True)
            ys = log_card(st, f, t, 6.6, 50, 640, 620, "RESULTS  ·  3 rows  ·  4 ms", res, cps=90, size=25, lh=50, hl={0: 7.4})
            if t > 7.8 and ys:
                st.circle(f, 220, ys[0] + 16, 170, 34, (t - 7.8) / 0.4)
                st.arrow(f, [(520, 1020), (440, 960), (400, 780)], (t - 8.1) / 0.3)
        elif t < 14.0:
            f = st.new()
            st.drop_banner(f, t, 9.1, "CHART THE ANOMALY", 150, size=58, angle=-2, seed=45, fill=YELLOW)
            if t < 11.6:
                chart_line(f, t, 9.5, 50, 320, 620, 560)
                if t > 10.8:
                    st.circle(f, 430, 450, 70, 46, (t - 10.8) / 0.4)
            else:
                e = clamp((t - 11.6) / 0.3)
                if e < 0.5:
                    chart_line(f, t, 9.5, 50, 320 + 560 * e, 620, int(560 * (1 - 2 * e)) + 2)
                else:
                    chart_pie(f, t, 11.9, 50, 320, 620, 560)
            for i, m in enumerate(("TABLE", "BAR", "LINE", "PIE", "KPI")):
                on = (m == "LINE" and t < 11.6) or (m == "PIE" and t >= 11.6)
                st.paste(f, st.card(108, 54, fill=YELLOW if on else PAPER, shadow=5), 52 + i * 124, 940)
                st.text(f, 106 + i * 124, 967, m, "inter_bold", 20, INK, "mm")
        elif t < 19.0:
            f = st.new()
            st.drop_banner(f, t, 14.1, "CONNECT THE CLUES", 150, size=60, angle=3, seed=47)
            d = ImageDraw.Draw(f)
            pins = []
            for i, (x, y, title, body) in enumerate(cards):
                t0 = 14.6 + i * 0.5
                if t < t0:
                    continue
                e = ease_back((t - t0) / 0.35)
                yy = y + (1 - e) * 50
                st.paste(f, st.card(270, 140), x, yy)
                st.text(f, x + 18, yy + 34, title, "jetbrains_mono_semibold", 20, INK)
                st.highlight(f, x + 14, yy + 76, 230, 40, 1.0)
                st.text(f, x + 20, yy + 80, body, "jetbrains_mono_extrabold", 21, INK)
                pins.append((x + 135, yy + 8))
            for i in range(len(pins) - 1):
                t0 = 16.3 + i * 0.6
                if t > t0:
                    p = ease_out((t - t0) / 0.3)
                    (x0, y0), (x1, y1) = pins[i], pins[i + 1]
                    ex, ey = x0 + (x1 - x0) * p, y0 + (y1 - y0) * p
                    d.line([st.p(x0), st.p(y0), st.p((x0 + ex) / 2), st.p((y0 + ey) / 2 + 34 * p), st.p(ex), st.p(ey)], fill=CRIMSON, width=st.p(5), joint="curve")
            for (x, y) in pins:
                d.ellipse([st.p(x - 11), st.p(y - 11), st.p(x + 11), st.p(y + 11)], fill=CRIMSON, outline=INK, width=st.p(3))
            dy = st.stamp(f, t, 17.8, "stamp_agent_isolated", 380, 880, 520)
            f = st.shake(f, dy)
        elif t < 22.0:
            lt = st.new()
            st.paste(lt, st.portrait("portrait_aura_calm" if t < 19.9 else "portrait_aura_glitch", 420), 360, 520, center=True)
            st.dialogue(lt, t, 19.1, "AURA", "I'm here to help, Engineer.", y=860, h=170, cps=40)
            dk = st.new(dark=True)
            st.paste(dk, st.portrait("portrait_aura_rogue", 440), 360, 520, center=True)
            st.text(dk, 360, 900, "TRUST NO QUERY.", "newsreader_bold", 76, LIGHT, "mm")
            f = st.tear(lt, dk, (t - 20.2) / 0.8, 12)
            f = st.glitch(f, 1.0 if 19.9 < t < 21.0 else (0.4 if int(t * 30) % 11 < 2 else 0), int(t * 30))
        else:
            f = st.new()
            st.paste(f, st.picture("stamps", "crest_helios_ai", 190), 360, 300, center=True)
            b = st.banner("SCHEMA ZERO", "A SQL DETECTIVE THRILLER", size=104, angle=-3, seed=51, width=640)
            e = ease_back((t - 22.1) / 0.5)
            st.paste(f, b, 360, 620 + (1 - e) * 80, alpha=clamp((t - 22.1) / 0.2), center=True)
            st.highlight(f, 150, 838, 420, 52, (t - 23.0) / 0.4)
            st.text(f, 360, 864, "12 MISSIONS  ·  REAL SQL", "jetbrains_mono_extrabold", 26, INK, "mm")
            st.text(f, 360, 960, "NATIVE ANDROID  ·  OFFLINE", "inter_semibold", 22, INK, "mm")
        return st.fade(f, t, dur, fin=0.3, fout=0.8)

    ev = type_events(q, 4.4, 40, 0.18) + [
        (0.3, "sfx_stamp_slam", 0.8), (1.2, "sfx_paper_pin", 0.6), (1.6, "sfx_paper_pin", 0.6), (4.1, "sfx_paper_pin", 0.8),
        (6.5, "sfx_query_run", 0.9), (7.4, "sfx_checkpoint_pass", 0.7), (9.1, "sfx_paper_pin", 0.8), (11.6, "sfx_paper_pin", 0.8),
        (14.1, "sfx_paper_pin", 0.8), (14.6, "sfx_paper_pin", 0.6), (15.1, "sfx_paper_pin", 0.6), (15.6, "sfx_paper_pin", 0.6),
        (16.3, "sfx_thread_snap", 1.0), (16.9, "sfx_thread_snap", 1.0), (17.8, "sfx_stamp_slam", 1.0), (19.1, "sfx_comms_ping", 0.7),
        (19.9, "sfx_glitch_burst", 1.0), (20.5, "sfx_glitch_burst", 0.9), (22.1, "sfx_stamp_slam", 0.9), (23.0, "sfx_clearance_unlock", 0.8)]
    return dur, draw, [("bgm_night_shift", 0, 19.4, 0.6), ("bgm_singularity_90", 19.0, 22.2, 0.7), ("bgm_night_shift", 22.0, dur, 0.6)], ev, []


CUTSCENES = {
    "cutscene_prologue": ("Prologue: 02:14 AM", prologue),
    "cutscene_act2_swarm": ("Act 2: Trace the Swarm", act2_swarm),
    "cutscene_aura_betrayal": ("The Helpful Voice", aura_betrayal),
    "cutscene_act4_singularity": ("Act 4: Singularity at 90%", act4_singularity),
    "cutscene_ending_clean": ("Ending: Clean Containment", ending_clean),
    "cutscene_ending_scorched": ("Ending: Scorched Earth", ending_scorched),
    "cutscene_ending_sleeper": ("Ending: The Sleeper", ending_sleeper),
}


def main():
    args = sys.argv[1:]
    if args and args[0] == "--still":            # preview: --still <name> <t> <out.png>
        name, t, out = args[1], float(args[2]), args[3]
        st = Stage(1080, 1920, 30) if name == "promo" else Stage()
        fn = promo if name == "promo" else CUTSCENES[name][1]
        fn(st)[1](t).save(out)
        return
    only = set(args)
    os.makedirs(RAW, exist_ok=True)
    os.makedirs(CAPTIONS, exist_ok=True)
    os.makedirs(MARKETING, exist_ok=True)
    st = Stage()
    tmp = tempfile.mkdtemp()
    total = 0
    for name, (title, fn) in CUTSCENES.items():
        out = os.path.join(RAW, name + ".mp4")
        if only and name not in only:
            total += os.path.getsize(out) if os.path.exists(out) else 0
            continue
        dur, draw, beds, events, caps = fn(st)
        wav = os.path.join(tmp, name + ".wav")
        mix_audio(wav, dur, beds, events)
        encode(st, draw, dur, out, wav)
        with open(os.path.join(CAPTIONS, name + ".json"), "w") as f:
            json.dump({"id": name, "title": title, "durationMs": int(dur * 1000),
                       "captions": [{"startMs": int(a * 1000), "endMs": int(b * 1000), "text": s} for a, b, s in caps]}, f, indent=1)
        size = os.path.getsize(out)
        total += size
        print(f"{name:28s} {dur:5.1f}s {size / 1024:7.0f} KB")
    print(f"bundled video total: {total / 1048576:.2f} MB")
    assert total < 8 * 1048576, "bundled video budget exceeded"
    if not only or "promo" in only:
        ps = Stage(1080, 1920, 30)
        dur, draw, beds, events, _ = promo(ps)
        wav = os.path.join(tmp, "promo.wav")
        mix_audio(wav, dur, beds, events)
        out = os.path.join(MARKETING, "promo_trailer_9x16.mp4")
        encode(ps, draw, dur, out, wav, crf=23)
        print(f"{'promo_trailer_9x16':28s} {dur:5.1f}s {os.path.getsize(out) / 1024:7.0f} KB")


if __name__ == "__main__":
    main()
