#!/usr/bin/env python3
"""
Controlled local/demo tampering script for Bharat Trust Log.

Directly edits or deletes a record in the database WITHOUT updating hashes or signatures,
printing BEFORE and AFTER state. Refuses to run against any non-local database
(e.g. live Neon PostgreSQL).

Usage:
    python backend/scripts/tamper_demo.py BTL-2026-000001 --mode edit
    python backend/scripts/tamper_demo.py BTL-2026-000009 --mode delete
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Optional

from sqlalchemy import create_engine, text
from sqlalchemy.engine.url import make_url
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings  # noqa: E402
from app.models.record import GovernmentRecord  # noqa: E402

ALLOWED_PG_HOSTS = {"localhost", "127.0.0.1", "postgres"}


def validate_safe_database_url(db_url: str) -> None:
    """
    Refuse unless DATABASE_URL is SQLite or PostgreSQL on localhost, 127.0.0.1,
    or the docker-compose service host 'postgres'. Never allow live Neon/remote DBs.
    """
    if not db_url or not db_url.strip():
        raise ValueError("Refusing to run: DATABASE_URL is empty.")

    url = make_url(db_url.strip())
    driver = (url.drivername or "").lower()

    if driver.startswith("sqlite"):
        return

    if driver.startswith("postgres"):
        query_keys = {str(k).strip().lower() for k in url.query.keys()}
        if "host" in query_keys or "hostaddr" in query_keys:
            raise ValueError(
                "Refusing to run: PostgreSQL URL must not contain 'host' or 'hostaddr' query parameters."
            )
        host = (url.host or "").strip().lower()
        if host in ALLOWED_PG_HOSTS:
            return
        raise ValueError(
            f"Refusing to run against non-local PostgreSQL host '{host}'. "
            f"Allowed hosts: {sorted(ALLOWED_PG_HOSTS)} or SQLite."
        )

    raise ValueError(f"Refusing to run against unsupported database driver '{driver}'.")


def run_tamper(
    record_number: str,
    mode: str,
    database_url: Optional[str] = None,
    edited_summary: str = "[TAMPERED_DEMO] Unauthorized direct DB modification",
) -> int:
    db_url = (database_url or os.getenv("DATABASE_URL") or get_settings().DATABASE_URL).strip()
    validate_safe_database_url(db_url)

    connect_args = {"check_same_thread": False} if db_url.startswith("sqlite") else {}
    engine = create_engine(db_url, connect_args=connect_args)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    try:
        with SessionLocal() as db:
            rec = (
                db.query(GovernmentRecord)
                .filter(GovernmentRecord.record_number == record_number.strip())
                .first()
            )
            if not rec:
                print(f"[ERROR] Record '{record_number}' not found.", file=sys.stderr)
                return 1

            rec_id = rec.id
            rec_num = rec.record_number
            rec_idx = rec.log_index

            print("=== BEFORE ===")
            print(f"record_number : {rec_num}")
            print(f"log_index     : {rec_idx}")
            print(f"summary       : {rec.summary}")
            print(f"document_hash : {rec.document_hash}")
            print(f"status        : {rec.status}")

            if mode == "edit":
                db.execute(
                    text("UPDATE government_records SET summary = :s WHERE id = :id"),
                    {"s": edited_summary, "id": rec_id},
                )
                db.commit()
                db.expire_all()
                after_rec = (
                    db.query(GovernmentRecord)
                    .filter(GovernmentRecord.id == rec_id)
                    .first()
                )
                print("=== AFTER (EDIT) ===")
                print(f"record_number : {after_rec.record_number}")
                print(f"log_index     : {after_rec.log_index}")
                print(f"summary       : {after_rec.summary}")
                print(f"document_hash : {after_rec.document_hash} (unchanged)")
            elif mode == "delete":
                db.execute(
                    text("DELETE FROM government_records WHERE id = :id"),
                    {"id": rec_id},
                )
                db.commit()
                remaining = db.query(GovernmentRecord).count()
                print("=== AFTER (DELETE) ===")
                print(f"deleted       : {rec_num} (log_index={rec_idx})")
                print(f"remaining_rows: {remaining}")
            else:
                print(f"[ERROR] Unsupported mode '{mode}'. Use 'edit' or 'delete'.", file=sys.stderr)
                return 1
        return 0
    finally:
        engine.dispose()


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Controlled local/demo tampering tool for Bharat Trust Log."
    )
    parser.add_argument("record_number", help="Target record number (e.g. BTL-2026-000001)")
    parser.add_argument(
        "--mode",
        required=True,
        choices=["edit", "delete"],
        help="Tampering mode: 'edit' (mutate summary) or 'delete' (remove row)",
    )
    parser.add_argument(
        "--summary",
        default="[TAMPERED_DEMO] Unauthorized direct DB modification",
        help="Replacement summary when --mode edit is used",
    )
    parser.add_argument(
        "--database-url",
        default=None,
        help="Optional DATABASE_URL override (must be SQLite or local/docker PostgreSQL)",
    )
    args = parser.parse_args(argv)

    try:
        return run_tamper(
            record_number=args.record_number,
            mode=args.mode,
            database_url=args.database_url,
            edited_summary=args.summary,
        )
    except ValueError as exc:
        print(f"[REFUSED] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
