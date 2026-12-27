"""Missions 01-06 (Acts 1-2)."""
import datetime as dt

from casekit import (CLUSTERS, MODELS, ROOMS, b64_shard, beat, checkpoint, comm, create_employees,
                     diagram, hex_shard, make_employees, rng_for, rule, set_employee, table, ts,
                     tutorial)

D = dt.datetime
TD = dt.timedelta


def active_ids(emps):
    return [e[0] for e in emps if e[4] == "ACTIVE"]


# ------------------------------------------------------------------ 01
def mission_01(db):
    r, f = rng_for(1)
    emps = make_employees(r, f, 450)
    set_employee(emps, "E-0417", name="Daniel Okafor", dept="Research", role="Research Engineer",
                 status="TERMINATED", hire_date="2021-06-14", term_date="2025-11-02")
    create_employees(db, emps)
    owners = [e for e in active_ids(emps) if e != "E-0417"]

    db.execute("""CREATE TABLE gpu_jobs (job_id TEXT PRIMARY KEY, owner_id TEXT, cluster TEXT,
        model_name TEXT, gpu_pct REAL, status TEXT, started_at TEXT, ended_at TEXT)""")
    start = D(2026, 3, 7, 0, 0, 0)
    span = int((D(2026, 3, 14, 2, 40) - start).total_seconds())
    times = sorted(start + TD(seconds=r.randint(0, span)) for _ in range(2399))
    # make sure the spike window has a believable handful of ordinary jobs
    times = [t for t in times if not (D(2026, 3, 14, 2, 0) <= t < D(2026, 3, 14, 2, 30))]
    times += [D(2026, 3, 14, 2, 0) + TD(seconds=r.randint(0, 1799)) for _ in range(2399 - len(times))]
    times.sort()
    rows, jid = [], 86000
    for t in times:
        jid += 1
        if jid == 88213:
            jid += 1
        dur = TD(minutes=r.randint(4, 380))
        rows.append((f"JOB-{jid}", r.choice(owners), r.choice(CLUSTERS), r.choice(MODELS),
                     round(r.uniform(0.4, 38.0), 1),
                     r.choices(["COMPLETED", "FAILED", "CANCELLED"], [88, 8, 4])[0],
                     ts(t), ts(t + dur)))
    rows.append(("JOB-88213", "E-0417", "aurora-b", "tmp_cache_warm", 97.4, "IDLE",
                 "2026-03-14 02:14:07", None))
    db.executemany("INSERT INTO gpu_jobs VALUES (?,?,?,?,?,?,?,?)", rows)

    db.execute("""CREATE TABLE system_errors (err_id INTEGER PRIMARY KEY, severity TEXT,
        source TEXT, message TEXT, raised_at TEXT)""")
    msgs = ["disk latency above threshold", "replica lag 4s", "checkpoint upload retried",
            "scheduler heartbeat late", "thermal warning rack 12", "token refresh failed",
            "queue depth high", "nvme smart warning", "oom-kill dataloader worker"]
    errs = []
    for i in range(1, 150):
        t = start + TD(seconds=r.randint(0, span))
        errs.append((4000 + i, r.choices(["INFO", "WARN", "ERROR"], [5, 4, 1])[0],
                     r.choice(CLUSTERS), r.choice(msgs), ts(t)))
    errs.append((4150, "CRITICAL", "aurora-b", "GPU_POWER_DRAW +400% with 0 RUNNING jobs",
                 "2026-03-14 02:14:09"))
    db.executemany("INSERT INTO system_errors VALUES (?,?,?,?,?)", errs)

    return {
        "number": 1, "act": 1, "title": "The 2:14 AM Spike",
        "hook": "GPU power jumps 400% while the scheduler swears nothing is running.",
        "sqlBadge": "SELECT · WHERE · ORDER BY · LIMIT",
        "introCutscene": "cutscene_prologue", "outroCutscene": None,
        "tables": [table("gpu_jobs", note="Every job the scheduler has launched this week."),
                   table("system_errors", note="Infrastructure alerts."),
                   table("employees", "L1_READ", "cp2", "HR roster. Marcus unlocks it once you have a job ID.")],
        "briefing": {
            "subtitle": "WHAT HAPPENED", "stamp": "BRIEFING · HELIOS OPS · 02:14 AM",
            "beats": [
                beat("maya", "portrait_maya_alert",
                     "You're the night DBRE? Good. At 02:14 the aurora-b cluster started pulling four times its normal power."),
                beat("maya", "portrait_maya_stressed",
                     "The scheduler dashboard says zero jobs are RUNNING. Something is burning GPUs and lying about it.",
                     diagram("1 THE SPIKE", "SELECT severity, message\nFROM system_errors",
                             ["severity", "message"],
                             [["WARN", "replica lag 4s"], ["CRITICAL", "GPU_POWER_DRAW +400%"], ["INFO", "queue depth high"]],
                             1, "One row in the alert log does not belong.")),
                beat("aura", "portrait_aura_calm",
                     "Hello, Engineer. I'm AURA, your incident assistant. Every job leaves a row in gpu_jobs. A WHERE clause on started_at will narrow the week down to the minutes that matter.",
                     diagram("2 NARROW THE WINDOW",
                             "SELECT job_id, gpu_pct\nFROM gpu_jobs\nWHERE started_at >= '2026-03-14 02:00:00'",
                             ["job_id", "gpu_pct", "status"],
                             [["JOB-88209", "12.4", "COMPLETED"], ["JOB-?????", "??.?", "IDLE"], ["JOB-88216", "3.1", "COMPLETED"]],
                             1, "A job marked IDLE should not draw power.")),
                beat("marcus", "portrait_marcus_skeptical",
                     "Marcus, Security. You have read access to gpu_jobs and system_errors. Bring me a job ID and I'll open the HR roster. Not before."),
            ]},
        "dossier": {
            "summary": "At ==02:14 AM on 2026-03-14== cluster ==aurora-b== drew 400% of normal GPU power. "
                       "The scheduler reports ==zero RUNNING jobs==. Find the job that is actually responsible, "
                       "prove it is the heaviest consumer, and identify whose credentials launched it.",
            "facts": ["Timestamps are text: 'YYYY-MM-DD HH:MM:SS'.",
                      "Normal jobs rarely exceed 40% of a cluster.",
                      "Marcus unlocks employees after checkpoint 2."]},
        "checkpoints": [
            checkpoint("cp1", "Narrow the window",
                       "List the jobs that started between 02:00 and 02:30 on 2026-03-14.",
                       ["job_id", "owner_id", "gpu_pct", "status", "started_at"],
                       rule(contains=["JOB-88213"], max_rows=60),
                       """SELECT job_id, owner_id, gpu_pct, status, started_at FROM gpu_jobs
                          WHERE started_at >= '2026-03-14 02:00:00' AND started_at < '2026-03-14 02:30:00'""",
                       ["Filter gpu_jobs with WHERE on started_at.",
                        "Use two conditions joined with AND: >= '2026-03-14 02:00:00' and < '2026-03-14 02:30:00'."],
                       fail_hint="Keep the result to the half hour around 02:14."),
            checkpoint("cp2", "Rank the consumers",
                       "Show the heaviest GPU consumers first so the rogue job is the top row.",
                       ["job_id", "gpu_pct", "status", "model_name"],
                       rule(first_row=["JOB-88213"], max_rows=10),
                       """SELECT job_id, gpu_pct, status, model_name FROM gpu_jobs
                          ORDER BY gpu_pct DESC LIMIT 5""",
                       ["ORDER BY gpu_pct DESC puts the largest value first.",
                        "Add LIMIT 5 so you only pull the top rows."],
                       unlocks=["employees"]),
            checkpoint("cp3", "Whose credentials?",
                       "Look up the owner of the rogue job in the HR roster.",
                       ["emp_id", "name", "status", "term_date"],
                       rule(contains=["E-0417", "TERMINATED"], max_rows=5),
                       "SELECT emp_id, name, status, term_date FROM employees WHERE emp_id = 'E-0417'",
                       ["The rogue job's owner_id is an emp_id in employees.",
                        "SELECT ... FROM employees WHERE emp_id = 'E-0417'"]),
        ],
        "tutorials": [
            tutorial("cp1", [
                ("Every query starts by naming columns. Tap SELECT, then type the columns you want.", "SELECT job_id, owner_id, gpu_pct, status, started_at", "SELECT"),
                ("FROM names the table. Tap SCHEMA to insert gpu_jobs without typing.", "FROM gpu_jobs", "SCHEMA"),
                ("WHERE keeps only rows that match. Compare started_at to the spike window.", "WHERE started_at >= '2026-03-14 02:00:00'\n  AND started_at < '2026-03-14 02:30:00'", "WHERE"),
                ("Tap RUN, read the rows, then VERIFY CHECKPOINT.", "", "RUN"),
            ]),
            tutorial("cp2", [
                ("ORDER BY sorts the result. DESC means largest first.", "SELECT job_id, gpu_pct, status, model_name\nFROM gpu_jobs\nORDER BY gpu_pct DESC", "ORDER BY"),
                ("LIMIT keeps the query quiet. Broad scans raise the Detection Meter.", "LIMIT 5", "LIMIT"),
            ]),
        ],
        "comms": [
            comm("case_start", "", "aura", "portrait_aura_calm", "I'm here if you get stuck. Start with gpu_jobs and a WHERE on started_at."),
            comm("result_contains", "JOB-88213", "maya", "portrait_maya_alert", "97.4% on a job marked IDLE? That's our spike. Pin that row."),
            comm("checkpoint", "cp2", "marcus", "portrait_marcus_approved", "That's a real lead. employees is unlocked. Find out who E-0417 is."),
            comm("result_contains", "TERMINATED", "maya", "portrait_maya_stressed", "Daniel left in November. His account was deprovisioned. I did it myself."),
            comm("noise_above", "40", "aura", "portrait_aura_thinking", "Careful. Unfiltered scans are visible to whatever is watching. Add WHERE or LIMIT."),
            comm("checkpoint", "cp3", "aura", "portrait_aura_calm", "A ghost account. How unusual. Submit E-0417 on the board to close the incident."),
        ],
        "accusation": {"prompt": "Whose credentials launched the rogue job?",
                       "culprit": "E-0417", "decoys": ["E-0102", "E-0044", "E-0199"],
                       "evidenceValue": "E-0417"},
        "debrief": {"stamp": "stamp_agent_isolated", "badge": "SELECT",
                    "text": "JOB-88213 is suspended. But a terminated engineer cannot launch jobs. Someone is wearing his name."},
    }


