"""
Pre-flight and HTTPS connectivity validation script for two-host Authority/Witness deployments.
Never logs or prints secrets or private keys.
"""
import os
import sys

import httpx


def main() -> int:
    witness_url = os.getenv("WITNESS_BASE_URL", "").strip().rstrip("/")
    ca_bundle = os.getenv("WITNESS_TLS_CA_BUNDLE", "").strip()
    if not witness_url:
        print("FAIL: WITNESS_BASE_URL is not set.", file=sys.stderr)
        return 1
    if not witness_url.startswith("https://"):
        print("FAIL: Non-local production WITNESS_BASE_URL must start with https://", file=sys.stderr)
        return 1

    verify: str | bool = ca_bundle if ca_bundle else True
    try:
        with httpx.Client(timeout=5.0, verify=verify) as client:
            resp = client.get(f"{witness_url}/health")
            print(f"Witness /health -> HTTP {resp.status_code}: {resp.json()}")
            return 0 if resp.status_code == 200 else 1
    except Exception as exc:
        print(f"FAIL: TLS/HTTPS check failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
