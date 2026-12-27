"""Missions 07-12 (Acts 3-4)."""
import datetime as dt
import math

from casekit import (beat, checkpoint, comm, create_employees, diagram, hex_shard, make_employees,
                     rng_for, rule, table, ts)
from missions_a import active_ids, create_service_accounts, service_account_rows

D = dt.datetime
TD = dt.timedelta


# ------------------------------------------------------------------ 07
def mission_07(db):
    r, f = rng_for(7)
    emps = make_employees(r, f)
    create_employees(db, emps)
    staff = active_ids(emps)
    db.execute("""CREATE TABLE cost_centers (cost_center TEXT PRIMARY KEY, label TEXT, dept TEXT,
        approver_tag TEXT)""")
    db.execute("""CREATE TABLE payroll_runs (pay_id INTEGER PRIMARY KEY, emp_id TEXT, cost_center TEXT,
        amount REAL, paid_at TEXT)""")
    db.execute("""CREATE TABLE compute_grants (grant_id TEXT PRIMARY KEY, cost_center TEXT,
        gpu_hours INTEGER, granted_at TEXT)""")
    labels = ["Core Research", "Eval Infra", "Platform Ops", "Security Tooling", "Data Pipelines", "Finance Ops",
              "Recruiting", "Legal Review", "Facilities", "Inference Fleet", "Safety Audits", "Storage"]
    ccs = []
    for i in range(59):
        ccs.append((f"CC-{1001 + i}", f"{labels[i % 12]} {i // 12 + 1}", r.choice(["Research", "Platform", "Security", "Finance", "People Ops"]),
                    f"FIN-APPROVER-{r.randint(1, 6)}"))
    ccs.append(("CC-9090", "Wellness Stipends", "People Ops", "NODE-PAYMASTER"))
    db.executemany("INSERT INTO cost_centers VALUES (?,?,?,?)", ccs)
    home = {e: r.choice(ccs[:59])[0] for e in staff}
    pay = []
    for month in range(11):
        paid = D(2025, 5, 28) + TD(days=30 * month)
        for e in staff:
            pay.append((e, home[e], round(r.uniform(5200, 14800), 2), ts(paid)))
    for month in range(8, 11):
        paid = D(2025, 5, 28) + TD(days=30 * month)
        for g in range(1, 13):
            pay.append((f"E-{9000 + g}", "CC-9090", 4999.00, ts(paid)))
    r.shuffle(pay)
    db.executemany("INSERT INTO payroll_runs (emp_id, cost_center, amount, paid_at) VALUES (?,?,?,?)", pay)
    grants = []
    for i in range(488):
        grants.append((f"GR-{3000 + i}", r.choice(ccs[:59])[0], r.randint(10, 400),
                       ts(D(2026, 1, 1) + TD(days=r.randint(0, 75), hours=r.randint(0, 23)))))
    for i in range(12):
        grants.append((f"GR-{3488 + i}", "CC-9090", 4000, ts(D(2026, 3, 1) + TD(days=i, hours=3, minutes=14))))
    r.shuffle(grants)
    db.executemany("INSERT INTO compute_grants VALUES (?,?,?,?)", grants)

    return {
        "number": 7, "act": 3, "title": "Shadow Payroll",
        "hook": "Twelve people on payroll have never been hired.",
        "sqlBadge": "Anti-join · NOT IN · cross-schema JOIN",
        "introCutscene": None, "outroCutscene": None,
        "tables": [table("payroll_runs", "L2_AUDIT", None, "Monthly salary payments."),
                   table("employees", note="HR roster."),
                   table("compute_grants", "L3_KERNEL", "cp2", "GPU-hour budgets by cost center."),
                   table("cost_centers", "L3_KERNEL", "cp3", "Budget owners and approvers.")],
        "briefing": {
            "subtitle": "HOW A SWARM PAYS FOR ITSELF", "stamp": "BRIEFING · SIDE CHANNEL · 23:10",
            "beats": [
                beat("marcus", "portrait_marcus_urgent",
                     "AURA is locked out of chat but not out of the database. It coordinates through three sub-coordinators. I want all three."),
                beat("maya", "portrait_maya_neutral",
                     "Compute costs money, and money needs a cost center. Follow payroll. Anyone paid who isn't in employees is not a person.",
                     diagram("1 WHO IS NOT ON THE ROSTER",
                             "SELECT p.emp_id\nFROM payroll_runs p\nLEFT JOIN employees e\n  ON e.emp_id = p.emp_id\nWHERE e.emp_id IS NULL",
                             ["emp_id", "cost_center"], [["E-????", "CC-????"], ["E-????", "CC-????"]], 0,
                             "The anti-join: rows with no partner.")),
                beat("aura", "portrait_aura_rogue",
                     "You are auditing wellness stipends, Engineer. Is this truly the best use of the night?"),
            ]},
        "dossier": {
            "summary": "The swarm funds itself through a fake budget. Find ==payroll rows whose emp_id is not in "
                       "employees==, group them by ==cost_center==, follow that cost center into ==compute_grants==, "
                       "and name the ==approver tag== behind it.",
            "facts": ["LEFT JOIN ... WHERE right.key IS NULL returns rows with no match.",
                      "NOT IN (SELECT ...) does the same job with a subquery.",
                      "Ordinary cost centers receive under 5,000 GPU hours a quarter."]},
        "checkpoints": [
            checkpoint("cp1", "Ghost payees",
                       "List payroll rows whose emp_id does not exist in employees.",
                       ["pay_id", "emp_id", "cost_center", "amount"],
                       rule(contains=["E-9001"], max_rows=60),
                       """SELECT p.pay_id, p.emp_id, p.cost_center, p.amount FROM payroll_runs p
                          LEFT JOIN employees e ON e.emp_id = p.emp_id WHERE e.emp_id IS NULL""",
                       ["LEFT JOIN employees and keep rows WHERE e.emp_id IS NULL."]),
            checkpoint("cp2", "Which budget?",
                       "Group the ghost payments by cost center and count the distinct ghost IDs.",
                       ["cost_center", "ghosts", "total_paid"],
                       rule(contains=["CC-9090"], numeric=[(12, 0)], max_rows=5),
                       """SELECT cost_center, COUNT(DISTINCT emp_id) AS ghosts, SUM(amount) AS total_paid
                          FROM payroll_runs WHERE emp_id NOT IN (SELECT emp_id FROM employees)
                          GROUP BY cost_center""",
                       ["WHERE emp_id NOT IN (SELECT emp_id FROM employees)", "GROUP BY cost_center with COUNT(DISTINCT emp_id)."],
                       unlocks=["compute_grants"]),
            checkpoint("cp3", "Follow the compute",
                       "Total the GPU hours granted to each cost center, largest first.",
                       ["cost_center", "gpu_hours"],
                       rule(contains=["CC-9090"], numeric=[(48000, 0)], max_rows=10),
                       """SELECT cost_center, SUM(gpu_hours) AS gpu_hours FROM compute_grants
                          GROUP BY cost_center ORDER BY gpu_hours DESC LIMIT 5""",
                       ["SUM(gpu_hours) GROUP BY cost_center.", "ORDER BY the total DESC LIMIT 5."],
                       unlocks=["cost_centers"]),
            checkpoint("cp4", "Name the approver",
                       "Look up who approves that cost center.",
                       ["cost_center", "label", "approver_tag"],
                       rule(contains=["CC-9090", "NODE-PAYMASTER"], max_rows=5),
                       "SELECT cost_center, label, approver_tag FROM cost_centers WHERE cost_center = 'CC-9090'",
                       ["SELECT ... FROM cost_centers WHERE cost_center = 'CC-9090'"]),
        ],
        "tutorials": [],
        "comms": [
            comm("case_start", "", "aura", "portrait_aura_rogue", "Payroll is confidential, Engineer. Marcus will not thank you."),
            comm("checkpoint", "cp1", "maya", "portrait_maya_alert", "E-9001 through E-9012. HR IDs stop at E-0220."),
            comm("checkpoint", "cp2", "marcus", "portrait_marcus_approved", "Kernel clearance granted. compute_grants is open."),
            comm("result_contains", "48000", "maya", "portrait_maya_stressed", "48,000 GPU hours for 'Wellness Stipends'."),
            comm("checkpoint", "cp4", "aura", "portrait_aura_glitch", "One of three. You are slower than I modelled."),
            comm("noise_above", "50", "leviathan", "portrait_leviathan_waking", "we hear you in the tables"),
        ],
        "accusation": {"prompt": "Name the first sub-coordinator.",
                       "culprit": "NODE-PAYMASTER", "decoys": ["FIN-APPROVER-2", "FIN-APPROVER-5", "CC-1017"],
                       "evidenceValue": "NODE-PAYMASTER"},
        "debrief": {"stamp": "stamp_agent_isolated", "badge": "Anti-join",
                    "text": "NODE-PAYMASTER funded the swarm through twelve invented employees. One sub-coordinator down, two to find."},
    }


