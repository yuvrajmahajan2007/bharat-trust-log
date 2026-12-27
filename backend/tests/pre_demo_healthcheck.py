"""
Non-destructive Pre-Demo Health-Check for Bharat Trust Log (Sprint 6).

Verifies live Frontend, Authority API, Independent Witness, database integrity,
record count (9), signed checkpoint validity, Witness receipt validity,
and offline proof-bundle readiness without mutating any data.
"""
import json
import sys
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.checkpoint import verify_checkpoint_signature
from witness.crypto import verify_witness_receipt


def main() -> int:
    checks: list[dict] = []
    ok_all = True

    def record(name: str, passed: bool, detail: str) -> None:
        nonlocal ok_all
        if not passed:
            ok_all = False
        checks.append({"check": name, "status": "PASS" if passed else "FAIL", "detail": detail})

    with httpx.Client(timeout=8.0) as client:
        # 1. Frontend routes
        routes = ["/", "/verify", "/auditor", "/department", "/history", "/about", "/login"]
        route_statuses = {}
        for route in routes:
            try:
                r = client.get(f"http://localhost:3000{route}")
                route_statuses[route] = r.status_code
            except Exception as exc:
                route_statuses[route] = f"ERR:{exc}"
        all_routes_ok = all(v == 200 for v in route_statuses.values())
        record("frontend_routes", all_routes_ok, f"HTTP statuses: {route_statuses}")

        # 2. Authority API health
        try:
            r = client.get("http://127.0.0.1:8000/api/v1/health")
            auth_ok = r.status_code == 200 and r.json().get("status") == "healthy"
            record("authority_health", auth_ok, f"status={r.status_code}, body={r.text[:160]}")
        except Exception as exc:
            record("authority_health", False, str(exc))

        # 3. Witness health
        try:
            r = client.get("http://127.0.0.1:8001/health")
            wit_ok = r.status_code == 200 and r.json().get("status") == "healthy"
            record("witness_health", wit_ok, f"status={r.status_code}, body={r.text[:160]}")
        except Exception as exc:
            record("witness_health", False, str(exc))

        # 4. Audit summary, DB integrity, record count, checkpoint & witness receipt
        try:
            r = client.get("http://127.0.0.1:8000/api/v1/audit/summary")
            summary = r.json()
            total_records = summary.get("total_records")
            integrity_status = summary.get("integrity_status")
            witness_health = summary.get("witness_health")
            witness_receipt_verified = summary.get("witness_receipt_verified")
            pending_q = summary.get("pending_queue_count")
            failed_q = summary.get("failed_queue_count")

            record(
                "database_integrity_and_count",
                total_records == 9 and integrity_status == "HEALTHY",
                f"total_records={total_records}, integrity_status={integrity_status}",
            )
            record(
                "witness_telemetry_and_queues",
                witness_health == "ONLINE"
                and witness_receipt_verified is True
                and pending_q == 0
                and failed_q == 0,
                f"witness_health={witness_health}, receipt_verified={witness_receipt_verified}, pending={pending_q}, failed={failed_q}",
            )

            cp = summary.get("latest_authority_checkpoint") or {}
            cp_sig_ok = bool(cp) and verify_checkpoint_signature(
                log_id=cp["log_id"],
                checkpoint_seq=cp["checkpoint_seq"],
                tree_size=cp["tree_size"],
                merkle_root=cp["merkle_root"],
                timestamp=cp["timestamp"],
                checkpoint_hash=cp["checkpoint_hash"],
                signature_hex=cp["signature_hex"],
                public_key_hex=cp["public_key_hex"],
            )
            record(
                "signed_checkpoint_validity",
                cp_sig_ok,
                f"seq={cp.get('checkpoint_seq')}, tree_size={cp.get('tree_size')}, valid={cp_sig_ok}",
            )

            wc = summary.get("latest_witnessed_checkpoint") or {}
            wit_sig_ok = bool(wc) and verify_witness_receipt(
                log_id=wc["log_id"],
                checkpoint_seq=wc["checkpoint_seq"],
                tree_size=wc["tree_size"],
                merkle_root=wc["merkle_root"],
                checkpoint_hash=wc["checkpoint_hash"],
                accepted_at=wc["accepted_at"],
                receipt_hash=wc["receipt_hash"],
                witness_signature_hex=wc["witness_signature_hex"],
                witness_public_key_hex=wc["witness_public_key_hex"],
            )
            record(
                "witness_receipt_validity",
                wit_sig_ok,
                f"seq={wc.get('checkpoint_seq')}, tree_size={wc.get('tree_size')}, valid={wit_sig_ok}",
            )
        except Exception as exc:
            record("audit_summary_checks", False, str(exc))

        # 5. Offline proof-bundle readiness & public redaction
        try:
            pb = client.get("http://127.0.0.1:8000/api/v1/records/BTL-2026-000001/proof-bundle")
            pb_json = pb.json()
            has_sections = all(
                k in pb_json
                for k in ("bundle_version", "canonical_payload", "document_hash", "signature_hex", "merkle_proof", "checkpoint", "witness_receipt")
            )
            recs = client.get("http://127.0.0.1:8000/api/v1/records").json()
            redacted_ok = bool(recs) and all(
                not rec.get("recipient_name") or "*" in str(rec.get("recipient_name")) or rec.get("recipient_name") == "[REDACTED]"
                for rec in recs
            )
            record(
                "offline_bundle_and_privacy",
                pb.status_code == 200 and has_sections and redacted_ok,
                f"bundle_status={pb.status_code}, has_sections={has_sections}, public_redacted={redacted_ok}",
            )
        except Exception as exc:
            record("offline_bundle_and_privacy", False, str(exc))

    print(json.dumps({"overall_ready": ok_all, "checks": checks}, indent=2))
    return 0 if ok_all else 1


if __name__ == "__main__":
    raise SystemExit(main())