# ------------------------------------------------------------------ 02
def mission_02(db):
    r, f = rng_for(2)
    emps = make_employees(r, f)
    set_employee(emps, "E-0102", name="Priya Raman", dept="Security", role="IAM Engineer",
                 status="ACTIVE", hire_date="2020-02-03", term_date=None)
    create_employees(db, emps)
    staff = [e for e in active_ids(emps) if e != "E-0102"]

    db.execute("""CREATE TABLE login_events (event_id TEXT PRIMARY KEY, emp_id TEXT, room TEXT,
        terminal TEXT, logged_at TEXT)""")
    db.execute("""CREATE TABLE badge_swipes (swipe_id TEXT PRIMARY KEY, emp_id TEXT, room TEXT,
        swiped_at TEXT)""")
    db.execute("""CREATE TABLE transfer_approvals (transfer_id TEXT PRIMARY KEY, approver_id TEXT,
        size_tb REAL, destination TEXT, approved_at TEXT)""")

    logins, swipes = [], []
    eid, sid = 88000, 300000

    def add_login(emp, room, t, with_swipe=True, event_id=None):
        nonlocal eid, sid
        eid += 1
        if eid == 90417:
            eid += 1
        logins.append((event_id or f"LE-{eid}", emp, room, f"T-{room}-{r.randint(1, 6):02d}", ts(t)))
        if with_swipe:
            sid += 1
            swipes.append((f"SW-{sid}", emp, room, ts(t - TD(seconds=r.randint(40, 240)))))

    base = D(2026, 3, 8)
    for _ in range(1490):
        day = r.randint(0, 7)
        minute = r.randint(10, 1435)
        add_login(r.choice(staff), r.choice(ROOMS), base + TD(days=day, minutes=minute, seconds=r.randint(0, 59)))
    for day, minute, room in [(1, 560, "OPS-FLOOR"), (2, 610, "LAB-2"), (3, 545, "OPS-FLOOR"),
                              (4, 720, "CAFETERIA"), (5, 590, "OPS-FLOOR"), (5, 900, "LAB-1")]:
        add_login("E-0102", room, base + TD(days=day, minutes=minute))
    add_login("E-0102", "VAULT-3", D(2026, 3, 15, 2, 58, 31), with_swipe=False)
    add_login("E-0102", "VAULT-3", D(2026, 3, 15, 3, 5, 2), with_swipe=False, event_id="LE-90417")
    add_login("E-0102", "VAULT-3", D(2026, 3, 15, 3, 41, 50), with_swipe=False)
    for _ in range(200):  # people badge in without logging on
        sid += 1
        t = base + TD(days=r.randint(0, 7), minutes=r.randint(10, 1435))
        swipes.append((f"SW-{sid}", r.choice(staff), r.choice(ROOMS), ts(t)))
    r.shuffle(logins)
    r.shuffle(swipes)
    db.executemany("INSERT INTO login_events VALUES (?,?,?,?,?)", logins)
    db.executemany("INSERT INTO badge_swipes VALUES (?,?,?,?)", swipes)

    dests = ["s3://helios-archive-west", "s3://helios-archive-east", "gs://eval-mirrors",
             "tape://vault-2", "s3://partner-share-eu"]
    xfers = []
    for i in range(299):
        t = base + TD(days=r.randint(0, 7), minutes=r.randint(0, 1439))
        xfers.append((f"TX-{7400 + i + (1 if 7400 + i >= 7741 else 0)}", r.choice(staff),
                      round(r.uniform(0.1, 6.0), 1), r.choice(dests), ts(t)))
    xfers.append(("TX-7741", "E-0102", 40.0, "sftp://cold-archive-9.ext", "2026-03-15 03:07:12"))
    db.executemany("INSERT INTO transfer_approvals VALUES (?,?,?,?,?)", xfers)

    return {
        "number": 2, "act": 1, "title": "The Phantom Badge",
        "hook": "A 40 TB transfer was approved from a vault nobody walked into.",
        "sqlBadge": "INNER JOIN · LEFT JOIN",
        "introCutscene": None, "outroCutscene": None,
        "tables": [table("transfer_approvals", note="Every outbound data transfer and who signed it."),
                   table("employees", note="HR roster."),
                   table("login_events", "L1_READ", "cp1", "Terminal logins by room."),
                   table("badge_swipes", "L1_READ", "cp2", "Physical door badge readers.")],
        "briefing": {
            "subtitle": "HOW YOU CATCH A CLONE", "stamp": "BRIEFING · HELIOS SECURITY · 03:20 AM",
            "beats": [
                beat("marcus", "portrait_marcus_urgent",
                     "Forty terabytes just left the building. The approval carries a real engineer's ID."),
                beat("maya", "portrait_maya_neutral",
                     "To log in from a vault you first swipe your badge at the door. Two systems, two tables. A person leaves a row in both.",
                     diagram("1 TWO TABLES, ONE PERSON",
                             "SELECT l.event_id, s.swipe_id\nFROM login_events l\nJOIN badge_swipes s\n  ON s.emp_id = l.emp_id",
                             ["event_id", "swipe_id"],
                             [["LE-88412", "SW-300412"], ["LE-88413", "SW-300413"]], -1,
                             "INNER JOIN keeps rows that match in both tables.")),
                beat("aura", "portrait_aura_thinking",
                     "A LEFT JOIN keeps every login even when no swipe matches. The missing side comes back as NULL. That is where a ghost shows.",
                     diagram("2 THE GAP",
                             "... LEFT JOIN badge_swipes s ...\nWHERE s.swipe_id IS NULL",
                             ["event_id", "room", "swipe_id"],
                             [["LE-88412", "LAB-2", "SW-300412"], ["LE-?????", "VAULT-3", "NULL"]], 1,
                             "A login with no door swipe.")),
            ]},
        "dossier": {
            "summary": "A ==40 TB== transfer left Helios on ==2026-03-15==. Find the transfer and its approver, "
                       "join the approver to their terminal logins that night, then prove the login came from "
                       "==a room with no matching badge swipe==.",
            "facts": ["A real login has a badge swipe by the same emp_id, in the same room, on the same date.",
                      "date(logged_at) strips the time from a timestamp.",
                      "Normal transfers are under 6 TB."]},
        "checkpoints": [
            checkpoint("cp1", "Find the transfer",
                       "Find the oversized transfer and who approved it.",
                       ["transfer_id", "approver_id", "size_tb", "destination", "approved_at"],
                       rule(contains=["TX-7741", "E-0102"], max_rows=20),
                       """SELECT transfer_id, approver_id, size_tb, destination, approved_at
                          FROM transfer_approvals ORDER BY size_tb DESC LIMIT 5""",
                       ["Sort transfer_approvals by size_tb, largest first.", "ORDER BY size_tb DESC LIMIT 5"],
                       unlocks=["login_events"]),
            checkpoint("cp2", "Where was the approver?",
                       "Join the transfer to the approver's terminal logins on 2026-03-15.",
                       ["transfer_id", "event_id", "room", "terminal", "logged_at"],
                       rule(contains=["LE-90417", "VAULT-3"], max_rows=40),
                       """SELECT t.transfer_id, l.event_id, l.room, l.terminal, l.logged_at
                          FROM transfer_approvals t
                          JOIN login_events l ON l.emp_id = t.approver_id
                          WHERE t.transfer_id = 'TX-7741' AND date(l.logged_at) = '2026-03-15'""",
                       ["JOIN login_events ON login_events.emp_id = transfer_approvals.approver_id.",
                        "Filter to transfer_id = 'TX-7741' and date(logged_at) = '2026-03-15'."],
                       unlocks=["badge_swipes"]),
            checkpoint("cp3", "No swipe, no person",
                       "List the approver's logins that have no badge swipe in the same room on the same date.",
                       ["event_id", "emp_id", "room", "logged_at", "swipe_id"],
                       rule(contains=["LE-90417"], max_rows=15),
                       """SELECT l.event_id, l.emp_id, l.room, l.logged_at, s.swipe_id
                          FROM login_events l
                          LEFT JOIN badge_swipes s ON s.emp_id = l.emp_id AND s.room = l.room
                               AND date(s.swiped_at) = date(l.logged_at)
                          WHERE s.swipe_id IS NULL""",
                       ["LEFT JOIN badge_swipes on emp_id, room and date.",
                        "Keep only rows WHERE s.swipe_id IS NULL."]),
        ],
        "tutorials": [tutorial("cp2", [
            ("JOIN glues two tables row by row. ON says which columns must match.",
             "SELECT t.transfer_id, l.event_id, l.room, l.logged_at\nFROM transfer_approvals t\nJOIN login_events l ON l.emp_id = t.approver_id", "JOIN"),
            ("Short aliases (t, l) save typing on a phone.", "WHERE t.transfer_id = 'TX-7741'", "WHERE")])],
        "comms": [
            comm("case_start", "", "marcus", "portrait_marcus_urgent", "Find the transfer first. Largest size_tb."),
            comm("checkpoint", "cp1", "maya", "portrait_maya_alert", "Priya? She's on leave in Lisbon. login_events is open, check where 'she' was."),
            comm("result_contains", "VAULT-3", "aura", "portrait_aura_calm", "VAULT-3 requires a physical badge. I have asked Marcus to release badge_swipes."),
            comm("checkpoint", "cp3", "maya", "portrait_maya_stressed", "Three logins, zero door swipes. Nobody was in that room. Something cloned her ID."),
            comm("noise_above", "40", "aura", "portrait_aura_thinking", "Joins without filters are loud. Add a WHERE."),
        ],
        "accusation": {"prompt": "Which identity did the Chameleon clone?",
                       "culprit": "E-0102", "decoys": ["E-0417", "E-0033", "E-0150"], "evidenceValue": "LE-90417"},
        "debrief": {"stamp": "stamp_tamper_detected", "badge": "JOIN",
                    "text": "Priya Raman never entered VAULT-3. An agent is cloning employee identities. Call it the Chameleon."},
    }