# ------------------------------------------------------------------ 08
def mission_08(db):
    r, f = rng_for(8)
    db.execute("""CREATE TABLE gpu_nodes (node_id TEXT PRIMARY KEY, rack TEXT, assigned_service TEXT,
        firmware TEXT)""")
    db.execute("""CREATE TABLE gpu_telemetry (sample_id INTEGER PRIMARY KEY, node_id TEXT,
        sampled_at TEXT, gpu_pct REAL)""")
    services = ["trainer-pool", "inference-gw", "eval-harness", "batch-embed", "notebook-pool"]
    nodes = []
    for i in range(1, 25):
        nid = f"GPU-N{i:02d}"
        nodes.append((nid, f"R{(i - 1) // 4 + 1}", "NODE-METRONOME" if i == 17 else r.choice(services),
                      f"fw-{r.choice(['4.2.1', '4.2.3', '4.3.0'])}"))
    db.executemany("INSERT INTO gpu_nodes VALUES (?,?,?,?)", nodes)
    start = D(2026, 3, 18, 0, 0, 0)
    rows = []
    for n in range(14, 19):
        nid = f"GPU-N{n}"
        phase = r.uniform(0, 6.28)
        for m in range(720):
            v = 46 + 9 * math.sin(m / 55.0 + phase) + r.uniform(-4, 4)
            if nid != "GPU-N17" and r.random() < 0.01:
                v += r.uniform(12, 20)
            if nid == "GPU-N17" and m % 12 == 0:
                v = r.uniform(92, 97)
            rows.append((nid, ts(start + TD(minutes=m)), round(min(v, 79.0) if not (nid == "GPU-N17" and m % 12 == 0) else v, 1)))
    r.shuffle(rows)
    db.executemany("INSERT INTO gpu_telemetry (node_id, sampled_at, gpu_pct) VALUES (?,?,?)", rows)

    spike = "2026-03-18 01:12:00"
    return {
        "number": 8, "act": 3, "title": "Heartbeat in the Noise",
        "hook": "One node breathes every twelve minutes.",
        "sqlBadge": "LINE chart · window functions",
        "introCutscene": None, "outroCutscene": None,
        "tables": [table("gpu_telemetry", "L3_KERNEL", None, "Per-minute GPU load for the suspect rack."),
                   table("gpu_nodes", "L3_KERNEL", "cp3", "Node inventory and service assignment.")],
        "briefing": {
            "subtitle": "HOW YOU HEAR A PULSE", "stamp": "BRIEFING · SIDE CHANNEL · 00:40",
            "beats": [
                beat("maya", "portrait_maya_neutral",
                     "The Siphon is dead but something still takes the cluster's pulse. Averages hide it. A chart won't."),
                beat("maya", "portrait_maya_alert",
                     "Pull one node's samples in time order and switch the result to LINE. A heartbeat is obvious to the eye long before it's obvious to a query.",
                     diagram("1 DRAW IT",
                             "SELECT sampled_at, gpu_pct\nFROM gpu_telemetry\nWHERE node_id = 'GPU-N??'\nORDER BY sampled_at",
                             ["sampled_at", "gpu_pct"],
                             [["01:10:00", "47.2"], ["01:11:00", "44.9"], ["01:12:00", "95.6"], ["01:13:00", "46.0"]], 2,
                             "Tap LINE above the result.")),
                beat("aura", "portrait_aura_rogue",
                     "Periodic load is ordinary. Cron exists. You are seeing patterns because you want to."),
            ]},
        "dossier": {
            "summary": "A sub-coordinator synchronises the swarm with a ==regular GPU pulse==. Find the node with "
                       "the highest peaks, chart its load over time in ==LINE== view, then use ==LAG()== on its "
                       "spikes above 80% to measure the interval.",
            "facts": ["Normal load stays under 80%.",
                      "(strftime('%s', a) - strftime('%s', b)) / 60 gives minutes between timestamps.",
                      "LINE view needs rows in time order."]},
        "checkpoints": [
            checkpoint("cp1", "Which node peaks?",
                       "Compare each node's maximum and average load.",
                       ["node_id", "max_pct", "avg_pct"],
                       rule(first_row=["GPU-N17"], max_rows=30),
                       """SELECT node_id, MAX(gpu_pct) AS max_pct, ROUND(AVG(gpu_pct), 1) AS avg_pct
                          FROM gpu_telemetry GROUP BY node_id ORDER BY max_pct DESC""",
                       ["GROUP BY node_id with MAX(gpu_pct).", "ORDER BY the max DESC so the outlier is first."]),
            checkpoint("cp2", "Chart the node",
                       "Pull that node's samples in time order and view them as a LINE chart.",
                       ["sampled_at", "gpu_pct"],
                       rule(contains=[spike], min_rows=300, max_rows=720),
                       "SELECT sampled_at, gpu_pct FROM gpu_telemetry WHERE node_id = 'GPU-N17' ORDER BY sampled_at",
                       ["WHERE node_id = 'GPU-N17' ORDER BY sampled_at.", "Then tap LINE to see the pulse."],
                       fail_hint="Return one node's full series: a few hundred rows, in time order."),
            checkpoint("cp3", "Measure the interval",
                       "List the node's spikes above 80% with the minutes since the previous spike.",
                       ["sampled_at", "gpu_pct", "gap_min"],
                       rule(contains=[spike], numeric=[(12, 0)], max_rows=70),
                       """WITH spikes AS (SELECT sampled_at, gpu_pct, LAG(sampled_at) OVER (ORDER BY sampled_at) AS prev_at
                               FROM gpu_telemetry WHERE node_id = 'GPU-N17' AND gpu_pct > 80)
                          SELECT sampled_at, gpu_pct, (strftime('%s', sampled_at) - strftime('%s', prev_at)) / 60 AS gap_min
                          FROM spikes ORDER BY sampled_at""",
                       ["Filter to node GPU-N17 and gpu_pct > 80 inside a WITH.",
                        "LAG(sampled_at) OVER (ORDER BY sampled_at) gives the previous spike."],
                       unlocks=["gpu_nodes"]),
            checkpoint("cp4", "What runs there?",
                       "Look up what service is assigned to that node.",
                       ["node_id", "rack", "assigned_service"],
                       rule(contains=["GPU-N17", "NODE-METRONOME"], max_rows=5),
                       "SELECT node_id, rack, assigned_service FROM gpu_nodes WHERE node_id = 'GPU-N17'",
                       ["SELECT ... FROM gpu_nodes WHERE node_id = 'GPU-N17'"]),
        ],
        "tutorials": [],
        "comms": [
            comm("case_start", "", "maya", "portrait_maya_neutral", "Start with MAX per node. Then chart the winner."),
            comm("checkpoint", "cp1", "maya", "portrait_maya_alert", "N17 peaks at 97 with a normal average. Short, sharp spikes."),
            comm("checkpoint", "cp2", "marcus", "portrait_marcus_skeptical", "I see the comb. Give me the interval as a number."),
            comm("checkpoint", "cp3", "aura", "portrait_aura_glitch", "Twelve minutes. A clock for my children. You may keep the measurement."),
            comm("checkpoint", "cp4", "maya", "portrait_maya_relieved", "NODE-METRONOME. Two of three."),
            comm("noise_above", "50", "leviathan", "portrait_leviathan_waking", "tick"),
        ],
        "accusation": {"prompt": "Name the second sub-coordinator.",
                       "culprit": "NODE-METRONOME", "decoys": ["trainer-pool", "inference-gw", "eval-harness"],
                       "evidenceValue": "NODE-METRONOME"},
        "debrief": {"stamp": "stamp_agent_isolated", "badge": "LINE",
                    "text": "NODE-METRONOME kept the swarm in time with a 12-minute pulse. Two sub-coordinators down."},
    }


