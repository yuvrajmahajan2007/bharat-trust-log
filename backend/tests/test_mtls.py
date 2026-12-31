import hashlib
import http.server
import json
import os
import ssl
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.services.checkpoint import canonical_checkpoint_payload
from app.services.crypto import get_public_key_hex, sha256_hex, sign_digest_hex
from app.services.merkle import compute_merkle_root
from app.services.mtls import (
    build_witness_ssl_context,
    create_witness_httpx_client,
    verify_pem_certificate,
    verify_proxy_forwarded_mtls_headers,
)
from app.services.service_auth import compute_hmac_headers
from witness.app import app as witness_app, get_witness_db
from witness.crypto import get_witness_public_key_hex, verify_witness_receipt
from witness.models import WitnessBase


def _generate_ca_and_leaf(
    tmp_path: Path,
    prefix: str,
    dns_name: str,
    *,
    expired: bool = False,
    ca_cert=None,
    ca_key=None,
):
    now = datetime.now(timezone.utc)
    if ca_cert is None or ca_key is None:
        ca_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        ca_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, f"{prefix}-ca")])
        ca_cert = (
            x509.CertificateBuilder()
            .subject_name(ca_name)
            .issuer_name(ca_name)
            .public_key(ca_key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - timedelta(days=5))
            .not_valid_after(now + timedelta(days=30))
            .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
            .add_extension(
                x509.KeyUsage(
                    digital_signature=False, content_commitment=False,
                    key_encipherment=False, data_encipherment=False, key_agreement=False,
                    key_cert_sign=True, crl_sign=True, encipher_only=False, decipher_only=False,
                ),
                critical=True,
            )
            .add_extension(x509.SubjectKeyIdentifier.from_public_key(ca_key.public_key()), critical=False)
            .sign(ca_key, hashes.SHA256())
        )

    leaf_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    leaf_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, dns_name)])
    nvb = now - timedelta(days=10) if expired else now - timedelta(hours=1)
    nva = now - timedelta(days=1) if expired else now + timedelta(days=7)

    san_entries = [x509.DNSName(dns_name), x509.DNSName("localhost")]
    import ipaddress
    san_entries.append(x509.IPAddress(ipaddress.ip_address("127.0.0.1")))

    leaf_cert = (
        x509.CertificateBuilder()
        .subject_name(leaf_name)
        .issuer_name(ca_cert.subject)
        .public_key(leaf_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(nvb)
        .not_valid_after(nva)
        .add_extension(x509.SubjectAlternativeName(san_entries), critical=False)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True, content_commitment=False,
                key_encipherment=True, data_encipherment=False, key_agreement=False,
                key_cert_sign=False, crl_sign=False, encipher_only=False, decipher_only=False,
            ),
            critical=True,
        )
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(
            x509.ExtendedKeyUsage([x509.ExtendedKeyUsageOID.SERVER_AUTH, x509.ExtendedKeyUsageOID.CLIENT_AUTH]),
            critical=False,
        )
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(leaf_key.public_key()), critical=False)
        .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), critical=False)
        .sign(ca_key, hashes.SHA256())
    )

    ca_path = tmp_path / f"{prefix}_ca.pem"
    cert_path = tmp_path / f"{prefix}_{dns_name}.crt"
    key_path = tmp_path / f"{prefix}_{dns_name}.key"

    ca_path.write_bytes(ca_cert.public_bytes(serialization.Encoding.PEM))
    cert_path.write_bytes(leaf_cert.public_bytes(serialization.Encoding.PEM))
    key_path.write_bytes(
        leaf_key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.TraditionalOpenSSL,
            serialization.NoEncryption(),
        )
    )
    return ca_cert, ca_key, ca_path, cert_path, key_path


def _start_mtls_https_server(server_ctx: ssl.SSLContext, response_payload: dict):
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            _ = self.rfile.read(length)
            body = json.dumps(response_payload).encode("utf-8")
            self.send_response(201)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            body = json.dumps(response_payload).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format, *args):
            pass

    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    httpd.socket = server_ctx.wrap_socket(httpd.socket, server_side=True)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, port