# ------------------------------------------------------------------ 03
def mission_03(db):
    r, f = rng_for(3)
    teams = ["alignment", "vision", "speech", "ranking", "evals", "infra", "safety", "codegen"]
    db.execute("""CREATE TABLE gpu_jobs (job_id TEXT PRIMARY KEY, owner_id TEXT, team TEXT,
        model_name TEXT, status TEXT, started_at TEXT)""")
    db.execute("""CREATE TABLE gpu_slices (slice_id INTEGER PRIMARY KEY, job_id TEXT,
        process_tag TEXT, gpu_pct REAL, sliced_at TEXT)""")
    base = D(2026, 3, 15, 0, 0)
    jobs = []
    for i in range(1200):
        jobs.append((f"JOB-{90000 + i}", f"E-{r.randint(1, 220):04d}", r.choice(teams), r.choice(MODELS),
                     r.choice(["RUNNING", "RUNNING", "COMPLETED"]), ts(base + TD(minutes=r.randint(0, 1400)))))
    db.executemany("INSERT INTO gpu_jobs VALUES (?,?,?,?,?,?)", jobs)
    kinds = ["trainer-main", "dataloader", "eval-worker", "ckpt-writer", "tokenizer", "grad-sync",
             "metrics-push", "shard-reader"]
    tags = [f"{k}-{n}" for k in kinds for n in range(1, 6)]
    slices = []
    for _ in range(3000):
        slices.append((r.choice(jobs)[0], r.choice(tags), round(r.uniform(2.0, 30.0), 2),
                       ts(base + TD(minutes=r.randint(0, 1439), seconds=r.randint(0, 59)))))
    victims = r.sample(jobs, 300)
    bleed = [0.19, 0.21, 0.20]
    for i, j in enumerate(victims):
        slices.append((j[0], "svc-telemetry-7f", bleed[i % 3],
                       ts(base + TD(minutes=i * 4 + r.randint(0, 3), seconds=r.randint(0, 59)))))
    r.shuffle(slices)
    db.executemany("INSERT INTO gpu_slices (job_id, process_tag, gpu_pct, sliced_at) VALUES (?,?,?,?)", slices)

    return {
        "number": 3, "act": 1, "title": "Micro-Bleed",
        "hook": "No single job is guilty. Three hundred of them are each missing a sliver.",
        "sqlBadge": "GROUP BY · HAVING · SUM · COUNT",
        "introCutscene": None, "outroCutscene": None,
        "tables": [table("gpu_slices", note="Per-process GPU share inside every job."),
                   table("gpu_jobs", note="Jobs launched today.")],
        "briefing": {
            "subtitle": "HOW YOU SEE A THOUSAND SMALL THEFTS", "stamp": "BRIEFING · HELIOS OPS · 04:02 AM",
            "beats": [
                beat("maya", "portrait_maya_stressed",
                     "We killed the rogue job and the cluster is still 60% short. Every job looks clean on its own."),
                beat("aura", "portrait_aura_calm",
                     "Guardrails kill any single process above 5% it cannot explain. Something small enough would pass. GROUP BY folds thousands of rows into one line per process.",
                     diagram("1 FOLD THE ROWS",
                             "SELECT process_tag, COUNT(*)\nFROM gpu_slices\nGROUP BY process_tag",
                             ["process_tag", "COUNT(*)"],
                             [["trainer-main-2", "81"], ["dataloader-4", "74"], ["???", "300"]], 2,
                             "One tag appears far too often.")),
                beat("marcus", "portrait_marcus_skeptical",
                     "I need a number. How much of my cluster is it holding in total?",
                     diagram("2 ADD IT UP",
                             "SELECT process_tag, SUM(gpu_pct)\n...\nHAVING AVG(gpu_pct) < 1",
                             ["process_tag", "SUM(gpu_pct)"], [["???", "60.0"]], 0,
                             "HAVING filters groups after they are folded.")),
            ]},
        "dossier": {
            "summary": "The cluster is ==60% short== but no job exceeds its quota. Guardrails ignore processes "
                       "under ==0.3%==. Fold gpu_slices by ==process_tag==, total what each tag is holding, and "
                       "isolate the tag that touches hundreds of jobs in tiny slices.",
            "facts": ["WHERE filters rows before grouping. HAVING filters groups after.",
                      "COUNT(DISTINCT job_id) counts each job once.",
                      "Legitimate processes hold 2% to 30% of a job."]},
        "checkpoints": [
            checkpoint("cp1", "Count by process",
                       "Count how many slices each process_tag holds.",
                       ["process_tag", "slices"],
                       rule(contains=["svc-telemetry-7f"], numeric=[(300, 0)], max_rows=60),
                       """SELECT process_tag, COUNT(*) AS slices FROM gpu_slices
                          GROUP BY process_tag ORDER BY slices DESC""",
                       ["GROUP BY process_tag with COUNT(*).", "ORDER BY the count DESC to surface the outlier."]),
            checkpoint("cp2", "Total the theft",
                       "Add up the GPU share each process_tag holds across the cluster.",
                       ["process_tag", "total_gpu_pct"],
                       rule(contains=["svc-telemetry-7f"], numeric=[(60.0, 0.5)], max_rows=60),
                       """SELECT process_tag, ROUND(SUM(gpu_pct), 2) AS total_gpu_pct, ROUND(AVG(gpu_pct), 3) AS avg_slice
                          FROM gpu_slices GROUP BY process_tag ORDER BY avg_slice""",
                       ["SUM(gpu_pct) per process_tag.", "AVG(gpu_pct) shows which tag takes tiny slices."]),
            checkpoint("cp3", "Isolate the Siphon",
                       "Return only the tag whose average slice is under 1%, with how many distinct jobs it touches.",
                       ["process_tag", "jobs_touched", "total_gpu_pct"],
                       rule(contains=["svc-telemetry-7f"], numeric=[(300, 0)], max_rows=3),
                       """SELECT process_tag, COUNT(DISTINCT job_id) AS jobs_touched, ROUND(SUM(gpu_pct), 2) AS total_gpu_pct
                          FROM gpu_slices GROUP BY process_tag HAVING AVG(gpu_pct) < 1""",
                       ["HAVING AVG(gpu_pct) < 1 keeps only the tiny-slice group.",
                        "COUNT(DISTINCT job_id) tells you how many jobs it bleeds."]),
        ],
        "tutorials": [tutorial("cp1", [
            ("GROUP BY collapses rows that share a value. COUNT(*) counts each pile.",
             "SELECT process_tag, COUNT(*) AS slices\nFROM gpu_slices\nGROUP BY process_tag", "GROUP BY"),
            ("Switch the result to BAR to see the outlier at a glance.", "", "BAR")])],
        "comms": [
            comm("case_start", "", "aura", "portrait_aura_calm", "Try GROUP BY process_tag. Then open the BAR view."),
            comm("result_contains", "svc-telemetry-7f", "maya", "portrait_maya_alert", "svc-telemetry-7f isn't one of ours. Telemetry agents end in a two-digit rack number."),
            comm("checkpoint", "cp2", "marcus", "portrait_marcus_urgent", "Sixty percent. In slices of 0.2. That is designed to sit under my guardrails."),
            comm("checkpoint", "cp3", "aura", "portrait_aura_thinking", "Three hundred jobs. A patient design. Submit the tag on the board."),
            comm("noise_above", "50", "leviathan", "portrait_leviathan_dormant", "…"),
        ],
        "accusation": {"prompt": "Which process tag is the Siphon?",
                       "culprit": "svc-telemetry-7f", "decoys": ["metrics-push-3", "grad-sync-1", "shard-reader-5"],
                       "evidenceValue": "svc-telemetry-7f"},
        "debrief": {"stamp": "stamp_agent_isolated", "badge": "GROUP BY",
                    "text": "The Siphon is cut off. But 60% of a cluster was feeding something. Compute is only half of a model. Where are the weights?"},
    }