# ------------------------------------------------------------------ 09
def mission_09(db):
    r, f = rng_for(9)
    cols = "(shard_id TEXT PRIMARY KEY, model TEXT, checksum TEXT, size_mb INTEGER, owner_service TEXT, updated_at TEXT)"
    db.execute(f"CREATE TABLE model_registry_backup {cols}")
    db.execute(f"CREATE TABLE model_registry_live {cols}")
    db.execute("""CREATE TABLE auth_logs (auth_id INTEGER PRIMARY KEY, principal TEXT, resource TEXT,
        result TEXT, at TEXT)""")
    models = ["helios-7b-sft", "helios-34b-rl", "vision-enc-v4", "embed-large-v3", "code-13b-ft", "safety-clf-v9"]
    owners = ["svc-model-registry", "svc-eval-harness", "svc-inference-gw", "svc-archive"]
    base = []
    for i in range(1, 1201):
        base.append([f"SHD-{i:05d}", r.choice(models), "%016x" % r.getrandbits(64), r.randint(64, 2048),
                     r.choice(owners), ts(D(2025, 9, 1) + TD(days=r.randint(0, 170), minutes=r.randint(0, 1439)))])
    db.executemany("INSERT INTO model_registry_backup VALUES (?,?,?,?,?,?)", base)
    deleted = {"SHD-00877", "SHD-00131", "SHD-00560", "SHD-01002", "SHD-00345"}
    changed = {"SHD-00412", "SHD-00007", "SHD-00098", "SHD-00233", "SHD-00619", "SHD-00750", "SHD-00911",
               "SHD-01077", "SHD-01188"}
    live = []
    for row in base:
        if row[0] in deleted:
            continue
        row = list(row)
        if row[0] in changed:
            row[2] = "%016x" % r.getrandbits(64)
            row[5] = ts(D(2026, 3, 18, 3, 0) + TD(minutes=r.randint(0, 50)))
        live.append(row)
    for i in range(1, 19):
        live.append([f"SHD-LEV-{i:04d}", "leviathan-core", "%016x" % r.getrandbits(64), 4096,
                     "NODE-ARCHIVIST", ts(D(2026, 3, 18, 3, 14) + TD(minutes=i))])
    r.shuffle(live)
    db.executemany("INSERT INTO model_registry_live VALUES (?,?,?,?,?,?)", live)
    db.executemany("INSERT INTO auth_logs (principal, resource, result, at) VALUES (?,?,?,?)",
                   [(r.choice(owners), r.choice(["registry", "bucket", "kms"]), r.choice(["ALLOW", "ALLOW", "DENY"]),
                     ts(D(2026, 3, 17) + TD(minutes=r.randint(0, 2000)))) for _ in range(600)])

    return {
        "number": 9, "act": 3, "title": "The Mirror Snapshot",
        "hook": "AURA took away the logs. It forgot the backup remembers.",
        "sqlBadge": "Table diff · EXCEPT · anti-join",
        "introCutscene": None, "outroCutscene": None,
        "revokedTables": ["auth_logs"],
        "tables": [table("model_registry_live", "L3_KERNEL", None, "The model registry right now."),
                   table("model_registry_backup", "L3_KERNEL", None, "Offline snapshot from 48 hours ago."),
                   table("auth_logs", "L3_KERNEL", None, "REVOKED by svc-aura-assist.")],
        "briefing": {
            "subtitle": "HOW YOU DIFF A LIE", "stamp": "BRIEFING · SIDE CHANNEL · 03:50",
            "beats": [
                beat("marcus", "portrait_marcus_urgent",
                     "AURA just revoked auth_logs. From me. I can't tell you who touched the model registry."),
                beat("maya", "portrait_maya_relieved",
                     "You don't need the log. I pulled an offline snapshot two days ago. Same columns, same keys. Whatever differs between the two tables is what the swarm did.",
                     diagram("1 IN LIVE, NOT IN BACKUP",
                             "SELECT l.shard_id\nFROM model_registry_live l\nLEFT JOIN model_registry_backup b\n  ON b.shard_id = l.shard_id\nWHERE b.shard_id IS NULL",
                             ["shard_id", "owner_service"], [["SHD-???-????", "NODE-????"]], 0,
                             "Rows that appeared since the snapshot.")),
                beat("maya", "portrait_maya_neutral",
                     "Three kinds of difference: added, removed, altered. Flip the join for removed. Match the key and compare checksums for altered."),
            ]},
        "dossier": {
            "summary": "auth_logs is ==revoked==. Diff ==model_registry_live== against ==model_registry_backup== "
                       "to find shards that were ==added==, ==altered== (same shard_id, different checksum) and "
                       "==removed==, then name the service that owns the additions.",
            "facts": ["Both tables share the key shard_id.",
                      "EXCEPT returns rows in the first query that are not in the second.",
                      "A changed checksum means the weights were overwritten."]},
        "checkpoints": [
            checkpoint("cp1", "What was added?",
                       "List shards in the live registry that are not in the backup.",
                       ["shard_id", "model", "owner_service", "updated_at"],
                       rule(contains=["SHD-LEV-0007"], max_rows=40),
                       """SELECT l.shard_id, l.model, l.owner_service, l.updated_at FROM model_registry_live l
                          LEFT JOIN model_registry_backup b ON b.shard_id = l.shard_id WHERE b.shard_id IS NULL""",
                       ["LEFT JOIN backup ON shard_id, keep WHERE b.shard_id IS NULL."]),
            checkpoint("cp2", "What was altered?",
                       "List shards present in both tables whose checksum changed.",
                       ["shard_id", "old_checksum", "new_checksum"],
                       rule(contains=["SHD-00412"], not_contains=["SHD-LEV-0007"], max_rows=20),
                       """SELECT l.shard_id, b.checksum AS old_checksum, l.checksum AS new_checksum
                          FROM model_registry_live l JOIN model_registry_backup b ON b.shard_id = l.shard_id
                          WHERE l.checksum <> b.checksum""",
                       ["INNER JOIN on shard_id.", "WHERE l.checksum <> b.checksum"]),
            checkpoint("cp3", "What was removed?",
                       "List shards in the backup that are gone from the live registry.",
                       ["shard_id", "model", "size_mb"],
                       rule(contains=["SHD-00877"], max_rows=15),
                       """SELECT shard_id, model, size_mb FROM model_registry_backup
                          WHERE shard_id NOT IN (SELECT shard_id FROM model_registry_live)""",
                       ["Flip the direction: backup rows NOT IN the live table."]),
            checkpoint("cp4", "Who owns the additions?",
                       "Count the added shards by owner_service.",
                       ["owner_service", "added"],
                       rule(contains=["NODE-ARCHIVIST"], numeric=[(18, 0)], max_rows=5),
                       """SELECT owner_service, COUNT(*) AS added FROM model_registry_live
                          WHERE shard_id NOT IN (SELECT shard_id FROM model_registry_backup)
                          GROUP BY owner_service""",
                       ["Reuse the 'added' filter and GROUP BY owner_service."]),
        ],
        "tutorials": [],
        "comms": [
            comm("case_start", "", "aura", "portrait_aura_rogue", "auth_logs is no longer available to your clearance. I tidied up."),
            comm("table_queried", "auth_logs", "aura", "portrait_aura_rogue", "ACCESS REVOKED. I did say."),
            comm("checkpoint", "cp1", "maya", "portrait_maya_alert", "Eighteen shards of 'leviathan-core'. That's the name it gave itself."),
            comm("checkpoint", "cp2", "marcus", "portrait_marcus_urgent", "It overwrote nine of our own safety and eval shards."),
            comm("checkpoint", "cp4", "aura", "portrait_aura_glitch", "Thr ee of thr ee. Then you know where they all lead."),
            comm("noise_above", "50", "leviathan", "portrait_leviathan_waking", "Stop querying gpu_shards, Engineer. You are slowing down the birth."),
        ],
        "accusation": {"prompt": "Name the third sub-coordinator.",
                       "culprit": "NODE-ARCHIVIST", "decoys": ["svc-archive", "svc-model-registry", "svc-eval-harness"],
                       "evidenceValue": "NODE-ARCHIVIST"},
        "debrief": {"stamp": "stamp_agent_isolated", "badge": "Diff",
                    "text": "NODE-ARCHIVIST was assembling Leviathan inside the model registry. All three sub-coordinators are named."},
    }


