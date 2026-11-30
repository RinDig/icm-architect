#!/usr/bin/env python3
"""Write a synthetic ops-notes vault: python3 make_vault.py DEST COUNT"""
import random, sys, pathlib
random.seed(1); root = pathlib.Path(sys.argv[1]); n = int(sys.argv[2])
topics = ["postgres", "nginx", "kafka", "oauth", "docker", "terraform", "redis", "cron", "backup", "dns"]
errs = ["connection refused", "permission denied", "timeout", "OOM killed", "certificate expired"]
for i in range(n):
    t = random.choice(topics); e = random.choice(errs); d = root / t; d.mkdir(parents=True, exist_ok=True)
    body = "\n".join(f"Line {j}: checked {t} dashboards, nothing unusual, ticket {random.randint(1000, 9999)}." for j in range(random.choice([5, 40, 90])))
    (d / f"{t}-incident-{i:04d}.md").write_text(
        f"---\ntitle: {t} incident {i}\ndescription: {t} failed with {e}\nstatus: closed\n---\n# {t} incident {i}\n\n## Symptom\n{e} on host-{i % 37}\n\n## Notes\n{body}\n\n## Fix\nRestarted {t} on host-{i % 37}.\n")
(root / "postgres" / "postgres-incident-wraparound.md").write_text(
    "---\ntitle: orders db froze\nstatus: closed\n---\n# orders db froze\n\n## Symptom\nWrites to the orders table stopped; logs said database is not accepting commands to avoid wraparound data loss.\n\n## Fix\nRan `VACUUM FREEZE orders;` in single-user mode, then set autovacuum_freeze_max_age to 1500000000. Owner: Priya on the data team.\n")