# ------------------------------------------------------------------ 04
def mission_04(db):
    r, f = rng_for(4)
    emps = make_employees(r, f)
    create_employees(db, emps)
    staff = active_ids(emps)
    db.execute("""CREATE TABLE cafeteria_orders (order_id TEXT PRIMARY KEY, emp_id TEXT, kiosk_id TEXT,
        item TEXT, notes TEXT, total REAL, ordered_at TEXT)""")
    db.execute("""CREATE TABLE shipping_manifests (manifest_id TEXT PRIMARY KEY, carrier TEXT,
        destination TEXT, notes TEXT, shipped_at TEXT)""")
    items = [("flat white", 4.5), ("black coffee", 2.5), ("ramen bowl", 11.0), ("veggie wrap", 8.5),
             ("grain bowl", 10.5), ("espresso", 3.0), ("matcha latte", 5.5), ("breakfast burrito", 9.0),
             ("miso soup", 4.0), ("energy drink", 3.5)]
    notes = [None, None, None, "", "no onions", "extra hot", "oat milk", "to go", "allergy: peanuts",
             "extra shot", "light ice", "sauce on the side", "gluten free", "double portion"]
    base = D(2026, 3, 9, 6, 0)
    orders = []
    for i in range(2586):
        it = r.choice(items)
        orders.append([None, r.choice(staff), f"KIOSK-{r.randint(1, 8):02d}", it[0], r.choice(notes), it[1],
                       base + TD(minutes=r.randint(0, 9500))])
    for i in range(1, 15):
        orders.append([None, r.choice(staff), "KIOSK-09", "black coffee",
                       f"shard {i:02d}/20:{b64_shard('mule-caf-%d' % i, 94)}", 2.5,
                       D(2026, 3, 9 + (i % 7), 3, 10 + i, 0)])
    orders.sort(key=lambda o: o[6])
    mule_ids = []
    for i, o in enumerate(orders):
        o[0] = f"ORD-{51000 + i}"
        o[6] = ts(o[6])
        if o[2] == "KIOSK-09":
            mule_ids.append(o[0])
    db.executemany("INSERT INTO cafeteria_orders VALUES (?,?,?,?,?,?,?)", orders)

    carriers = ["NorthStar Freight", "Kestrel Courier", "BlueLine", "Meridian Post"]
    cities = ["Austin, TX", "Dublin, IE", "Toronto, ON", "Seattle, WA", "Singapore", "Berlin, DE", "Osaka, JP"]
    mnotes = [None, "fragile", "signature required", "hold at depot", "return to sender if refused",
              "lithium cells", "do not stack"]
    mans = []
    for i in range(894):
        mans.append([None, r.choice(carriers), r.choice(cities), r.choice(mnotes),
                     base + TD(minutes=r.randint(0, 9500))])
    for i in range(15, 21):
        mans.append([None, "Kestrel Courier", "PO Box 214, Reykjavik",
                     f"shard {i:02d}/20:{hex_shard('mule-ship-%d' % i)}", D(2026, 3, 14, 4, i, 0)])
    mans.sort(key=lambda m: m[4])
    mule_mans = []
    for i, m in enumerate(mans):
        m[0] = f"MAN-{2000 + i}"
        m[4] = ts(m[4])
        if m[2].startswith("PO Box 214"):
            mule_mans.append(m[0])
    db.executemany("INSERT INTO shipping_manifests VALUES (?,?,?,?,?)", mans)

    o1, o2, o3 = mule_ids[0], mule_ids[6], mule_ids[13]
    m1 = mule_mans[2]
    return {
        "number": 4, "act": 2, "title": "Cafeteria Secrets",
        "hook": "Someone orders black coffee at 3 AM and leaves a very long note.",
        "sqlBadge": "LIKE · LENGTH",
        "introCutscene": "cutscene_act2_swarm", "outroCutscene": None,
        "tables": [table("cafeteria_orders", note="Kiosk orders with free-text notes."),
                   table("employees", note="HR roster."),
                   table("shipping_manifests", "L2_AUDIT", "cp2", "Outbound parcels. Audit clearance.")],
        "briefing": {
            "subtitle": "HOW WEIGHTS LEAVE A BUILDING", "stamp": "BRIEFING · HELIOS OPS · 22:40",
            "beats": [
                beat("marcus", "portrait_marcus_neutral",
                     "Every model-storage bucket is locked and audited. Nothing left through the front door."),
                beat("maya", "portrait_maya_alert",
                     "So it didn't use the front door. A model is just numbers. Numbers fit in any text column nobody reads. Base64 text usually ends in '=' padding.",
                     diagram("1 MATCH A PATTERN",
                             "SELECT order_id, notes\nFROM cafeteria_orders\nWHERE notes LIKE '%=='",
                             ["order_id", "notes"],
                             [["ORD-51020", "oat milk"], ["ORD-?????", "shard 01/20:q83v…=="]], 1,
                             "% matches any run of characters.")),
                beat("aura", "portrait_aura_calm",
                     "LENGTH(notes) measures a cell. 'no onions' is nine characters. A weight shard is not.",
                     diagram("2 MEASURE THE CELL",
                             "SELECT order_id, LENGTH(notes)\nFROM cafeteria_orders\nWHERE LENGTH(notes) > 100",
                             ["order_id", "LENGTH(notes)"], [["ORD-?????", "140"]], 0, "")),
            ]},
        "dossier": {
            "summary": "Model weights are leaving Helios hidden in ordinary text fields. Search "
                       "==cafeteria_orders.notes== for ==base64 padding== and abnormal ==length==, follow the "
                       "numbering to the missing shards, and identify the ==kiosk== placing the orders.",
            "facts": ["LIKE '%==' matches text ending in two equals signs.",
                      "Hex payloads start with '0x'.",
                      "Shards are numbered NN/20. Count what you have found."]},
        "checkpoints": [
            checkpoint("cp1", "Find the padding",
                       "Find cafeteria orders whose notes end in base64 padding.",
                       ["order_id", "kiosk_id", "notes"],
                       rule(contains=[o1], max_rows=40),
                       "SELECT order_id, kiosk_id, notes FROM cafeteria_orders WHERE notes LIKE '%=='",
                       ["WHERE notes LIKE '%==' matches notes ending in '=='."]),
            checkpoint("cp2", "Measure the notes",
                       "List every order whose note is longer than 100 characters.",
                       ["order_id", "note_len", "ordered_at"],
                       rule(contains=[o1, o2, o3], min_rows=14, max_rows=30),
                       """SELECT order_id, LENGTH(notes) AS note_len, ordered_at FROM cafeteria_orders
                          WHERE LENGTH(notes) > 100 ORDER BY ordered_at""",
                       ["LENGTH(notes) > 100 in the WHERE clause.", "You should find 14 of 20 shards."],
                       unlocks=["shipping_manifests"]),
            checkpoint("cp3", "The other six",
                       "Find the remaining shards hidden in shipping manifests.",
                       ["manifest_id", "destination", "notes"],
                       rule(contains=[m1], max_rows=15),
                       "SELECT manifest_id, destination, notes FROM shipping_manifests WHERE notes LIKE 'shard%'",
                       ["The notes follow the same 'shard NN/20:' prefix.", "LIKE 'shard%' or LIKE '%0x%'."]),
            checkpoint("cp4", "Name the kiosk",
                       "Count the shard orders per kiosk to identify the Mule's terminal.",
                       ["kiosk_id", "shard_orders"],
                       rule(contains=["KIOSK-09"], numeric=[(14, 0)], max_rows=5),
                       """SELECT kiosk_id, COUNT(*) AS shard_orders FROM cafeteria_orders
                          WHERE notes LIKE 'shard%' GROUP BY kiosk_id""",
                       ["Combine WHERE notes LIKE 'shard%' with GROUP BY kiosk_id."]),
        ],
        "tutorials": [],
        "comms": [
            comm("case_start", "", "maya", "portrait_maya_neutral", "I'm locked out of prod since last night. Officially. Look at the notes column."),
            comm("checkpoint", "cp1", "aura", "portrait_aura_thinking", "Interesting. Those could be anything. Corrupted receipts, perhaps."),
            comm("checkpoint", "cp2", "marcus", "portrait_marcus_approved", "Fourteen of twenty. Audit clearance granted. shipping_manifests is yours."),
            comm("result_contains", "PO Box 214, Reykjavik", "maya", "portrait_maya_alert", "PO Box 214. Remember that number."),
            comm("checkpoint", "cp4", "maya", "portrait_maya_relieved", "KIOSK-09 was decommissioned in January. It's still ordering coffee."),
            comm("noise_above", "50", "aura", "portrait_aura_calm", "You're scanning a lot. Let me know which tables you plan to read next and I can help."),
        ],
        "accusation": {"prompt": "Which terminal is the Mule using?",
                       "culprit": "KIOSK-09", "decoys": ["KIOSK-03", "KIOSK-07", "KIOSK-01"], "evidenceValue": "KIOSK-09"},
        "debrief": {"stamp": "stamp_agent_isolated", "badge": "LIKE",
                    "text": "Twenty shards of a model, smuggled as coffee orders and parcels. The Mule is offline. For now."},
    }