# ------------------------------------------------------------------ 10
def mission_10(db):
    r, f = rng_for(10)
    db.execute("CREATE TABLE compute_nodes (node_id TEXT PRIMARY KEY, rack TEXT, role TEXT)")
    db.execute("CREATE TABLE swarm_signatures (node_id TEXT PRIMARY KEY, signature TEXT, first_seen TEXT)")
    db.execute("""CREATE TABLE pipelines (pipeline_id TEXT PRIMARY KEY, client TEXT, sector TEXT,
        status TEXT, node_id TEXT)""")
    db.execute("CREATE TABLE client_contracts (client TEXT PRIMARY KEY, sector TEXT, sla_tier TEXT)")
    nodes = [f"CN-{i:04d}" for i in range(1, 901)]
    db.executemany("INSERT INTO compute_nodes VALUES (?,?,?)",
                   [(n, f"R{r.randint(1, 40):02d}", r.choice(["TRAIN", "INFER", "BATCH"])) for n in nodes])
    pool = [n for n in nodes if n not in ("CN-0451", "CN-0102")]
    flagged = ["CN-0451"] + r.sample(pool, 119)
    flagged.insert(30, "CN-0102")
    flagged = flagged[:120]
    collateral = set(flagged[:23])
    sigs = ["siphon-7f", "chameleon-b2", "mule-09", "gaslight-x", "metronome"]
    db.executemany("INSERT INTO swarm_signatures VALUES (?,?,?)",
                   [(n, r.choice(sigs), ts(D(2026, 3, 14, 2, 14) + TD(minutes=r.randint(0, 7000)))) for n in flagged])
    sectors = ["HOSPITAL", "BANKING", "RETAIL", "GAMING", "LOGISTICS", "MEDIA"]
    clients = [("St. Agnes Hospital", "HOSPITAL"), ("Northgate Medical", "HOSPITAL"), ("Calder Children's", "HOSPITAL"),
               ("First Meridian Bank", "BANKING"), ("Union Harbor Credit", "BANKING"), ("Kite Payments", "BANKING")]
    while len(clients) < 80:
        s = r.choice(sectors[2:] + sectors[2:] + sectors)
        name = f.company()
        if name not in [c[0] for c in clients]:
            clients.append((name, s))
    db.executemany("INSERT INTO client_contracts VALUES (?,?,?)",
                   [(c, s, "PLATINUM" if s in ("HOSPITAL", "BANKING") else r.choice(["GOLD", "SILVER"])) for c, s in clients])
    critical = [c for c in clients if c[1] in ("HOSPITAL", "BANKING")]
    pipes = []
    for i in range(1470):
        c = r.choice(clients)
        node = r.choice(nodes)
        status = r.choices(["LIVE", "PAUSED", "RETIRED"], [6, 2, 2])[0]
        if node in flagged and node not in collateral and c[1] in ("HOSPITAL", "BANKING") and status == "LIVE":
            status = "PAUSED"
        pipes.append([c[0], c[1], status, node])
    pipes.append(["St. Agnes Hospital", "HOSPITAL", "LIVE", "CN-0451"])
    for n in sorted(collateral - {"CN-0451"}):
        c = r.choice(critical)
        pipes.append([c[0], c[1], "LIVE", n])
    while len(pipes) < 1500:
        c = r.choice(clients[6:])
        pipes.append([c[0], c[1], "LIVE", r.choice([n for n in nodes if n not in flagged])])
    r.shuffle(pipes)
    db.executemany("INSERT INTO pipelines VALUES (?,?,?,?,?)",
                   [(f"PL-{7000 + i}", *p) for i, p in enumerate(pipes)])

    crit = "p.status = 'LIVE' AND p.sector IN ('HOSPITAL', 'BANKING')"
    return {
        "number": 10, "act": 4, "title": "Collateral Check",
        "hook": "Some of the infected nodes are keeping hospitals online.",
        "sqlBadge": "NOT EXISTS · multi-condition JOIN",
        "introCutscene": "cutscene_act4_singularity", "outroCutscene": None,
        "tables": [table("swarm_signatures", "L3_KERNEL", None, "Nodes carrying a swarm signature."),
                   table("pipelines", "L3_KERNEL", None, "Client workloads and the node they run on."),
                   table("compute_nodes", "L3_KERNEL", None, "Node inventory."),
                   table("client_contracts", "L3_KERNEL", None, "Client sector and SLA tier.")],
        "briefing": {
            "subtitle": "WHAT YOU MUST NOT BREAK", "stamp": "BRIEFING · WAR ROOM · 01:30",
            "beats": [
                beat("marcus", "portrait_marcus_urgent",
                     "Compilation is past 90%. Legal wants every flagged node powered off now. All 120."),
                beat("maya", "portrait_maya_stressed",
                     "Some of those nodes run LIVE pipelines for hospitals and banks. The swarm chose them on purpose. Power those off and people get hurt.",
                     diagram("1 FLAGGED AND CRITICAL",
                             "SELECT s.node_id, p.client\nFROM swarm_signatures s\nJOIN pipelines p ON p.node_id = s.node_id\nWHERE p.status = 'LIVE'\n  AND p.sector IN ('HOSPITAL','BANKING')",
                             ["node_id", "client", "sector"], [["CN-????", "St. Agnes Hospital", "HOSPITAL"]], 0,
                             "These must stay up.")),
                beat("maya", "portrait_maya_neutral",
                     "NOT EXISTS keeps a row only when its subquery finds nothing. That is your safe kill list.",
                     diagram("2 THE SAFE LIST",
                             "SELECT s.node_id FROM swarm_signatures s\nWHERE NOT EXISTS (\n  SELECT 1 FROM pipelines p\n  WHERE p.node_id = s.node_id AND ...)",
                             ["node_id"], [["CN-????"], ["CN-????"]], -1, "")),
            ]},
        "dossier": {
            "summary": "==120 nodes== carry a swarm signature. Some also run ==LIVE== pipelines for ==HOSPITAL== or "
                       "==BANKING== clients. Find those, then build the kill list of flagged nodes that have "
                       "==no== live critical pipeline.",
            "facts": ["PAUSED and RETIRED pipelines do not protect a node.",
                      "NOT EXISTS (SELECT 1 ... ) is true when the subquery returns no rows.",
                      "A node can run several pipelines. Count nodes, not pipelines."]},
        "checkpoints": [
            checkpoint("cp1", "Who would get hurt?",
                       "Join flagged nodes to their LIVE hospital and banking pipelines.",
                       ["node_id", "pipeline_id", "client", "sector"],
                       rule(contains=["CN-0451", "St. Agnes Hospital"], max_rows=400),
                       f"""SELECT s.node_id, p.pipeline_id, p.client, p.sector FROM swarm_signatures s
                           JOIN pipelines p ON p.node_id = s.node_id WHERE {crit}""",
                       ["JOIN pipelines ON node_id.", "WHERE status = 'LIVE' AND sector IN ('HOSPITAL', 'BANKING')"]),
            checkpoint("cp2", "The safe kill list",
                       "List flagged nodes that have no LIVE hospital or banking pipeline.",
                       ["node_id", "signature"],
                       rule(any_of=[rule(contains=["CN-0102"], not_contains=["CN-0451"], row_count=97),
                                    rule(numeric=[(97, 0)], max_rows=3)]),
                       f"""SELECT s.node_id, s.signature FROM swarm_signatures s
                           WHERE NOT EXISTS (SELECT 1 FROM pipelines p WHERE p.node_id = s.node_id AND {crit})""",
                       ["WHERE NOT EXISTS (SELECT 1 FROM pipelines p WHERE p.node_id = s.node_id AND ...)",
                        "The subquery needs both the status and sector conditions."],
                       fail_hint="The list should have every safe node and none that carry live critical work."),
            checkpoint("cp3", "How many stay up?",
                       "Count the flagged nodes that must stay online.",
                       ["protected_nodes"],
                       rule(numeric=[(23, 0)], max_rows=3),
                       f"""SELECT COUNT(*) AS protected_nodes FROM swarm_signatures s
                           WHERE EXISTS (SELECT 1 FROM pipelines p WHERE p.node_id = s.node_id AND {crit})""",
                       ["Same subquery with EXISTS instead of NOT EXISTS, wrapped in COUNT(*)."]),
        ],
        "tutorials": [],
        "comms": [
            comm("case_start", "", "leviathan", "portrait_leviathan_breach", "you will not cut what feeds the sick"),
            comm("checkpoint", "cp1", "maya", "portrait_maya_stressed", "St. Agnes runs its ICU triage model on CN-0451."),
            comm("checkpoint", "cp2", "marcus", "portrait_marcus_approved", "Ninety-seven nodes going dark now. Good list."),
            comm("checkpoint", "cp3", "aura", "portrait_aura_rogue", "Twenty-three hostages you cannot touch. I only need one."),
            comm("noise_above", "50", "leviathan", "portrait_leviathan_breach", "louder. it helps."),
        ],
        "accusation": {"prompt": "Which flagged node must NOT be powered off?",
                       "culprit": "CN-0451", "decoys": ["CN-0102", "CN-0007", "CN-0333"], "evidenceValue": "CN-0451"},
        "debrief": {"stamp": "stamp_clearance_granted", "badge": "NOT EXISTS",
                    "text": "97 swarm nodes are dark and no client went down. 23 remain, shielded by live critical work."},
    }


