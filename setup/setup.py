#!/usr/bin/env python3
"""setup.py — Python entry point for building the sample data (Linux/macOS).

Equivalent to setup.sh for the local sources:

    python3 setup/setup.py                # local sources only
    python3 setup/setup.py --with-servers # also docker PostgreSQL/MySQL/MinIO

Requires python3 and `jenner` on PATH (override with the JENNER env var).
--with-servers also needs Docker and a jenner built with the `s3` feature.
"""
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JENNER = os.environ.get("JENNER", "jenner")
DATA = os.path.join(ROOT, "data")


def run(cmd, **env):
    e = dict(os.environ)
    e.update(env)
    print("    $ " + " ".join(cmd))
    subprocess.run(cmd, cwd=ROOT, env=e, check=True)


def main():
    os.makedirs(DATA, exist_ok=True)
    print("==> 1/3  Writing canonical CSV extracts (seed.py)")
    run([sys.executable, "setup/seed.py"], FSQL_DATA_DIR=DATA)

    print("==> 2/3  Building local avro/parquet/sqlite sources (Jenner)")
    run([JENNER, "setup/build_files.jenner"])

    if "--with-servers" in sys.argv:
        print("==> 3/3  Starting PostgreSQL / MySQL / MinIO (docker compose)")
        run(["docker", "compose", "-f", "setup/docker-compose.yml", "up", "-d"])
        print("    waiting ~20s for databases to become healthy...")
        time.sleep(20)
        print("    loading subjects->PostgreSQL, labs->MySQL, ae->MinIO/S3")
        run([JENNER, "setup/load_servers.jenner"],
            JENNER_S3_ENDPOINT=os.environ.get(
                "JENNER_S3_ENDPOINT", "http://localhost:9000"),
            AWS_ACCESS_KEY_ID=os.environ.get("AWS_ACCESS_KEY_ID", "minioadmin"),
            AWS_SECRET_ACCESS_KEY=os.environ.get(
                "AWS_SECRET_ACCESS_KEY", "minioadmin"))
    else:
        print("==> 3/3  Skipping servers (use --with-servers to include them)")

    print("\nDone. Data is in %s" % DATA)
    print("Open the notebooks under notebooks/en (or a language under i18n/).")


if __name__ == "__main__":
    main()
