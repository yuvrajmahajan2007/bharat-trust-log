# Sprint 5 — Performance Benchmark Report (INCURSION 2027)

**Project:** Bharat Trust Log — A National Transparency Log for Government Records  
**Benchmark Script:** `backend/tests/benchmark_sprint5.py`  
**Measured At (UTC):** `2026-12-19T06:52:03.130839+00:00`  
**Status:** Reproducible local workstation benchmark (Windows 11, Python 3.11.0, SQLite local DB). Not a production-scale or PostgreSQL cluster benchmark.

---

## 1. Methodology & Environment

- **Isolated In-Process Benchmark (`TestClient` + temporary SQLite DB):**
  - Seeds 9 synthetic records and syncs a signed checkpoint in a disposable `tempfile.TemporaryDirectory()` SQLite database (`bench.db`).
  - Measures `POST /api/v1/verify` (`N=30`), `GET /api/v1/records/{record_number}/proof-bundle` (`N=30`), 64-leaf Merkle inclusion proof verification (`N=100`), and Ed25519 checkpoint + Witness acceptance receipt verification (`N=100`).
- **Live Read-Only HTTP Benchmark (`127.0.0.1:8000`):**
  - Targets the running local Authority uvicorn server against the preserved 9-record demo dataset using read-only endpoints only (`POST /api/v1/verify` `N=15`, `GET /api/v1/records/BTL-2026-000001/proof-bundle` `N=15`, and `ThreadPoolExecutor(max_workers=8)` executing `40` concurrent `GET /api/v1/records` requests).
- **Safety:** Zero writes, resets, or mutations were performed against the live demo SQLite database (`bharat_trust_log.db`) or Witness database (`witness/witness.db`).

---

## 2. Measured Results

### A. Isolated In-Process Benchmarks

| Operation | Sample Size (`n`) | Min (ms) | Median (ms) | p95 (ms) | Max (ms) |
|---|---:|---:|---:|---:|---:|
| Record Verification (`POST /api/v1/verify`) | 30 | 6.286 | 6.911 | 18.383 | 33.013 |
| Proof Bundle Export (`GET /api/v1/records/{id}/proof-bundle`) | 30 | 50.173 | 64.687 | 82.760 | 83.538 |
| Merkle Inclusion Proof Verification (64 leaves) | 100 | 0.018 | 0.020 | 0.021 | 0.049 |
| Checkpoint + Witness Receipt Ed25519 Verify | 100 | 0.347 | 0.695 | 1.039 | 2.129 |

### B. Live Read-Only HTTP Benchmarks (`127.0.0.1:8000`)

| Operation | Sample Size (`n`) | Min (ms) | Median (ms) | p95 (ms) | Max (ms) |
|---|---:|---:|---:|---:|---:|
| Record Verification (`POST /api/v1/verify`) | 15 | 12.040 | 19.911 | 58.740 | 58.740 |
| Proof Bundle Export (`GET .../proof-bundle`) | 15 | 50.493 | 76.140 | 88.478 | 88.478 |
| Concurrent Record Listing (`GET /api/v1/records`, 8 workers) | 40 | 21.314 | 38.407 | 139.132 | 141.050 |

---

## 3. Observations & Bottlenecks

1. **Pure Cryptographic Primitives are Sub-Millisecond:**
   - 64-leaf Merkle inclusion verification takes `0.020 ms` median (`0.021 ms` p95).
   - Dual Ed25519 verification (Authority checkpoint signature + Witness acceptance receipt signature) takes `0.695 ms` median (`1.039 ms` p95).
2. **Proof Bundle Export Overhead (`64.687 ms` in-process, `76.140 ms` live HTTP median):**
   - Proof bundle export currently recomputes Merkle tree / proof structures and queries checkpoints + witness receipts on demand. Under high traffic, caching immutable checkpoint/tree structures or storing precomputed tree layers in PostgreSQL would reduce latency.
3. **Concurrency Ceiling on SQLite:**
   - Single-node SQLite handles read-only concurrency (`8` workers, `40` requests at `38.407 ms` median) without error, but write-heavy concurrency requires PostgreSQL 16 (prepared via Alembic migrations, pending live PostgreSQL 16 instance validation).

---

## 4. Reproducibility Command

```powershell
cd backend
.\.venv\Scripts\python.exe tests\benchmark_sprint5.py
```