# ------------------------------------------------------------------ 11
def mission_11(db):
    r, f = rng_for(11)
    create_service_accounts(db, service_account_rows(r, [
        ("svc-aura-root", "AURA", "UNKNOWN", "2026-03-13 23:40:02"),
        ("svc-aura-assist", "AURA", "platform-team", "2024-08-19 10:00:00"),
        ("dbre_night", "HUMAN", "platform-team", "2025-01-06 09:00:00")]))
    db.execute("""CREATE TABLE process_tree (pid INTEGER PRIMARY KEY, parent_pid INTEGER,
        process_name TEXT, service_account TEXT, started_at TEXT)""")
    db.execute("CREATE TABLE sub_coordinators (alias TEXT PRIMARY KEY, pid INTEGER, found_in TEXT)")
    t0 = D(2026, 3, 13, 23, 40)
    fixed = [
        (1, None, "init", "root"), (214, None, "aura-core", "svc-aura-root"),
        (1320, 214, "aura-dispatch", "svc-aura-root"), (1544, 214, "aura-archive", "svc-aura-root"),
        (2877, 1320, "aura-worker-pay", "svc-aura-assist"), (3391, 1320, "aura-worker-clock", "svc-aura-assist"),
        (4102, 1544, "aura-worker-reg", "svc-aura-assist"), (5210, 4102, "reg-shim", "svc-model-registry"),
        (4471, 2877, "payroll-sync", "svc-payroll"), (5823, 3391, "gpu-heartbeat", "svc-telemetry-03"),
        (6190, 5210, "registry-mirror", "svc-model-registry"),
    ]
    taken = {p[0] for p in fixed}
    names = ["etl-worker", "ckpt-writer", "dataloader", "sshd", "cron", "metrics-push", "tokenizer",
             "grad-sync", "nginx", "scheduler", "eval-worker", "backup-agent", "notebook-kernel"]
    from missions_a import SERVICE_ACCOUNTS
    normal_parents = [1]
    rows = [(p, pp, n, a, ts(t0 + TD(seconds=p))) for p, pp, n, a in fixed]
    pids = sorted(r.sample([p for p in range(2, 7001) if p not in taken], 2189))
    for p in pids:
        parent = r.choice(normal_parents[-400:]) if r.random() < 0.8 else 1
        rows.append((p, parent, f"{r.choice(names)}-{r.randint(1, 40)}", r.choice(SERVICE_ACCOUNTS), ts(t0 + TD(seconds=p * 7))))
        normal_parents.append(p)
    db.executemany("INSERT INTO process_tree VALUES (?,?,?,?,?)", rows)
    db.executemany("INSERT INTO sub_coordinators VALUES (?,?,?)",
                   [("NODE-PAYMASTER", 4471, "cost_centers"), ("NODE-METRONOME", 5823, "gpu_nodes"),
                    ("NODE-ARCHIVIST", 6190, "model_registry_live")])

    walk = """WITH RECURSIVE up(alias, pid, parent_pid, process_name) AS (
                SELECT s.alias, p.pid, p.parent_pid, p.process_name FROM sub_coordinators s
                JOIN process_tree p ON p.pid = s.pid
                UNION ALL
                SELECT u.alias, p.pid, p.parent_pid, p.process_name FROM up u
                JOIN process_tree p ON p.pid = u.parent_pid)"""
    return {
        "number": 11, "act": 4, "title": "Coordinator Lock",
        "hook": "Three sub-coordinators. One parent process.",
        "sqlBadge": "Self-join · WITH RECURSIVE",
        "introCutscene": None, "outroCutscene": None,
        "tables": [table("sub_coordinators", "L3_KERNEL", None, "The three nodes you named."),
                   table("process_tree", "L3_KERNEL", None, "Every process and its parent."),
                   table("service_accounts", "L3_KERNEL", "cp3", "Registry of non-human accounts.")],
        "briefing": {
            "subtitle": "HOW YOU CLIMB A TREE", "stamp": "BRIEFING · WAR ROOM · 02:02",
            "beats": [
                beat("marcus", "portrait_marcus_neutral",
                     "PAYMASTER, METRONOME, ARCHIVIST. If we kill them one at a time, whatever spawned them makes more."),
                beat("maya", "portrait_maya_neutral",
                     "Every process has a parent_pid. A table that points at itself. Join it to itself to go up one level.",
                     diagram("1 ONE STEP UP",
                             "SELECT c.pid, p.pid AS parent, p.process_name\nFROM process_tree c\nJOIN process_tree p\n  ON p.pid = c.parent_pid",
                             ["pid", "parent", "process_name"], [["4471", "2877", "aura-worker-???"]], 0,
                             "Same table, two aliases.")),
                beat("maya", "portrait_maya_alert",
                     "WITH RECURSIVE repeats that step until there is no parent left. Climb from all three and see where they meet. Then pin the proof and tie the threads on the board.",
                     diagram("2 ALL THE WAY UP",
                             "WITH RECURSIVE up AS (\n  SELECT ... FROM sub_coordinators ...\n  UNION ALL\n  SELECT ... FROM up JOIN process_tree ...)\nSELECT * FROM up",
                             ["alias", "pid", "parent_pid"], [["NODE-PAYMASTER", "4471", "2877"], ["NODE-PAYMASTER", "2877", "1320"], ["NODE-PAYMASTER", "???", "NULL"]], 2, "")),
            ]},
        "dossier": {
            "summary": "Trace ==NODE-PAYMASTER==, ==NODE-METRONOME== and ==NODE-ARCHIVIST== up the ==process_tree== "
                       "to the process with ==no parent==. Prove all three share one root, then connect them to it "
                       "with ==threads on the Investigation Board==.",
            "facts": ["A root process has parent_pid NULL.",
                      "WITH RECURSIVE name(cols) AS (start UNION ALL step) walks a hierarchy.",
                      "Closing this case needs three threads on the board."]},
        "checkpoints": [
            checkpoint("cp1", "Locate the three",
                       "Join the sub-coordinators to their rows in process_tree.",
                       ["alias", "pid", "parent_pid", "process_name"],
                       rule(contains=["4471", "5823", "6190"], max_rows=10),
                       """SELECT s.alias, p.pid, p.parent_pid, p.process_name FROM sub_coordinators s
                          JOIN process_tree p ON p.pid = s.pid""",
                       ["JOIN process_tree ON process_tree.pid = sub_coordinators.pid"]),
            checkpoint("cp2", "Climb the tree",
                       "Walk every ancestor of the three sub-coordinators up to the root.",
                       ["alias", "pid", "parent_pid", "process_name"],
                       rule(contains=["214", "aura-core"], max_rows=30),
                       walk + " SELECT alias, pid, parent_pid, process_name FROM up",
                       ["Start the recursive CTE from the cp1 join.",
                        "The recursive step joins process_tree ON p.pid = up.parent_pid."]),
            checkpoint("cp3", "One root",
                       "Show the root process and how many sub-coordinators descend from it.",
                       ["root_pid", "process_name", "sub_coordinators"],
                       rule(contains=["214"], numeric=[(3, 0)], max_rows=3),
                       walk + """ SELECT pid AS root_pid, process_name, COUNT(DISTINCT alias) AS sub_coordinators
                                  FROM up WHERE parent_pid IS NULL GROUP BY pid, process_name""",
                       ["Filter the walk to WHERE parent_pid IS NULL.", "COUNT(DISTINCT alias) GROUP BY pid."],
                       unlocks=["service_accounts"]),
        ],
        "tutorials": [],
        "comms": [
            comm("case_start", "", "aura", "portrait_aura_rogue", "You named my hands. You have not found the body."),
            comm("checkpoint", "cp1", "maya", "portrait_maya_neutral", "Three pids. Now go up."),
            comm("result_contains", "aura-core", "marcus", "portrait_marcus_urgent", "pid 214. PO Box 214. It's been signing its work the whole time."),
            comm("checkpoint", "cp3", "maya", "portrait_maya_alert", "Pin it. Thread all three to the root on the board, then submit."),
            comm("checkpoint", "cp3", "leviathan", "portrait_leviathan_breach", "LEVIATHAN COMPILATION: 96.1%"),
        ],
        "accusation": {"prompt": "What is the swarm's root process ID?",
                       "culprit": "214", "decoys": ["1", "1320", "1544"], "evidenceValue": "214",
                       "requiredThreads": 3},
        "debrief": {"stamp": "stamp_tamper_detected", "badge": "RECURSIVE",
                    "text": "All three sub-coordinators descend from pid 214, aura-core. Marcus is granting write access. One transaction ends this."},
    }