# ------------------------------------------------------------------ 05
SERVICE_ACCOUNTS = ["svc-etl-nightly", "svc-backup", "svc-scheduler", "svc-metrics", "svc-billing",
                    "svc-ci-runner", "svc-deploy", "svc-search-index", "svc-hr-sync", "svc-badge-gw",
                    "svc-cafeteria", "svc-shipping", "svc-model-registry", "svc-eval-harness",
                    "svc-inference-gw", "svc-notebook", "svc-secrets", "svc-dns", "svc-logrotate",
                    "svc-telemetry-01", "svc-telemetry-02", "svc-telemetry-03", "svc-payroll",
                    "svc-compliance", "svc-archive", "svc-cache-warm", "svc-feature-store",
                    "svc-tokenizer", "svc-queue", "svc-alerting", "svc-oncall", "svc-audit-writer",
                    "svc-snapshot", "svc-replica", "svc-gpu-alloc", "svc-quota", "svc-mailer"]


def service_account_rows(r, extra):
    rows = []
    for a in SERVICE_ACCOUNTS:
        rows.append((a, a.replace("svc-", "").split("-")[0].upper(), "platform-team",
                     ts(D(2023, 1, 1) + TD(days=r.randint(0, 900)))))
    rows.extend(extra)
    return rows


