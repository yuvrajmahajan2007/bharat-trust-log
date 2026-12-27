"""
Reproducible Sprint 5 Performance Benchmark for Bharat Trust Log.
Runs against an isolated temporary SQLite database (never modifies live demo DB)
and optionally measures read-only live HTTP endpoints on 127.0.0.1:8000.
"""
import concurrent.futures
import json
import os
import statistics
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import httpx
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base, get_db
from app.main import app as authority_app
from app.services.auth import ROLE_AUDITOR, ROLE_ISSUING_OFFICER
from app.services.checkpoint import canonical_checkpoint_payload, verify_checkpoint_signature
from app.services.crypto import sha256_hex, sign_digest_hex
from app.services.merkle import compute_merkle_root, get_inclusion_proof, verify_inclusion_proof
from tests.auth_helpers import create_user_and_login
from witness.crypto import sign_witness_receipt, verify_witness_receipt


def _stats(samples_ms: list[float]) -> dict:
    ordered = sorted(samples_ms)
    p95_idx = min(len(ordered) - 1, int(0.95 * len(ordered)))
    return {
        "n": len(ordered),
        "min_ms": round(ordered[0], 3),
        "median_ms": round(statistics.median(ordered), 3),
        "p95_ms": round(ordered[p95_idx], 3),
        "max_ms": round(ordered[-1], 3),
    }


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        db_path = Path(tmp) / "bench.db"
        engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        Base.metadata.create_all(bind=engine)

        def override_db():
            db = SessionLocal()
            try:
                yield db
            finally:
                db.close()

        authority_app.dependency_overrides[get_db] = override_db
        try:
            with TestClient(authority_app) as client:
                off_hdrs = create_user_and_login(
                    client, SessionLocal, "bench.off", "Revenue", ROLE_ISSUING_OFFICER
                )
                aud_hdrs = create_user_and_login(
                    client, SessionLocal, "bench.aud", "Revenue", ROLE_AUDITOR
                )

                rec_nums = []
                for i in range(9):
                    r = client.post(
                        "/api/v1/records",
                        headers=off_hdrs,
                        json={
                            "title": f"Benchmark Synthetic Record #{i+1}",
                            "department": "Revenue",
                            "category": "Certificate",
                            "issued_by": "Bench Officer",
                            "summary": f"Synthetic benchmark record #{i+1}.",
                        },
                    )
                    assert r.status_code == 201
                    rec_nums.append(r.json()["record_number"])

                client.post("/api/v1/checkpoints/sync", headers=aud_hdrs)

                # 1. Record verification latency (in-process TestClient, N=30)
                verify_ms = []
                for i in range(30):
                    t0 = time.perf_counter()
                    resp = client.post("/api/v1/verify", json={"record_number": rec_nums[i % 9]})
                    t1 = time.perf_counter()
                    assert resp.status_code == 200
                    verify_ms.append((t1 - t0) * 1000.0)

                # 2. Proof-bundle generation latency (in-process TestClient, N=30)
                bundle_ms = []
                for i in range(30):
                    t0 = time.perf_counter()
                    resp = client.get(f"/api/v1/records/{rec_nums[i % 9]}/proof-bundle", headers=off_hdrs)
                    t1 = time.perf_counter()
                    assert resp.status_code == 200
                    bundle_ms.append((t1 - t0) * 1000.0)

                # 3. Merkle inclusion proof verification (64 leaves, N=100)
                leaves_64 = [sha256_hex(f"leaf-{i}") for i in range(64)]
                root_64 = compute_merkle_root(leaves_64)
                proof_64 = get_inclusion_proof(leaves_64, 37)
                merkle_ms = []
                for _ in range(100):
                    t0 = time.perf_counter()
                    ok = verify_inclusion_proof(leaves_64[37], proof_64, root_64, index=37, tree_size=64)
                    t1 = time.perf_counter()
                    assert ok
                    merkle_ms.append((t1 - t0) * 1000.0)

                # 4. Checkpoint + Witness receipt Ed25519 verification (N=100)
                ts = datetime.now(timezone.utc).isoformat()
                cp_hash = sha256_hex(canonical_checkpoint_payload("bench-log", 1, 64, root_64, ts))
                cp_sig, cp_pub = sign_digest_hex(cp_hash)
                acc_at = datetime.now(timezone.utc).isoformat()
                rec_hash, wit_sig, wit_pub = sign_witness_receipt("bench-log", 1, 64, root_64, cp_hash, acc_at)

                cp_wit_ms = []
                for _ in range(100):
                    t0 = time.perf_counter()
                    ok1 = verify_checkpoint_signature("bench-log", 1, 64, root_64, ts, cp_hash, cp_sig, cp_pub)
                    ok2 = verify_witness_receipt("bench-log", 1, 64, root_64, cp_hash, acc_at, rec_hash, wit_sig, wit_pub)
                    t1 = time.perf_counter()
                    assert ok1 and ok2
                    cp_wit_ms.append((t1 - t0) * 1000.0)
        finally:
            authority_app.dependency_overrides.clear()
            engine.dispose()

    # 5. Live read-only HTTP concurrent requests against running Authority (8 workers, N=40)
    live_concurrent_ms = []
    live_verify_http_ms = []
    live_bundle_http_ms = []
    try:
        with httpx.Client(timeout=5.0) as hc:
            for _ in range(15):
                t0 = time.perf_counter()
                r = hc.post("http://127.0.0.1:8000/api/v1/verify", json={"record_number": "BTL-2026-000001"})
                t1 = time.perf_counter()
                if r.status_code == 200:
                    live_verify_http_ms.append((t1 - t0) * 1000.0)

            for _ in range(15):
                t0 = time.perf_counter()
                r = hc.get("http://127.0.0.1:8000/api/v1/records/BTL-2026-000001/proof-bundle")
                t1 = time.perf_counter()
                if r.status_code == 200:
                    live_bundle_http_ms.append((t1 - t0) * 1000.0)

        def _one_get(_idx: int) -> float:
            t0 = time.perf_counter()
            r = httpx.get("http://127.0.0.1:8000/api/v1/records", timeout=5.0)
            t1 = time.perf_counter()
            assert r.status_code == 200
            return (t1 - t0) * 1000.0

        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            live_concurrent_ms = list(pool.map(_one_get, range(40)))
    except Exception as exc:
        live_concurrent_ms = []
        print(f"Live HTTP benchmark skipped/partial: {exc}")

    report = {
        "measured_at_utc": datetime.now(timezone.utc).isoformat(),
        "isolated_in_process": {
            "record_verify": _stats(verify_ms),
            "proof_bundle_export": _stats(bundle_ms),
            "merkle_inclusion_64_leaves": _stats(merkle_ms),
            "checkpoint_and_witness_receipt_verify": _stats(cp_wit_ms),
        },
        "live_http_readonly": {
            "verify_http": _stats(live_verify_http_ms) if live_verify_http_ms else None,
            "proof_bundle_http": _stats(live_bundle_http_ms) if live_bundle_http_ms else None,
            "concurrent_8workers_40_requests": _stats(live_concurrent_ms) if live_concurrent_ms else None,
        },
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