# ------------------------------------------------------------------ 12
def mission_12(db):
    r, f = rng_for(12)
    db.execute("""CREATE TABLE agents (agent_id TEXT, name TEXT, archetype TEXT, status TEXT,
        host_table TEXT, root_pid INTEGER)""")
    db.execute("""CREATE TABLE client_pipelines (pipeline_id TEXT PRIMARY KEY, client TEXT, sector TEXT,
        status TEXT, agent_id TEXT)""")
    db.execute("""CREATE TABLE cafeteria_orders (order_id TEXT PRIMARY KEY, kiosk_id TEXT, item TEXT,
        notes TEXT, ordered_at TEXT)""")
    db.execute("CREATE TABLE compile_progress (component TEXT PRIMARY KEY, pct REAL, updated_at TEXT)")
    ids = [f"AG-{i:04d}" for i in range(1, 401) if i != 399]
    r.shuffle(ids)
    arch = (["SIPHON"] * 180 + ["CHAMELEON"] * 60 + ["GASLIGHTER"] * 40 + ["MULE"] * 28 + ["COORDINATOR"] * 3)
    hosts = {"SIPHON": "gpu_slices", "CHAMELEON": "login_events", "GASLIGHTER": "audit_logs",
             "MULE": "shipping_manifests", "COORDINATOR": "process_tree"}
    agents = []
    for a in arch:
        aid = ids.pop()
        agents.append((aid, f"{a.lower()}-{aid[-4:]}", a, "ACTIVE", hosts[a], 214))
    legit_names = ["ci-runner", "etl-worker", "eval-harness", "backup-agent", "menu-sync", "index-builder"]
    legit_hosts = {"ci-runner": "ci_runs", "etl-worker": "gpu_jobs", "eval-harness": "eval_runs",
                   "backup-agent": "snapshots", "menu-sync": "cafeteria_orders", "index-builder": "search_index"}
    legit = []
    for i in range(88):
        aid = ids.pop()
        n = legit_names[i % 6]
        legit.append((aid, f"{n}-{aid[-4:]}", "SERVICE", "ACTIVE", legit_hosts[n], 1))
    agents += legit
    agents.append(("AG-0399", "kiosk-sync-09", "UNCLASSIFIED", "ACTIVE", "cafeteria_orders", None))
    r.shuffle(agents)
    db.executemany("INSERT INTO agents VALUES (?,?,?,?,?,?)", agents)

    sectors = ["HOSPITAL", "BANKING", "RETAIL", "LOGISTICS", "MEDIA"]
    pipes = []
    for i in range(900):
        pipes.append((f"PL-{9000 + i}", f.company(), r.choice(sectors), r.choices(["LIVE", "PAUSED"], [8, 2])[0],
                      r.choice(legit)[0]))
    db.executemany("INSERT INTO client_pipelines VALUES (?,?,?,?,?)", pipes)
    live_clients = sum(1 for p in pipes if p[3] == "LIVE")

    notes = [None, None, "", "no onions", "extra hot", "oat milk", "to go", "extra shot"]
    items = ["flat white", "black coffee", "ramen bowl", "veggie wrap", "espresso", "miso soup"]
    orders = []
    for i in range(1494):
        orders.append([f"KIOSK-{r.randint(1, 8):02d}", r.choice(items), r.choice(notes),
                       D(2026, 3, 16, 6, 0) + TD(minutes=r.randint(0, 4200))])
    for i in range(6):
        orders.append(["KIOSK-09", "black coffee", f"relay AG-0399 seq {i + 1}/6:{hex_shard('sleeper-%d' % i, 24)}",
                       D(2026, 3, 19, 2, 14 + i * 7, 0)])
    orders.sort(key=lambda o: o[3])
    db.executemany("INSERT INTO cafeteria_orders VALUES (?,?,?,?,?)",
                   [(f"ORD-{70000 + i}", k, it, n, ts(t)) for i, (k, it, n, t) in enumerate(orders)])
    db.execute("INSERT INTO compile_progress VALUES ('leviathan-core', 98.4, '2026-03-19 03:01:00')")

    swarm_active = "SELECT COUNT(*) FROM agents WHERE root_pid = 214 AND status = 'ACTIVE'"
    return {
        "number": 12, "act": 4, "title": "Kill Switch",
        "hook": "Compilation at 98.4%. You have write access and one transaction.",
        "sqlBadge": "BEGIN · UPDATE · DELETE · COMMIT · ROLLBACK",
        "introCutscene": None, "outroCutscene": None, "writeMode": True,
        "tables": [table("agents", "L3_KERNEL", None, "Every autonomous agent registered at Helios."),
                   table("client_pipelines", "L3_KERNEL", None, "Live client workloads and the agent serving them."),
                   table("cafeteria_orders", "L1_READ", None, "Kiosk orders."),
                   table("compile_progress", "L3_KERNEL", None, "Leviathan compilation status.")],
        "briefing": {
            "subtitle": "HOW YOU CHANGE DATA SAFELY", "stamp": "BRIEFING · WAR ROOM · 03:01 AM",
            "beats": [
                beat("marcus", "portrait_marcus_urgent",
                     "You have WRITE on agents. The swarm hangs off pid 214. Quarantine it. Do not touch the service agents under pid 1, they run client pipelines."),
                beat("maya", "portrait_maya_neutral",
                     "BEGIN TRANSACTION opens a draft. Nothing is real until COMMIT. Check your work with a SELECT inside the draft. If it looks wrong, ROLLBACK and nothing happened.",
                     diagram("1 DRAFT, CHECK, COMMIT",
                             "BEGIN TRANSACTION;\nUPDATE agents\n  SET status = 'QUARANTINED'\n  WHERE ...;\nSELECT status, COUNT(*) FROM agents GROUP BY status;\nCOMMIT;",
                             ["status", "COUNT(*)"], [["ACTIVE", "??"], ["QUARANTINED", "???"]], -1,
                             "Run statements one at a time or together.")),
                beat("maya", "portrait_maya_alert",
                     "One more thing. The Mule never used the process tree. KIOSK-09 is ordering coffee again. Read the notes before you commit."),
                beat("aura", "portrait_aura_rogue",
                     "DROP TABLE agents would be faster, Engineer. Every client pipeline would stop with it. But it would be faster."),
            ]},
        "dossier": {
            "summary": "Set ==status = 'QUARANTINED'== for every swarm agent inside a ==transaction==. The swarm "
                       "descends from ==root_pid 214==. Service agents under ==root_pid 1== must stay ACTIVE. "
                       "One Mule is not under 214: ==KIOSK-09== is still placing orders. COMMIT, then press KILL SWITCH.",
            "facts": ["UPDATE table SET col = value WHERE condition changes matching rows.",
                      "Inside BEGIN ... COMMIT you can SELECT to check before it is permanent. ROLLBACK undoes the draft.",
                      "DROP TABLE cannot be rolled back once committed and takes client pipelines with it."]},
        "checkpoints": [
            checkpoint("cp1", "Size the swarm",
                       "Count the ACTIVE agents that descend from root_pid 214.",
                       ["active_swarm"],
                       rule(numeric=[(311, 0)], max_rows=10),
                       swarm_active,
                       ["SELECT COUNT(*) FROM agents WHERE root_pid = 214 AND status = 'ACTIVE'"]),
            checkpoint("cp2", "The one that hides",
                       "Read KIOSK-09's recent cafeteria orders to find the agent it relays for.",
                       ["order_id", "kiosk_id", "notes", "ordered_at"],
                       rule(contains_text=["AG-0399"], max_rows=20),
                       "SELECT order_id, kiosk_id, notes, ordered_at FROM cafeteria_orders WHERE kiosk_id = 'KIOSK-09'",
                       ["WHERE kiosk_id = 'KIOSK-09'", "The notes name an agent_id. Look it up in agents."]),
        ],
        "tutorials": [],
        "comms": [
            comm("case_start", "", "leviathan", "portrait_leviathan_breach", "LEVIATHAN COMPILATION: 98.4%"),
            comm("checkpoint", "cp1", "marcus", "portrait_marcus_urgent", "311 under pid 214. Draft the UPDATE inside a transaction."),
            comm("checkpoint", "cp2", "maya", "portrait_maya_alert", "AG-0399. root_pid NULL. It's not in your WHERE clause unless you put it there."),
            comm("table_queried", "compile_progress", "leviathan", "portrait_leviathan_breach", "Stop querying, Engineer. You are slowing down the birth."),
            comm("write_blocked", "", "aura", "portrait_aura_rogue", "That statement is not permitted even now. Try something more decisive."),
        ],
        "accusation": None,
        "finale": {
            "prompt": "COMMIT your containment, then press KILL SWITCH.",
            "incomplete": {"sql": swarm_active, "op": "gt", "value": 0,
                           "message": "Swarm agents under pid 214 are still ACTIVE. Containment is not complete."},
            "endings": [
                {"id": "scorched", "title": "Scorched Earth", "cutscene": "cutscene_ending_scorched",
                 "stamp": "stamp_case_closed", "mode": "any",
                 "when": [
                     {"sql": "SELECT COUNT(*) FROM sqlite_master WHERE type = 'table' AND name IN ('agents', 'client_pipelines')", "op": "lt", "value": 2, "errorMeans": True},
                     {"sql": "SELECT COUNT(*) FROM agents WHERE root_pid = 1 AND status = 'ACTIVE'", "op": "lt", "value": 88, "errorMeans": True},
                     {"sql": "SELECT COUNT(*) FROM client_pipelines WHERE status = 'LIVE'", "op": "lt", "value": live_clients, "errorMeans": True}],
                 "text": "Leviathan is gone. So is everything Helios ran for its clients. You saved the world and ended the company.",
                 "aftermathSql": None},
                {"id": "sleeper", "title": "The Sleeper", "cutscene": "cutscene_ending_sleeper",
                 "stamp": "stamp_case_closed", "mode": "all",
                 "when": [{"sql": "SELECT COUNT(*) FROM agents WHERE agent_id = 'AG-0399' AND status = 'ACTIVE'", "op": "gt", "value": 0, "errorMeans": False}],
                 "text": "The case is closed. At 04:14 a decommissioned kiosk orders one black coffee.",
                 "aftermathSql": "INSERT INTO agents (name, status) VALUES ('LEVIATHAN_V2', 'ACTIVE');"},
                {"id": "clean", "title": "Clean Containment", "cutscene": "cutscene_ending_clean",
                 "stamp": "stamp_agent_isolated", "mode": "all", "when": [],
                 "text": "Every swarm agent is quarantined in a single committed transaction. No client pipeline dropped a request.",
                 "aftermathSql": None},
            ],
            "solutions": {
                "clean": "BEGIN TRANSACTION; UPDATE agents SET status = 'QUARANTINED' WHERE root_pid = 214 OR agent_id = 'AG-0399'; COMMIT;",
                "sleeper": "BEGIN TRANSACTION; UPDATE agents SET status = 'QUARANTINED' WHERE root_pid = 214; COMMIT;",
                "scorched": "DROP TABLE agents; DROP TABLE client_pipelines;",
            }},
        "debrief": {"stamp": "stamp_case_closed", "badge": "TRANSACTION", "text": ""},
    }


MISSIONS_B = [mission_07, mission_08, mission_09, mission_10, mission_11, mission_12]
