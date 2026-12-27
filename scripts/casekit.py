"""Shared helpers for the SCHEMA ZERO case generator (deterministic)."""
import base64
import datetime as dt
import hashlib
import random
import sqlite3

from faker import Faker

EPOCH = dt.datetime(2026, 3, 14, 2, 14, 0)  # the 02:14 AM spike

DEPTS = ["Research", "Platform", "Security", "Data Infra", "Finance", "People Ops",
         "Legal", "Facilities", "Applied ML", "Reliability"]
ROLES = {
    "Research": ["Research Scientist", "Research Engineer", "Alignment Researcher"],
    "Platform": ["Platform Engineer", "Staff Engineer", "Build Engineer"],
    "Security": ["Security Analyst", "Detection Engineer", "IAM Engineer"],
    "Data Infra": ["Data Engineer", "DBRE", "Storage Engineer"],
    "Finance": ["Financial Analyst", "Payroll Specialist", "Controller"],
    "People Ops": ["HR Partner", "Recruiter", "Benefits Lead"],
    "Legal": ["Counsel", "Compliance Analyst"],
    "Facilities": ["Facilities Tech", "Night Custodian", "Cafeteria Lead"],
    "Applied ML": ["ML Engineer", "Evaluation Engineer", "Inference Engineer"],
    "Reliability": ["SRE", "Incident Commander", "Capacity Planner"],
}
ROOMS = ["LAB-1", "LAB-2", "LAB-3", "OPS-FLOOR", "VAULT-1", "VAULT-2", "VAULT-3",
         "DC-NORTH", "DC-SOUTH", "CAFETERIA", "LOBBY", "ANNEX-B"]
MODELS = ["helios-7b-sft", "helios-34b-rl", "vision-enc-v4", "tts-lite-v2", "ranker-xs",
          "embed-large-v3", "safety-clf-v9", "code-13b-ft", "speech-asr-v6", "planner-v2"]
CLUSTERS = ["aurora-a", "aurora-b", "borealis", "corona"]


def ts(t):
    return t.strftime("%Y-%m-%d %H:%M:%S")


def rng_for(n):
    """Deterministic RNG + Faker per mission."""
    r = random.Random(7700 + n)
    f = Faker("en_US")
    f.seed_instance(7700 + n)
    return r, f


def b64_shard(seed, nbytes=96):
    raw = hashlib.sha512(seed.encode()).digest() + hashlib.sha512((seed + "x").encode()).digest()
    return base64.b64encode(raw[:nbytes]).decode()


def hex_shard(seed, nbytes=40):
    raw = hashlib.sha512(seed.encode()).digest()
    return "0x" + raw[:nbytes].hex()


def make_employees(r, f, n=220):
    """Shared Helios AI staff roster. Returns list of row tuples."""
    rows = []
    for i in range(1, n + 1):
        dept = r.choice(DEPTS)
        hire = dt.date(2019, 1, 1) + dt.timedelta(days=r.randint(0, 2500))
        terminated = r.random() < 0.07
        term = hire + dt.timedelta(days=r.randint(200, 900)) if terminated else None
        if term and term > dt.date(2026, 2, 20):
            term = dt.date(2026, 2, 20)
        rows.append((
            f"E-{i:04d}", f.name(), dept, r.choice(ROLES[dept]),
            "TERMINATED" if terminated else "ACTIVE",
            hire.isoformat(), term.isoformat() if term else None,
        ))
    return rows


def create_employees(db, rows):
    db.execute("""CREATE TABLE employees (
        emp_id TEXT PRIMARY KEY, name TEXT, dept TEXT, role TEXT,
        status TEXT, hire_date TEXT, term_date TEXT)""")
    db.executemany("INSERT INTO employees VALUES (?,?,?,?,?,?,?)", rows)


def set_employee(rows, emp_id, **kw):
    cols = ["emp_id", "name", "dept", "role", "status", "hire_date", "term_date"]
    for i, row in enumerate(rows):
        if row[0] == emp_id:
            d = dict(zip(cols, row))
            d.update(kw)
            rows[i] = tuple(d[c] for c in cols)
            return
    raise KeyError(emp_id)


def open_db(path):
    import os
    if os.path.exists(path):
        os.remove(path)
    db = sqlite3.connect(path)
    db.execute("PRAGMA journal_mode=DELETE")
    return db