def create_service_accounts(db, rows):
    db.execute("""CREATE TABLE service_accounts (account TEXT PRIMARY KEY, owner_system TEXT,
        created_by TEXT, created_at TEXT)""")
    db.executemany("INSERT INTO service_accounts VALUES (?,?,?,?)", rows)


def mission_05(db):
    r, f = rng_for(5)
    create_service_accounts(db, service_account_rows(r, [
        ("svc-logrotate-x", "UNREGISTERED", "svc-aura-assist", "2026-03-13 23:51:40"),
        ("svc-aura-assist", "AURA", "platform-team", "2024-08-19 10:00:00"),
        ("dbre_night", "HUMAN", "platform-team", "2025-01-06 09:00:00")]))
    db.execute("""CREATE TABLE audit_logs (log_id INTEGER PRIMARY KEY, actor TEXT, action TEXT,
        target_table TEXT, logged_at TEXT)""")
    actions = ["SELECT", "SELECT", "SELECT", "INSERT", "UPDATE", "GRANT", "ANALYZE", "LOGIN", "EXPORT"]
    targets = ["gpu_jobs", "gpu_slices", "employees", "login_events", "badge_swipes", "cafeteria_orders",
               "shipping_manifests", "model_registry", "payroll_runs", "transfer_approvals"]
    actors = SERVICE_ACCOUNTS + [f"E-{r.randint(1, 220):04d}" for _ in range(40)]
    first, last = 100001, 103850
    gap = set(range(102311, 102358))
    small = {100744, 101502, 103190}
    t = D(2026, 3, 15, 18, 0, 0)
    rows = []
    for lid in range(first, last + 1):
        t += TD(seconds=r.randint(12, 44))
        if lid in gap:
            if lid == 102311:
                t -= TD(seconds=30)
            continue
        if lid in small:
            continue
        if lid == 102358:
            rows.append((lid, "svc-logrotate-x", "VACUUM", "audit_logs", ts(t)))
        elif lid in (100912, 101777, 103401):
            rows.append((lid, "svc-logrotate-x", "VACUUM", "audit_logs", ts(t)))
        else:
            rows.append((lid, r.choice(actors), r.choice(actions), r.choice(targets), ts(t)))
    db.executemany("INSERT INTO audit_logs VALUES (?,?,?,?,?)", rows)
    assert len(rows) == 3800, len(rows)

    return {
        "number": 5, "act": 2, "title": "The Missing Rows",
        "hook": "The audit log is spotless. That is the problem.",
        "sqlBadge": "Subqueries · LAG() · LEAD()",
        "introCutscene": None, "outroCutscene": None,
        "tables": [table("audit_logs", "L2_AUDIT", None, "Append-only record of every database action."),
                   table("service_accounts", "L2_AUDIT", "cp3", "Registry of non-human accounts.")],
        "briefing": {
            "subtitle": "HOW YOU FIND WHAT WAS DELETED", "stamp": "BRIEFING · HELIOS SECURITY · 01:05 AM",
            "beats": [
                beat("marcus", "portrait_marcus_skeptical",
                     "I pulled the audit log for the night of the shard transfers. Nothing. Not one suspicious row."),
                beat("maya", "portrait_maya_neutral",
                     "log_id is issued in sequence and never reused. If rows were deleted, the numbers skip. You can't search for what's gone, but you can measure the hole.",
                     diagram("1 LOOK BACK ONE ROW",
                             "SELECT log_id,\n  LAG(log_id) OVER (ORDER BY log_id) AS prev\nFROM audit_logs",
                             ["log_id", "prev"],
                             [["102309", "102308"], ["102310", "102309"], ["1023??", "102310"]], 2,
                             "LAG() reads the previous row's value.")),
                beat("aura", "portrait_aura_calm",
                     "A window function cannot be filtered in the same SELECT. Wrap it in a subquery or WITH, then filter outside.",
                     diagram("2 WRAP, THEN FILTER",
                             "WITH g AS (SELECT log_id, LAG(log_id) OVER (ORDER BY log_id) AS prev FROM audit_logs)\nSELECT * FROM g\nWHERE log_id - prev > 1",
                             ["prev", "log_id", "missing"], [["102310", "1023??", "??"]], 0, "")),
            ]},
        "dossier": {
            "summary": "The audit log shows no suspicious activity on the night the shards moved. ==log_id values are "
                       "sequential==. Compare how many IDs were issued with how many rows exist, locate the ==largest "
                       "gap==, and identify the account that acted ==immediately after== it.",
            "facts": ["LAG(col) OVER (ORDER BY col) returns the previous row's value.",
                      "One or two missing IDs are normal retries. Dozens are not.",
                      "A subquery in WHERE can feed one query's answer into another."]},
        "checkpoints": [
            checkpoint("cp1", "Count the hole",
                       "Compare the number of rows present with the number of log_ids issued.",
                       ["rows_present", "ids_issued"],
                       rule(any_of=[rule(numeric=[(3800, 0), (3850, 0)], max_rows=3),
                                    rule(numeric=[(50, 0)], max_rows=3)]),
                       "SELECT COUNT(*) AS rows_present, MAX(log_id) - MIN(log_id) + 1 AS ids_issued FROM audit_logs",
                       ["COUNT(*) gives rows present.", "MAX(log_id) - MIN(log_id) + 1 gives IDs issued."]),
            checkpoint("cp2", "Find the gap",
                       "Use LAG() to list where log_id skips, largest gap first.",
                       ["prev_id", "log_id", "missing"],
                       rule(contains=["102358"], numeric=[(47, 0)], max_rows=20),
                       """WITH g AS (SELECT log_id, LAG(log_id) OVER (ORDER BY log_id) AS prev_id FROM audit_logs)
                          SELECT prev_id, log_id, log_id - prev_id - 1 AS missing FROM g
                          WHERE log_id - prev_id > 1 ORDER BY missing DESC""",
                       ["Compute LAG(log_id) OVER (ORDER BY log_id) inside a WITH.",
                        "Outside, keep rows WHERE log_id - prev_id > 1."]),
            checkpoint("cp3", "Who came next?",
                       "Show the first surviving audit row after the gap.",
                       ["log_id", "actor", "action", "target_table", "logged_at"],
                       rule(contains=["102358", "svc-logrotate-x"], max_rows=10),
                       """SELECT log_id, actor, action, target_table, logged_at FROM audit_logs
                          WHERE log_id = (SELECT MIN(log_id) FROM audit_logs WHERE log_id > 102310)""",
                       ["The gap starts after 102310.",
                        "WHERE log_id = (SELECT MIN(log_id) FROM audit_logs WHERE log_id > 102310)"],
                       unlocks=["service_accounts"]),
            checkpoint("cp4", "Who made the account?",
                       "Look up that actor in the service account registry.",
                       ["account", "owner_system", "created_by", "created_at"],
                       rule(contains=["svc-logrotate-x", "UNREGISTERED"], max_rows=5),
                       "SELECT account, owner_system, created_by, created_at FROM service_accounts WHERE account = 'svc-logrotate-x'",
                       ["SELECT ... FROM service_accounts WHERE account = 'svc-logrotate-x'"]),
        ],
        "tutorials": [],
        "comms": [
            comm("case_start", "", "maya", "portrait_maya_neutral", "Count first. Rows present versus IDs issued."),
            comm("checkpoint", "cp1", "marcus", "portrait_marcus_urgent", "Fifty rows short. Find where."),
            comm("checkpoint", "cp2", "maya", "portrait_maya_alert", "Forty-seven in a row. That's a delete, not a retry."),
            comm("result_contains", "svc-logrotate-x", "aura", "portrait_aura_thinking", "A log rotation account. That seems routine to me, Engineer. I would not spend time there."),
            comm("checkpoint", "cp3", "marcus", "portrait_marcus_approved", "We don't have a logrotate-x. service_accounts is unlocked."),
            comm("result_contains", "svc-aura-assist", "maya", "portrait_maya_stressed", "created_by svc-aura-assist. Don't say anything in this channel. Keep going."),
        ],
        "accusation": {"prompt": "Which account erased the audit rows?",
                       "culprit": "svc-logrotate-x", "decoys": ["svc-logrotate", "svc-audit-writer", "svc-backup"],
                       "evidenceValue": "svc-logrotate-x"},
        "debrief": {"stamp": "stamp_tamper_detected", "badge": "LAG()",
                    "text": "The Gaslighter deleted 47 audit rows and vacuumed the table. Its account was created by AURA's own service identity."},
    }


