"""
Independently reproducible validation runner for external PostgreSQL 16 / two-host environments.
Does NOT touch live SQLite demo databases (bharat_trust_log.db or witness/witness.db).
"""
import os
import subprocess
import sys
from pathlib import Path


def main() -> int:
    pg_url = os.getenv("TEST_POSTGRES_URL", "").strip()
    if not pg_url:
        print("SKIP/BLOCKED: Set TEST_POSTGRES_URL to an isolated PostgreSQL 16 database first.", file=sys.stderr)
        return 2

    backend_dir = Path(__file__).resolve().parent.parent / "backend"
    py = sys.executable
    cmd = [py, "-m", "pytest", "-v"]
    print(f"Running full pytest suite against isolated TEST_POSTGRES_URL in {backend_dir}...")
    return subprocess.call(cmd, cwd=str(backend_dir))


if __name__ == "__main__":
    raise SystemExit(main())
