#!/usr/bin/env python3
"""Generate the 12 SCHEMA ZERO incident databases and manifests.

Deterministic: fixed seeds, so the output is byte-stable across runs.
Usage: python3 scripts/generate_cases.py
"""
import json
import os
import shutil
import sqlite3
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from casekit import open_db, table_columns, table_counts, validate  # noqa: E402
from missions_a import MISSIONS_A  # noqa: E402
from missions_b import MISSIONS_B  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app", "src", "main", "assets", "cases")
OPS = {"lt": lambda a, b: a < b, "gt": lambda a, b: a > b, "eq": lambda a, b: a == b}


def check(db, c):
    try:
        v = db.execute(c["sql"]).fetchone()[0]
    except sqlite3.Error:
        return bool(c.get("errorMeans"))
    return OPS[c["op"]](v, c["value"])


def resolve_ending(db, finale):
    for e in finale["endings"]:
        results = [check(db, c) for c in e["when"]]
        hit = any(results) if e["mode"] == "any" else all(results)
        if e["id"] != "scorched" and check(db, finale["incomplete"]):
            return "incomplete"
        if hit:
            return e["id"]
    return "none"


def main():
    os.makedirs(OUT, exist_ok=True)
    total_rows = 0
    for build in MISSIONS_A + MISSIONS_B:
        n = int(build.__name__.split("_")[1])
        name = f"incident_{n:02d}"
        path = os.path.join(OUT, name + ".sqlite")
        db = open_db(path)
        m = build(db)
        db.commit()
        db.execute("VACUUM")
        counts = table_counts(db)
        rows = sum(counts.values())
        assert 2000 <= rows <= 5000, f"{name}: {rows} rows out of range"
        for t in m["tables"]:
            assert t["name"] in counts, f"{name}: manifest table {t['name']} missing"
            t["rows"] = counts[t["name"]]
            t["columns"] = table_columns(db, t["name"])
        m = {"id": name, "database": name + ".sqlite", "totalRows": rows, "writeMode": False,
             "revokedTables": [], "finale": None, **m}
        for cp in m["checkpoints"]:
            cur = db.execute(cp["canonicalSql"])
            got = cur.fetchall()
            ok, why = validate(cp["validation"], got)
            assert ok, f"{name}/{cp['id']} canonical SQL fails validation: {why} ({len(got)} rows)"
            # a lazy SELECT * must never pass
            for t in m["tables"]:
                lazy = db.execute(f"SELECT * FROM {t['name']}").fetchall()
                ok2, _ = validate(cp["validation"], lazy)
                assert not ok2 or len(lazy) < 80, f"{name}/{cp['id']} passes with SELECT * FROM {t['name']}"
        db.close()
        if m["finale"]:
            for ending, sql in m["finale"]["solutions"].items():
                tmp = tempfile.mktemp(suffix=".sqlite")
                shutil.copy(path, tmp)
                d2 = sqlite3.connect(tmp, isolation_level=None)
                d2.executescript(sql)
                got = resolve_ending(d2, m["finale"])
                assert got == ending, f"{name}: solution for {ending} resolved to {got}"
                d2.close()
                os.remove(tmp)
            d2 = sqlite3.connect(path)
            assert resolve_ending(d2, m["finale"]) == "incomplete"
            d2.close()
        with open(os.path.join(OUT, name + ".json"), "w") as fh:
            json.dump(m, fh, indent=1, ensure_ascii=False)
        total_rows += rows
        print(f"{name}  {rows:>5} rows  {os.path.getsize(path) // 1024:>4} KB  "
              f"{len(m['checkpoints'])} checkpoints  {m['title']}")
    print(f"OK: 12 cases, {total_rows} rows, all canonical solutions verified")


if __name__ == "__main__":
    main()
