"""Prove a same-patch image switch and independent recovery from the personal image."""
import argparse
import json
import os
from pathlib import Path
import secrets
import subprocess
import time
from contextlib import ExitStack

ROOT = Path(__file__).resolve().parents[1]
SQL = 'MYSQL_PWD="$MYSQL_PASSWORD" exec mysql --protocol=TCP -h127.0.0.1 -u"$MYSQL_USER" -N "$MYSQL_DATABASE" -e "$1"'


def docker(*args, env=None):
    return subprocess.check_output(["docker", *args], text=True, env=env).strip()


def drill(spec, repository):
    name = "mysql-interop-" + secrets.token_hex(8)
    env = dict(os.environ, MYSQL_DATABASE="rehearsal", MYSQL_USER="site_user",
               MYSQL_PASSWORD=secrets.token_hex(24), MYSQL_ROOT_PASSWORD=secrets.token_hex(24))
    version = spec["version"]
    candidate = f"{repository}:{version}-dev"

    def sql(statement):
        return docker("exec", name, "sh", "-ec", SQL, "sql", statement)

    def start(image, data):
        docker("run", "-d", "--name", name, "--network=none",
               "-v", data + ":/var/lib/mysql", "-v", backups + ":/backups",
               "-e", "MYSQL_DATABASE", "-e", "MYSQL_USER", "-e", "MYSQL_PASSWORD",
               "-e", "MYSQL_ROOT_PASSWORD", image, env=env)
        for _ in range(120):
            if subprocess.run(["docker", "exec", name, "sh", "-ec", SQL, "sql", "SELECT 1"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
                break
            time.sleep(1)
        if sql("SELECT VERSION()").split("-")[0] != version:
            raise RuntimeError("Unexpected MySQL server version")

    def verify(value):
        if sql("SELECT body FROM articles WHERE id=1") != value:
            raise RuntimeError("Application content mismatch")

    def stop():
        docker("stop", "--time", "90", name)
        docker("rm", name)

    with ExitStack() as cleanup:
        data, backups, fresh = [name + suffix for suffix in ("-data", "-backups", "-fresh")]
        for volume in (data, backups, fresh):
            docker("volume", "create", volume)
            cleanup.callback(subprocess.run, ["docker", "volume", "rm", volume], check=False)
        cleanup.callback(subprocess.run, ["docker", "rm", "-f", name], check=False)
        start(spec["legacy_image"], data)
        sql("CREATE TABLE articles (id INT PRIMARY KEY, body VARCHAR(40)); "
            "INSERT INTO articles VALUES (1,'legacy content')")
        historical = docker("exec", name, "backup")
        managed = docker("exec", name, "backup", "--modern")
        stop()
        start(candidate, data)
        verify("legacy content")
        sql("UPDATE articles SET body='after switch' WHERE id=1")
        current = docker("exec", name, "backup")
        for filename in (managed, current):
            docker("exec", name, "test", "-s", "/backups/" + filename + ".json")
        stop()
        start(candidate, fresh)
        for filename, flags, value in (
            (historical, ["--legacy", "--legacy-confirm-db", "rehearsal"], "legacy content"),
            (managed, [], "legacy content"), (current, [], "after switch"),
        ):
            docker("exec", name, "restore", filename, *flags, "--yes", "--confirm-db", "rehearsal")
            verify(value)
        print(f"PASS MySQL {version}: existing volume, schema user, both producers and both formats")


if __name__ == "__main__":
    matrix = json.loads((ROOT / "versions.json").read_text())
    parser = argparse.ArgumentParser()
    parser.add_argument("--major", required=True, choices=list(matrix["versions"]))
    args = parser.parse_args()
    drill(matrix["versions"][args.major], matrix["image_repository"])
