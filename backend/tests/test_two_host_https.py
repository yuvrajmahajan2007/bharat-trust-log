import http.server
import ipaddress
import ssl
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from fastapi import HTTPException

from app.core.config import Settings
from witness.service import CheckpointSubmission, process_checkpoint_submission


def _generate_test_cert(tmp_path: Path, valid_days_offset_start: int, valid_days_offset_end: int):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = issuer = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "127.0.0.1")])
    now = datetime.now(timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now + timedelta(days=valid_days_offset_start))
        .not_valid_after(now + timedelta(days=valid_days_offset_end))
        .add_extension(
            x509.SubjectAlternativeName([x509.IPAddress(ipaddress.IPv4Address("127.0.0.1"))]),
            critical=False,
        )
        .sign(key, hashes.SHA256())
    )
    cert_path = tmp_path / f"cert_{valid_days_offset_end}.pem"
    key_path = tmp_path / f"key_{valid_days_offset_end}.pem"
    cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    key_path.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.TraditionalOpenSSL,
            serialization.NoEncryption(),
        )
    )
    return cert_path, key_path


class _OkHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"status":"healthy"}')

    def log_message(self, format, *args):
        return


def _start_tls_server(cert_path: Path, key_path: Path):
    server = http.server.HTTPServer(("127.0.0.1", 0), _OkHandler)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(certfile=str(cert_path), keyfile=str(key_path))
    server.socket = ctx.wrap_socket(server.socket, server_side=True)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    return server, port


def test_production_rejects_empty_or_http_witness_url():
    s_empty = Settings(APP_ENV="production", WITNESS_BASE_URL="", WITNESS_URL="")
    with pytest.raises(ValueError, match="explicitly configured"):
        s_empty.get_witness_base_url()

    s_local_http = Settings(APP_ENV="production", WITNESS_BASE_URL="http://127.0.0.1:8001")
    with pytest.raises(ValueError, match="must use HTTPS"):
        s_local_http.get_witness_base_url()

    s_remote_http = Settings(
        APP_ENV="production",
        WITNESS_BASE_URL="http://witness.example.gov.in",
        ALLOW_INSECURE_HTTP_WITNESS=True,
    )
    with pytest.raises(ValueError, match="must use HTTPS"):
        s_remote_http.get_witness_base_url()

    s_valid = Settings(APP_ENV="production", WITNESS_BASE_URL="https://witness.example.gov.in")
    assert s_valid.get_witness_base_url() == "https://witness.example.gov.in"


def test_httpx_verify_never_false_and_supports_ca_bundle(tmp_path):
    ca_file = tmp_path / "ca.pem"
    ca_file.write_text("dummy", encoding="utf-8")

    s_default = Settings(WITNESS_TLS_CA_BUNDLE="")
    assert s_default.get_httpx_verify() is True

    s_ca = Settings(WITNESS_TLS_CA_BUNDLE=str(ca_file))
    assert s_ca.get_httpx_verify() == str(ca_file)


def test_witness_fails_closed_in_production_without_trusted_authority_key(monkeypatch):
    monkeypatch.setenv("WITNESS_ENV", "production")
    monkeypatch.delenv("TRUSTED_AUTHORITY_PUBLIC_KEY_HEX", raising=False)
    sub = CheckpointSubmission(
        log_id="bharat-trust-log-authority-v1",
        checkpoint_seq=1,
        tree_size=1,
        merkle_root="a" * 64,
        timestamp="2026-12-18T11:30:00+00:00",
        checkpoint_hash="b" * 64,
        signature_hex="c" * 128,
        public_key_hex="d" * 64,
    )
    with pytest.raises(HTTPException) as exc:
        process_checkpoint_submission(None, sub, trusted_authority_pub_hex=None)
    assert exc.value.status_code == 500


def test_real_https_tls_certificate_validation_and_untrusted_rejection(tmp_path):
    cert_path, key_path = _generate_test_cert(tmp_path, -1, 10)
    server, port = _start_tls_server(cert_path, key_path)
    try:
        # Trusted CA bundle -> succeeds
        with httpx.Client(timeout=3.0, verify=str(cert_path)) as client:
            resp = client.get(f"https://127.0.0.1:{port}/health")
            assert resp.status_code == 200
            assert resp.json()["status"] == "healthy"

        # Untrusted certificate (verify=True without CA bundle) -> rejected!
        with httpx.Client(timeout=3.0, verify=True) as untrusted_client:
            with pytest.raises(httpx.ConnectError):
                untrusted_client.get(f"https://127.0.0.1:{port}/health")
    finally:
        server.shutdown()
        server.server_close()


def test_expired_tls_certificate_rejected(tmp_path):
    cert_path, key_path = _generate_test_cert(tmp_path, -10, -1)
    server, port = _start_tls_server(cert_path, key_path)
    try:
        with httpx.Client(timeout=3.0, verify=str(cert_path)) as client:
            with pytest.raises(httpx.ConnectError):
                client.get(f"https://127.0.0.1:{port}/health")
    finally:
        server.shutdown()
        server.server_close()