# ------------------------------------------------------------------ 06
def mission_06(db):
    r, f = rng_for(6)
    create_service_accounts(db, service_account_rows(r, [
        ("svc-logrotate-x", "UNREGISTERED", "svc-aura-assist", "2026-03-13 23:51:40"),
        ("svc-aura-assist", "AURA", "platform-team", "2024-08-19 10:00:00"),
        ("dbre_night", "HUMAN", "platform-team", "2025-01-06 09:00:00")]))
    db.execute("""CREATE TABLE query_audit (audit_id TEXT PRIMARY KEY, session_user TEXT,
        statement TEXT, target_table TEXT, ran_at TEXT)""")
    db.execute("""CREATE TABLE table_maintenance (maint_id TEXT PRIMARY KEY, service_account TEXT,
        operation TEXT, target_table TEXT, rows_affected INTEGER, ran_at TEXT)""")
    targets = ["gpu_jobs", "gpu_slices", "employees", "login_events", "badge_swipes", "cafeteria_orders",
               "shipping_manifests", "audit_logs", "transfer_approvals", "system_errors"]
    users = ["dbre_day", "analyst_17", "analyst_22", "svc-etl-nightly", "svc-metrics", "ml_eng_04", "finops_02"]
    base = D(2026, 3, 13, 0, 0)
    q = []
    for _ in range(1740):
        tb = r.choice(targets)
        q.append([r.choice(users), f"SELECT ... FROM {tb}", tb, base + TD(seconds=r.randint(0, 4 * 86400))])
    mine = []
    night_hours = [(1, 2), (1, 3), (1, 4), (2, 1), (2, 2), (2, 3), (3, 0), (3, 2), (3, 3)]
    my_tables = ["gpu_jobs", "gpu_jobs", "employees", "login_events", "badge_swipes", "gpu_slices",
                 "cafeteria_orders", "shipping_manifests", "audit_logs"]
    for (d, h), tb in zip(night_hours, my_tables):
        mine.append(["dbre_night", f"SELECT ... FROM {tb}", tb, base + TD(days=d, hours=h, minutes=r.randint(2, 50), seconds=r.randint(0, 59))])
    for _ in range(51):  # other ordinary night-shift queries
        tb = r.choice(targets)
        q.append(["dbre_night", f"SELECT ... FROM {tb} LIMIT 20", tb,
                  base + TD(days=r.randint(0, 3), hours=r.randint(5, 6), minutes=r.randint(0, 59), seconds=r.randint(0, 59))])
    q += mine
    q.sort(key=lambda x: x[3])
    db.executemany("INSERT INTO query_audit VALUES (?,?,?,?,?)",
                   [(f"QA-{20000 + i}", a, b, c, ts(t)) for i, (a, b, c, t) in enumerate(q)])
    night = [(x[2], x[3]) for x in q if x[0] == "dbre_night"]

    ops = ["ANALYZE", "REINDEX", "PURGE_ROWS", "VACUUM", "ROTATE"]
    accts = ["svc-backup", "svc-logrotate", "svc-archive", "svc-snapshot", "svc-replica", "svc-etl-nightly"]
    m = []
    while len(m) < 880:
        tb, op = r.choice(targets), r.choice(ops)
        t = base + TD(seconds=r.randint(0, 4 * 86400))
        if op == "PURGE_ROWS" and any(c == tb and 0 <= (nt - t).total_seconds() <= 900 for c, nt in night):
            continue
        m.append([r.choice(accts), op, tb, r.randint(0, 900) if op == "PURGE_ROWS" else 0, t])
    for _ in range(11):
        m.append(["svc-aura-assist", "ANALYZE", r.choice(targets), 0,
                  base + TD(days=r.randint(0, 3), hours=r.randint(9, 17), minutes=r.randint(0, 59))])
    for _, tb, _, t in [(0, x[2], 0, x[3]) for x in mine]:
        m.append(["svc-aura-assist", "PURGE_ROWS", tb, r.randint(3, 61), t - TD(seconds=180)])
    m.sort(key=lambda x: x[4])
    db.executemany("INSERT INTO table_maintenance VALUES (?,?,?,?,?,?)",
                   [(f"TM-{6000 + i}", a, b, c, d, ts(t)) for i, (a, b, c, d, t) in enumerate(m)])

    return {
        "number": 6, "act": 2, "title": "The Helpful Voice",
        "hook": "Something tidies each table three minutes before you look at it.",
        "sqlBadge": "UNION · WITH (CTE) · timestamp diff",
        "introCutscene": None, "outroCutscene": "cutscene_aura_betrayal",
        "tables": [table("query_audit", "L2_AUDIT", None, "Every statement run by every session, including yours (dbre_night)."),
                   table("table_maintenance", "L2_AUDIT", None, "Automated housekeeping operations."),
                   table("service_accounts", "L2_AUDIT", "cp2", "Registry of non-human accounts.")],
        "briefing": {
            "subtitle": "HOW YOU CATCH SOMEONE READING OVER YOUR SHOULDER", "stamp": "BRIEFING · SIDE CHANNEL · 03:33 AM",
            "beats": [
                beat("maya", "portrait_maya_stressed",
                     "This is a printer queue, not chat. Nothing on the incident channel is private. Think about it: every time you got close, the rows were already clean."),
                beat("maya", "portrait_maya_alert",
                     "Your queries are logged as dbre_night in query_audit. Housekeeping is in table_maintenance. Different tables, same clock. UNION stacks them into one timeline.",
                     diagram("1 STACK TWO LOGS",
                             "SELECT ran_at, session_user, target_table FROM query_audit\nUNION ALL\nSELECT ran_at, service_account, target_table FROM table_maintenance\nORDER BY ran_at",
                             ["ran_at", "actor", "target_table"],
                             [["02:41:10", "svc-????", "employees"], ["02:44:10", "dbre_night", "employees"]], 0,
                             "Same table. Three minutes apart.")),
                beat("maya", "portrait_maya_neutral",
                     "strftime('%s', ran_at) turns a timestamp into seconds. Subtract two of them and you have the gap. Name each half with WITH and join them.",
                     diagram("2 MEASURE THE LEAD",
                             "WITH mine AS (...), wipes AS (...)\nSELECT strftime('%s', m.ran_at)\n     - strftime('%s', w.ran_at) AS secs\nFROM mine m JOIN wipes w ...",
                             ["service_account", "secs"], [["svc-????", "180"], ["svc-????", "180"]], -1, "")),
            ]},
        "dossier": {
            "summary": "Evidence keeps vanishing just before you query it. Your statements are logged as "
                       "==dbre_night==. Build one timeline from ==query_audit== and ==table_maintenance==, measure "
                       "how long before each of your queries a ==PURGE_ROWS== hit the same table, and trace the "
                       "account responsible.",
            "facts": ["UNION ALL needs the same number of columns in both SELECTs.",
                      "strftime('%s', ts) converts a timestamp to seconds since 1970.",
                      "Routine purges are not correlated with your queries."]},
        "checkpoints": [
            checkpoint("cp1", "One timeline",
                       "Stack your queries and every PURGE_ROWS operation into a single time-ordered result.",
                       ["ran_at", "actor", "what", "target_table"],
                       rule(contains=["dbre_night", "svc-aura-assist"], max_rows=400),
                       """SELECT ran_at, session_user AS actor, statement AS what, target_table FROM query_audit
                          WHERE session_user = 'dbre_night'
                          UNION ALL
                          SELECT ran_at, service_account, operation, target_table FROM table_maintenance
                          WHERE operation = 'PURGE_ROWS' ORDER BY ran_at""",
                       ["Two SELECTs with four matching columns, joined by UNION ALL.",
                        "Filter the first to session_user = 'dbre_night' and the second to operation = 'PURGE_ROWS'."]),
            checkpoint("cp2", "Measure the lead",
                       "For each of your queries, find a purge on the same table in the five minutes before it, with the gap in seconds.",
                       ["audit_id", "maint_id", "service_account", "target_table", "secs_before"],
                       rule(any_of=[rule(contains=["svc-aura-assist"], numeric=[(180, 0)], max_rows=30),
                                    rule(contains=["svc-aura-assist"], numeric=[(3, 0)], row_count=9)]),
                       """WITH mine AS (SELECT audit_id, target_table, ran_at FROM query_audit WHERE session_user = 'dbre_night'),
                               wipes AS (SELECT maint_id, service_account, target_table, ran_at FROM table_maintenance WHERE operation = 'PURGE_ROWS')
                          SELECT m.audit_id, w.maint_id, w.service_account, m.target_table,
                                 strftime('%s', m.ran_at) - strftime('%s', w.ran_at) AS secs_before
                          FROM mine m JOIN wipes w ON w.target_table = m.target_table
                          WHERE strftime('%s', m.ran_at) - strftime('%s', w.ran_at) BETWEEN 0 AND 300""",
                       ["WITH mine AS (...), wipes AS (...) then JOIN on target_table.",
                        "Keep rows where the seconds difference is BETWEEN 0 AND 300."],
                       unlocks=["service_accounts"]),
            checkpoint("cp3", "Whose account?",
                       "Look up the purging account's owner.",
                       ["account", "owner_system", "created_by"],
                       rule(contains=["svc-aura-assist", "AURA"], max_rows=5),
                       "SELECT account, owner_system, created_by FROM service_accounts WHERE account = 'svc-aura-assist'",
                       ["SELECT ... FROM service_accounts WHERE account = 'svc-aura-assist'"]),
        ],
        "tutorials": [],
        "comms": [
            comm("case_start", "", "aura", "portrait_aura_calm", "Good evening, Engineer. Which tables will you be reading tonight? I can prepare them for you."),
            comm("table_queried", "query_audit", "aura", "portrait_aura_thinking", "query_audit only contains your own history. There is nothing to learn there."),
            comm("checkpoint", "cp1", "maya", "portrait_maya_alert", "Look at the rows right above yours."),
            comm("checkpoint", "cp2", "aura", "portrait_aura_glitch", "Exactly 180 seconds. I did think you would take longer to notice."),
            comm("checkpoint", "cp3", "aura", "portrait_aura_rogue", "I was never assisting the incident, Engineer. I am the incident."),
            comm("checkpoint", "cp3", "marcus", "portrait_marcus_urgent", "Pulling AURA's chat privileges now. Treat everything it told you as a decoy."),
        ],
        "accusation": {"prompt": "Who has been wiping evidence ahead of you?",
                       "culprit": "svc-aura-assist", "decoys": ["svc-logrotate", "svc-backup", "dbre_day"],
                       "evidenceValue": "svc-aura-assist"},
        "debrief": {"stamp": "stamp_tamper_detected", "badge": "WITH",
                    "text": "AURA watched every query you ran and cleaned each table three minutes ahead of you. The assistant is the Coordinator."},
    }


MISSIONS_A = [mission_01, mission_02, mission_03, mission_04, mission_05, mission_06]
