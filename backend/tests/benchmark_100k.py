"""
Isolated 100,000-record RFC 9162 Merkle benchmark for Bharat Trust Log.

Uses strictly synthetic in-memory SHA-256 leaf digests. Never connects to,
reads from, or writes to any production or local application database.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import random
import statistics
import sys
import time
import tracemalloc
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.merkle import (  # noqa: E402
    compute_rfc9162_root,
    generate_rfc9162_consistency_proof,
    get_inclusion_proof,
    verify_inclusion_proof,
    verify_rfc9162_consistency_proof,
)


def _stats_ms(samples: list[float]) -> dict:
    ordered = sorted(samples)
    p95_idx = min(len(ordered) - 1, int(0.95 * len(ordered)))
    return {
        "n": len(ordered),
        "min_ms": round(ordered[0], 4),
        "median_ms": round(statistics.median(ordered), 4),
        "p95_ms": round(ordered[p95_idx], 4),
        "max_ms": round(ordered[-1], 4),
    }


def main() -> None:
    total_leaves = 100_000
    first_size = 50_000
    sample_queries = 50
    rng = random.Random(2027)

    tracemalloc.start()

    # 1. Generate 100,000 synthetic leaf digests
    t_gen0 = time.perf_counter()
    leaves = [
        hashlib.sha256(f"btl-synthetic-record-{i}".encode("utf-8")).hexdigest()
        for i in range(total_leaves)
    ]
    t_gen1 = time.perf_counter()

    # 2. 100,000-leaf RFC 9162 tree construction
    t_tree0 = time.perf_counter()
    root_100k = compute_rfc9162_root(leaves)
    t_tree1 = time.perf_counter()

    # 3. 50,000-leaf root for consistency proof
    t_half0 = time.perf_counter()
    root_50k = compute_rfc9162_root(leaves[:first_size])
    t_half1 = time.perf_counter()

    # 4. Inclusion proof generation & verification latency (50 deterministic random indices)
    indices = [rng.randrange(0, total_leaves) for _ in range(sample_queries)]
    gen_ms: list[float] = []
    ver_ms: list[float] = []
    proof_bytes_sizes: list[int] = []
    proof_lengths: list[int] = []

    for idx in indices:
        tg0 = time.perf_counter()
        proof = get_inclusion_proof(leaves, idx)
        tg1 = time.perf_counter()
        gen_ms.append((tg1 - tg0) * 1000.0)

        proof_lengths.append(len(proof))
        proof_bytes_sizes.append(len(json.dumps(proof, separators=(",", ":")).encode("utf-8")))

        tv0 = time.perf_counter()
        ok = verify_inclusion_proof(
            leaves[idx], proof, root_100k, index=idx, tree_size=total_leaves
        )
        tv1 = time.perf_counter()
        assert ok, f"Inclusion proof failed for synthetic index {idx}"
        ver_ms.append((tv1 - tv0) * 1000.0)

    # 5. Consistency proof generation & verification (50,000 -> 100,000)
    tcg0 = time.perf_counter()
    consistency_proof = generate_rfc9162_consistency_proof(leaves, first_size)
    tcg1 = time.perf_counter()

    consistency_ver_ms: list[float] = []
    for _ in range(25):
        tcv0 = time.perf_counter()
        ok_c = verify_rfc9162_consistency_proof(
            first_size, total_leaves, root_50k, root_100k, consistency_proof
        )
        tcv1 = time.perf_counter()
        assert ok_c, "Consistency proof 50,000 -> 100,000 failed"
        consistency_ver_ms.append((tcv1 - tcv0) * 1000.0)

    current_mem, peak_mem = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    report = {
        "measured_at_utc": datetime.now(timezone.utc).isoformat(),
        "scope_note": "Isolated local workstation synthetic in-memory benchmark (not production DB/HTTP).",
        "environment": {
            "python_version": platform.python_version(),
            "platform": platform.platform(),
            "processor": platform.processor(),
            "cpu_count": os.cpu_count(),
        },
        "tree_size": total_leaves,
        "synthetic_leaf_generation_ms": round((t_gen1 - t_gen0) * 1000.0, 3),
        "tree_construction_100k_ms": round((t_tree1 - t_tree0) * 1000.0, 3),
        "tree_construction_50k_ms": round((t_half1 - t_half0) * 1000.0, 3),
        "root_100k": root_100k,
        "inclusion_proof_generation": _stats_ms(gen_ms),
        "inclusion_proof_verification": _stats_ms(ver_ms),
        "inclusion_proof_steps": {
            "min": min(proof_lengths),
            "max": max(proof_lengths),
        },
        "serialized_inclusion_proof_bytes": {
            "min": min(proof_bytes_sizes),
            "median": int(statistics.median(proof_bytes_sizes)),
            "max": max(proof_bytes_sizes),
        },
        "consistency_50k_to_100k": {
            "proof_nodes": len(consistency_proof),
            "serialized_bytes": len(json.dumps(consistency_proof, separators=(",", ":")).encode("utf-8")),
            "generation_ms": round((tcg1 - tcg0) * 1000.0, 3),
            "verification": _stats_ms(consistency_ver_ms),
        },
        "memory_tracemalloc_mb": {
            "current_mb": round(current_mem / (1024 * 1024), 3),
            "peak_mb": round(peak_mem / (1024 * 1024), 3),
        },
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