def test_production_mtls_fails_closed_when_missing():
    s = Settings(
        APP_ENV="production",
        WITNESS_BASE_URL="https://witness.example.gov.in",
        WITNESS_SHARED_SECRET="prod-secret",
        WITNESS_TLS_CA_BUNDLE="",
        AUTHORITY_TLS_CERT_PATH="",
        AUTHORITY_TLS_KEY_PATH="",
    )
    try:
        s.get_witness_ssl_context()
        assert False, "Expected ValueError when production mTLS certs are missing"
    except ValueError as exc:
        assert "WITNESS_TLS_CA_BUNDLE" in str(exc)


def test_mtls_handshake_accepts_valid_authority_and_witness_certs(tmp_path: Path):
    ca_cert, ca_key, ca_path, wit_cert, wit_key = _generate_ca_and_leaf(tmp_path, "btl", "witness.local")
    _, _, _, auth_cert, auth_key = _generate_ca_and_leaf(
        tmp_path, "btl", "authority.local", ca_cert=ca_cert, ca_key=ca_key
    )

    server_ctx = build_witness_ssl_context(
        client_ca_bundle_path=str(ca_path),
        server_cert_path=str(wit_cert),
        server_key_path=str(wit_key),
    )
    httpd, port = _start_mtls_https_server(server_ctx, {"status": "ONLINE", "mtls": True})
    try:
        s = Settings(
            APP_ENV="production",
            WITNESS_BASE_URL=f"https://127.0.0.1:{port}",
            WITNESS_MTLS_ENABLED=True,
            WITNESS_TLS_CA_BUNDLE=str(ca_path),
            AUTHORITY_TLS_CERT_PATH=str(auth_cert),
            AUTHORITY_TLS_KEY_PATH=str(auth_key),
            WITNESS_TLS_EXPECTED_IDENTITY="witness.local",
        )
        with create_witness_httpx_client(s, timeout=5.0) as client:
            resp = client.get(f"https://127.0.0.1:{port}/witness/status")
            assert resp.status_code == 200
            assert resp.json()["mtls"] is True
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_mtls_rejects_missing_untrusted_expired_and_wrong_identity(tmp_path: Path):
    ca_cert, ca_key, ca_path, wit_cert, wit_key = _generate_ca_and_leaf(tmp_path, "btl", "witness.local")
    _, _, _, auth_cert, auth_key = _generate_ca_and_leaf(
        tmp_path, "btl", "authority.local", ca_cert=ca_cert, ca_key=ca_key
    )
    # Untrusted CA client cert
    _, _, rogue_ca_path, rogue_cert, rogue_key = _generate_ca_and_leaf(tmp_path, "rogue", "authority.local")
    # Expired client cert signed by trusted CA
    _, _, _, exp_cert, exp_key = _generate_ca_and_leaf(
        tmp_path, "exp", "authority.local", expired=True, ca_cert=ca_cert, ca_key=ca_key
    )

    server_ctx = build_witness_ssl_context(
        client_ca_bundle_path=str(ca_path),
        server_cert_path=str(wit_cert),
        server_key_path=str(wit_key),
    )
    httpd, port = _start_mtls_https_server(server_ctx, {"status": "ONLINE"})
    try:
        # 1. Missing client certificate (server-auth CA only, no client cert)
        no_client_ctx = ssl.create_default_context(ssl.Purpose.SERVER_AUTH, cafile=str(ca_path))
        try:
            with httpx.Client(verify=no_client_ctx, timeout=3.0) as client:
                client.get(f"https://127.0.0.1:{port}/witness/status")
            assert False, "Expected TLS failure when client certificate is missing"
        except (httpx.ConnectError, httpx.ReadError, httpx.RemoteProtocolError, ssl.SSLError):
            pass

        # 2. Untrusted CA client certificate rejected by Witness
        rogue_settings = Settings(
            APP_ENV="development",
            WITNESS_MTLS_ENABLED=True,
            WITNESS_TLS_CA_BUNDLE=str(ca_path),
            AUTHORITY_TLS_CERT_PATH=str(rogue_cert),
            AUTHORITY_TLS_KEY_PATH=str(rogue_key),
        )
        try:
            with create_witness_httpx_client(rogue_settings, timeout=3.0) as client:
                client.get(f"https://127.0.0.1:{port}/witness/status")
            assert False, "Expected TLS failure for untrusted client CA"
        except (httpx.ConnectError, httpx.ReadError, httpx.RemoteProtocolError, ssl.SSLError):
            pass

        # 3. Expired client certificate rejected by Witness
        exp_settings = Settings(
            APP_ENV="development",
            WITNESS_MTLS_ENABLED=True,
            WITNESS_TLS_CA_BUNDLE=str(ca_path),
            AUTHORITY_TLS_CERT_PATH=str(exp_cert),
            AUTHORITY_TLS_KEY_PATH=str(exp_key),
        )
        try:
            with create_witness_httpx_client(exp_settings, timeout=3.0) as client:
                client.get(f"https://127.0.0.1:{port}/witness/status")
            assert False, "Expected TLS failure for expired client cert"
        except (httpx.ConnectError, httpx.ReadError, httpx.RemoteProtocolError, ssl.SSLError):
            pass

        # 4. Wrong server identity rejected by Authority identity check
        wrong_id_settings = Settings(
            APP_ENV="development",
            WITNESS_MTLS_ENABLED=True,
            WITNESS_TLS_CA_BUNDLE=str(ca_path),
            AUTHORITY_TLS_CERT_PATH=str(auth_cert),
            AUTHORITY_TLS_KEY_PATH=str(auth_key),
            WITNESS_TLS_EXPECTED_IDENTITY="other-witness.gov.in",
        )
        try:
            with create_witness_httpx_client(wrong_id_settings, timeout=3.0) as client:
                client.get(f"https://127.0.0.1:{port}/witness/status")
            assert False, "Expected identity mismatch error"
        except ssl.SSLCertVerificationError as exc:
            assert "identity mismatch" in str(exc).lower()

        # 5. X.509 PEM helper also rejects rogue CA & expired certs
        ok_rogue, _ = verify_pem_certificate(rogue_cert.read_bytes(), ca_path.read_bytes(), "authority.local")
        assert ok_rogue is False
        ok_exp, _ = verify_pem_certificate(exp_cert.read_bytes(), ca_path.read_bytes(), "authority.local")
        assert ok_exp is False
        _ = rogue_ca_path
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_witness_proxy_mtls_and_hmac_nonce_enforcement(tmp_path: Path, monkeypatch):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    db_path = tmp_path / "witness_mtls.db"
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    WitnessBase.metadata.create_all(bind=engine)

    def override_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    witness_app.dependency_overrides[get_witness_db] = override_db
    monkeypatch.setenv("WITNESS_ENV", "production")
    monkeypatch.setenv("WITNESS_MTLS_REQUIRED", "true")
    monkeypatch.setenv("WITNESS_TRUST_PROXY_MTLS_HEADERS", "true")
    monkeypatch.setenv("WITNESS_PROXY_SHARED_SECRET", "proxy-secret-xyz")
    monkeypatch.setenv("TRUSTED_AUTHORITY_CERT_IDENTITY", "authority.example.gov.in")
    monkeypatch.setenv("WITNESS_SHARED_SECRET", "hmac-secret-xyz")

    auth_pub = get_public_key_hex()
    monkeypatch.setenv("TRUSTED_AUTHORITY_PUBLIC_KEY_HEX", auth_pub)

    leaf_hash = hashlib.sha256(b"leaf1").hexdigest()
    merkle_root = compute_merkle_root([leaf_hash])
    ts_iso = datetime.now(timezone.utc).isoformat()
    cp_canonical = canonical_checkpoint_payload("mtls-test-log", 1, 1, merkle_root, ts_iso)
    cp_hash = sha256_hex(cp_canonical)
    sig_hex, auth_pub_actual = sign_digest_hex(cp_hash)
    monkeypatch.setenv("TRUSTED_AUTHORITY_PUBLIC_KEY_HEX", auth_pub_actual)
    payload = {
        "log_id": "mtls-test-log",
        "checkpoint_seq": 1,
        "tree_size": 1,
        "merkle_root": merkle_root,
        "timestamp": ts_iso,
        "checkpoint_hash": cp_hash,
        "signature_hex": sig_hex,
        "public_key_hex": auth_pub_actual,
        "signing_key_id": "auth-ed25519-v1",
        "leaf_hashes": [leaf_hash],
    }
    body_bytes = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")

    try:
        with TestClient(witness_app) as client:
            # 1. Spoofed proxy headers without X-BTL-Proxy-Secret rejected (403)
            hmac_hdrs = compute_hmac_headers("hmac-secret-xyz", "POST", "/witness/checkpoints", body_bytes)
            r_spoof = client.post(
                "/witness/checkpoints",
                content=body_bytes,
                headers={
                    **hmac_hdrs,
                    "Content-Type": "application/json",
                    "X-BTL-Client-Cert-Verified": "SUCCESS",
                    "X-BTL-Client-Cert-Identity": "authority.example.gov.in",
                },
            )
            assert r_spoof.status_code == 403

            # 2. Wrong client cert identity rejected even with valid proxy secret (403)
            hmac_hdrs2 = compute_hmac_headers("hmac-secret-xyz", "POST", "/witness/checkpoints", body_bytes)
            r_wrong_id = client.post(
                "/witness/checkpoints",
                content=body_bytes,
                headers={
                    **hmac_hdrs2,
                    "Content-Type": "application/json",
                    "X-BTL-Proxy-Secret": "proxy-secret-xyz",
                    "X-BTL-Client-Cert-Verified": "SUCCESS",
                    "X-BTL-Client-Cert-Identity": "rogue-service.local",
                },
            )
            assert r_wrong_id.status_code == 403

            # 3. Valid mTLS proxy headers + invalid HMAC rejected (401)
            r_bad_hmac = client.post(
                "/witness/checkpoints",
                content=body_bytes,
                headers={
                    "X-BTL-Timestamp": hmac_hdrs2["X-BTL-Timestamp"],
                    "X-BTL-Nonce": "nonce-bad-hmac",
                    "X-BTL-Signature": "00" * 32,
                    "Content-Type": "application/json",
                    "X-BTL-Proxy-Secret": "proxy-secret-xyz",
                    "X-BTL-Client-Cert-Verified": "SUCCESS",
                    "X-BTL-Client-Cert-Identity": "authority.example.gov.in",
                },
            )
            assert r_bad_hmac.status_code == 401

            # 4. Valid mTLS proxy headers + valid HMAC accepted (201) + receipt verified
            hmac_hdrs3 = compute_hmac_headers("hmac-secret-xyz", "POST", "/witness/checkpoints", body_bytes)
            r_ok = client.post(
                "/witness/checkpoints",
                content=body_bytes,
                headers={
                    **hmac_hdrs3,
                    "Content-Type": "application/json",
                    "X-BTL-Proxy-Secret": "proxy-secret-xyz",
                    "X-BTL-Client-Cert-Verified": "SUCCESS",
                    "X-BTL-Client-Cert-Identity": "authority.example.gov.in",
                },
            )
            assert r_ok.status_code == 201, r_ok.text
            data = r_ok.json()
            assert verify_witness_receipt(
                log_id=data["log_id"],
                checkpoint_seq=data["checkpoint_seq"],
                tree_size=data["tree_size"],
                merkle_root=data["merkle_root"],
                checkpoint_hash=data["checkpoint_hash"],
                accepted_at=data["accepted_at"],
                receipt_hash=data["receipt_hash"],
                witness_signature_hex=data["witness_signature_hex"],
                witness_public_key_hex=get_witness_public_key_hex(),
            )

            # 5. Replayed nonce rejected even with valid mTLS (401)
            r_replay = client.post(
                "/witness/checkpoints",
                content=body_bytes,
                headers={
                    **hmac_hdrs3,
                    "Content-Type": "application/json",
                    "X-BTL-Proxy-Secret": "proxy-secret-xyz",
                    "X-BTL-Client-Cert-Verified": "SUCCESS",
                    "X-BTL-Client-Cert-Identity": "authority.example.gov.in",
                },
            )
            assert r_replay.status_code == 401

        # 6. Direct proxy helper check on expired forwarded cert
        ok_exp, code_exp, _ = verify_proxy_forwarded_mtls_headers(
            headers={
                "X-BTL-Proxy-Secret": "proxy-secret-xyz",
                "X-BTL-Client-Cert-Verified": "SUCCESS",
                "X-BTL-Client-Cert-Identity": "authority.example.gov.in",
                "X-BTL-Client-Cert-NotAfter": "2020-01-01T00:00:00Z",
            },
            expected_proxy_secret="proxy-secret-xyz",
            expected_authority_identity="authority.example.gov.in",
        )
        assert ok_exp is False and code_exp == 401
    finally:
        witness_app.dependency_overrides.clear()
