#!/usr/bin/env python3
"""Disposable real database restore test; never connects to existing services."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
cfg = json.loads((ROOT / "versions.json").read_text())
engine = cfg["engine"]
prefix = engine.upper()

def run(args: list[str], *, capture: bool = False, timeout: int = 120) -> str:
    process = subprocess.run(args, cwd=ROOT, text=True, stdout=subprocess.PIPE if capture else None,
                             check=True, timeout=timeout)
    return process.stdout.strip() if capture else ""

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--major", required=True, choices=list(cfg["versions"]))
    args = parser.parse_args()
    marker = secrets.token_hex(5)
    container = f"fifoa-{engine}-test-{marker}"
    volume = f"fifoa-{engine}-test-data-{marker}"
    backups = f"fifoa-{engine}-test-backups-{marker}"
    database = f"fifoa_smoke_{marker}"
    password = "Test!" + secrets.token_hex(12)
    image = f"{cfg['image_repository']}:{cfg['versions'][args.major]['version']}-dev"
    try:
        run(["docker", "volume", "create", volume])
        run(["docker", "volume", "create", backups])
        run([
            "docker", "run", "-d", "--name", container, "--network", "none",
            "-e", f"{prefix}_ROOT_PASSWORD={password}",
            "-e", f"{prefix}_DATABASE={database}",
            "-v", f"{volume}:/var/lib/mysql", "-v", f"{backups}:/backups", image,
        ])
        sql = ("CREATE TABLE smoke_products (id INTEGER PRIMARY KEY, name VARCHAR(50));"
               "INSERT INTO smoke_products VALUES (1,'a'),(2,'b'),(3,'c');")
        cli = "mysql" if engine=="mysql" else "mariadb"
        base = ["docker", "exec", "-e", f"MYSQL_PWD={password}",
                container, cli, "-uroot", "--protocol=tcp", "-h127.0.0.1"]
        print(f"Waiting for {engine} {args.major} in {container}...", flush=True)
        last_error = "No readiness response."
        for i in range(90):
            try:
                probe = subprocess.run(base + ["-e", "SELECT 1"], cwd=ROOT,
                                       text=True, capture_output=True, timeout=5)
                if probe.returncode == 0:
                    print("Database ready; starting recovery tests.", flush=True)
                    break
                last_error = probe.stderr.strip() or f"Exit code {probe.returncode}"
            except subprocess.TimeoutExpired:
                last_error = "Readiness query timed out."
            state = subprocess.run(
                ["docker", "inspect", "--format", "{{.State.Status}}", container],
                text=True, capture_output=True, timeout=10,
            )
            if state.returncode or state.stdout.strip() in {"exited", "dead"}:
                raise RuntimeError(f"Test container stopped before readiness: {last_error}")
            if i == 0 or (i + 1) % 10 == 0:
                print(f"Readiness attempt {i + 1}/90: {last_error}", flush=True)
            time.sleep(2)
        else:
            raise RuntimeError(f"Database did not become ready: {last_error}")
        actual = run(base + ["-N", "-e", "SELECT VERSION()"], capture=True)
        if actual.split("-")[0] != cfg["versions"][args.major]["version"]:
            raise RuntimeError(f"Unexpected MySQL version: {actual}")
        empty = run(["docker", "exec", container, "backup"], capture=True)
        run(["docker", "exec", container, "restore", empty, "--yes", "--confirm-db", database])
        run(base + [database, "-e", sql])
        run(base + [database, "-e", "CREATE VIEW smoke_view AS SELECT COUNT(*) AS total FROM smoke_products"])
        run(base + [database, "-e", "CREATE PROCEDURE smoke_total() SELECT COUNT(*) FROM smoke_products"])
        run(base + [database, "-e", "CREATE TRIGGER smoke_upper BEFORE INSERT ON smoke_products FOR EACH ROW SET NEW.name=UPPER(NEW.name)"])
        run(base + [database, "-e", "CREATE EVENT smoke_event ON SCHEDULE EVERY 1 DAY DO DELETE FROM smoke_products WHERE id = -1"])

        filename = run(["docker", "exec", container, "backup"], capture=True)
        if not filename.endswith(".sql.gz"):
            raise RuntimeError("Backup did not return a completed archive.")
        run(base + [database, "-e", "DELETE FROM smoke_products"])
        run(["docker", "exec", container, "restore", filename, "--yes", "--confirm-db", database])
        rows = run(base + [database, "-N", "-e", "SELECT COUNT(*) FROM smoke_products"], capture=True)
        if rows != "3":
            raise RuntimeError(f"Round trip lost data: {rows!r}")
        for kind, table in (("VIEW", "VIEWS"), ("PROCEDURE", "ROUTINES"), ("TRIGGER", "TRIGGERS"), ("EVENT", "EVENTS")):
            field = "ROUTINE_SCHEMA" if kind == "PROCEDURE" else (
                "TRIGGER_SCHEMA" if kind == "TRIGGER" else ("EVENT_SCHEMA" if kind == "EVENT" else "TABLE_SCHEMA")
            )
            result = run(base + ["-N", "-e",
                f"SELECT COUNT(*) FROM information_schema.{table} WHERE {field}='{database}'"], capture=True)
            if not result.isdecimal() or int(result) < 1:
                raise RuntimeError(f"Dump/restore lost a {kind}: {result!r}")
        counted = run(base + [database, "-N", "-e", "SELECT total FROM smoke_view; CALL smoke_total()"], capture=True)
        if counted.splitlines() != ["3", "3"]:
            raise RuntimeError("Restored view or routine produced incorrect results")
        run(base + [database, "-e", "INSERT INTO smoke_products VALUES (4,'mixed')"])
        if run(base + [database, "-N", "-e", "SELECT name FROM smoke_products WHERE id=4"], capture=True) != "MIXED":
            raise RuntimeError("Restored trigger failed")
        run(base + [database, "-e", "DELETE FROM smoke_products WHERE id=4"])
        # Safety: corrupt archive must be rejected without dropping the existing data.
        run(["docker", "exec", container, "python3", "-c",
             "from pathlib import Path; import sys; p=Path('/backups')/sys.argv[1]; p.write_bytes(b'broken')",
             filename])
        result = subprocess.run(["docker", "exec", container, "restore", filename, "--yes", "--confirm-db", database],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if result.returncode == 0:
            raise RuntimeError("Corrupted archive was incorrectly accepted.")
        rows = run(base + [database, "-N", "-e", "SELECT COUNT(*) FROM smoke_products"], capture=True)
        if rows != "3":
            raise RuntimeError("Rejected restore modified database.")
        legacy = run(["docker", "exec", container, "backup", "--legacy"], capture=True)
        if not legacy.endswith(".sql.gz"):
            raise RuntimeError("Historical backup did not produce SQL gzip archive.")
        run(base + [database, "-e", "DELETE FROM smoke_products"])
        run(["docker", "exec", container, "restore", legacy, "--legacy",
             "--legacy-confirm-db", database, "--yes", "--confirm-db", database])
        restored = run(base + [database, "-N", "-e",
                            "SELECT COUNT(*) FROM smoke_products"], capture=True)
        if restored != "3":
            raise RuntimeError("Explicit legacy restore lost rows.")
        # Exercise the same schema-only grants used by a WordPress installation.
        app_db = database + "_wp"
        app_password = secrets.token_hex(24)
        run(base + ["-e", f"CREATE DATABASE `{app_db}`; "
                    f"CREATE USER 'wp_app'@'%' IDENTIFIED BY '{app_password}'; "
                    f"GRANT ALL ON `{app_db}`.* TO 'wp_app'@'%'"])
        app = ["docker", "exec", "-e", "MYSQL_USER=wp_app", "-e",
               f"MYSQL_PASSWORD={app_password}", "-e", f"MYSQL_DATABASE={app_db}", container]
        app_sql = app + ["sh", "-c", 'MYSQL_PWD="$MYSQL_PASSWORD" exec mysql '
                         '-uwp_app -h127.0.0.1 -N "$MYSQL_DATABASE" -e "$1"', "mysql"]
        run(app_sql + ["CREATE TABLE wp_options (id INT PRIMARY KEY, value VARCHAR(40)); "
                       "INSERT INTO wp_options VALUES (1,'Sample article')"])
        for flags in ([], ["--modern"], ["--legacy"]):
            archive = run(app + ["backup", *flags], capture=True)
            run(app_sql + ["DELETE FROM wp_options"])
            legacy_flags = ["--legacy", "--legacy-confirm-db", app_db] if flags == ["--legacy"] else []
            run(app + ["restore", archive, "--yes", "--confirm-db", app_db, *legacy_flags])
            if run(app_sql + ["SELECT value FROM wp_options WHERE id=1"], capture=True) != "Sample article":
                raise RuntimeError("Restricted-account backup/restore lost the application row.")
        print(f"PASS: {engine} {args.major} objects, managed/legacy recovery, corruption, preservation")
    except (RuntimeError, subprocess.SubprocessError, OSError, KeyboardInterrupt):
        # Retain stopped containers until diagnostics have been collected.
        print(f"\n--- Failure diagnostics: {container} ---", file=sys.stderr, flush=True)
        for command in (
            ["docker", "inspect", "--format", "{{json .State}}", container],
            ["docker", "logs", "--tail", "200", container],
        ):
            try:
                subprocess.run(command, timeout=20, check=False)
            except (OSError, subprocess.SubprocessError) as diagnostic_error:
                print(f"Could not collect diagnostic: {diagnostic_error}", file=sys.stderr)
        print("--- End failure diagnostics ---", file=sys.stderr, flush=True)
        raise
    finally:
        subprocess.run(["docker", "rm", "-f", container], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for name in (volume, backups):
            subprocess.run(["docker", "volume", "rm", name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, subprocess.SubprocessError, OSError) as e:
        sys.exit(f"FAIL: {e}")