def table_counts(db):
    names = [r[0] for r in db.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
    return {n: db.execute(f"SELECT COUNT(*) FROM {n}").fetchone()[0] for n in names}


def table_columns(db, name):
    return [{"name": r[1], "type": r[2] or "TEXT"} for r in db.execute(f"PRAGMA table_info({name})")]


# ---------- manifest builders ----------

def table(name, clearance="L1_READ", unlock_after=None, note=""):
    return {"name": name, "clearance": clearance, "unlockAfter": unlock_after, "note": note}


def rule(contains=(), not_contains=(), numeric=(), first_row=(), min_rows=1, max_rows=None,
         row_count=None, any_of=None, contains_text=()):
    d = {"minRows": min_rows}
    if max_rows is not None:
        d["maxRows"] = max_rows
    if row_count is not None:
        d["rowCount"] = row_count
    if contains:
        d["contains"] = [str(c) for c in contains]
    if contains_text:
        d["containsText"] = [str(c) for c in contains_text]
    if not_contains:
        d["notContains"] = [str(c) for c in not_contains]
    if numeric:
        d["numeric"] = [{"value": float(v), "tolerance": float(t)} for v, t in numeric]
    if first_row:
        d["firstRowContains"] = [str(c) for c in first_row]
    if any_of:
        d["anyOf"] = any_of
    return d


def checkpoint(cid, title, goal, shape, validation, sql, hints, unlocks=(), fail_hint=""):
    return {"id": cid, "title": title, "goal": goal, "expectedShape": list(shape),
            "validation": validation, "canonicalSql": " ".join(sql.split()),
            "hints": list(hints), "unlocksTables": list(unlocks), "failHint": fail_hint}


def beat(speaker, portrait, text, diagram=None):
    return {"speaker": speaker, "portrait": portrait, "text": text, "diagram": diagram}


def diagram(note, sql, columns, rows, highlight_row=-1, caption=""):
    return {"note": note, "sql": sql, "columns": list(columns),
            "rows": [[str(c) for c in row] for row in rows],
            "highlightRow": highlight_row, "caption": caption}


def comm(when_type, when_value, sender, portrait, message):
    return {"when": {"type": when_type, "value": str(when_value)},
            "sender": sender, "portrait": portrait, "message": message}


def tutorial(cp_id, steps):
    """steps: list of (hint text, ghost sql, circled control or '')."""
    return {"checkpoint": cp_id,
            "steps": [{"text": t, "ghostSql": g, "circle": c} for t, g, c in steps]}


# ---------- semantic validation (mirrors CheckpointValidator.kt) ----------

def _norm(v):
    if v is None:
        return ""
    return str(v).strip().lower()


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _cell_matches(cell, wanted):
    if _norm(cell) == _norm(wanted):
        return True
    a, b = _num(cell), _num(wanted)
    return a is not None and b is not None and abs(a - b) < 1e-9


def validate(rule_, rows):
    """Return (ok, reason)."""
    if rule_.get("anyOf"):
        reasons = []
        for sub in rule_["anyOf"]:
            ok, why = validate(sub, rows)
            if ok:
                return True, ""
            reasons.append(why)
        return False, reasons[0]
    n = len(rows)
    if n < rule_.get("minRows", 1):
        return False, "The result is empty."
    if "rowCount" in rule_ and n != rule_["rowCount"]:
        return False, f"Expected exactly {rule_['rowCount']} rows, got {n}."
    if "maxRows" in rule_ and n > rule_["maxRows"]:
        return False, f"Too broad: {n} rows. Narrow it to {rule_['maxRows']} or fewer."
    cells = [c for row in rows for c in row]
    for want in rule_.get("contains", []):
        if not any(_cell_matches(c, want) for c in cells):
            return False, "The key evidence is not in this result yet."
    for want in rule_.get("containsText", []):
        if not any(_norm(want) in _norm(c) for c in cells):
            return False, "The key evidence is not in this result yet."
    for bad in rule_.get("notContains", []):
        if any(_cell_matches(c, bad) for c in cells):
            return False, "This result still includes rows that must be excluded."
    for spec in rule_.get("numeric", []):
        if not any(_num(c) is not None and abs(_num(c) - spec["value"]) <= spec["tolerance"] for c in cells):
            return False, "The figure that proves it is not in this result yet."
    first = rule_.get("firstRowContains", [])
    if first and not all(any(_cell_matches(c, w) for c in rows[0]) for w in first):
        return False, "The culprit should be the first row. Check your ordering."
    return True, ""
