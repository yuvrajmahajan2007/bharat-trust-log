import hmac
import ssl
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Optional, Tuple

from cryptography import x509
from cryptography.hazmat.primitives.asymmetric import ec, ed25519, rsa
from cryptography.hazmat.primitives.asymmetric.padding import PKCS1v15


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def extract_cert_identities(cert: x509.Certificate) -> list[str]:
    """Return DNS SANs, IP SANs, and Common Name(s) from an X.509 certificate."""
    identities: list[str] = []
    try:
        san = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
        for dns_name in san.get_values_for_type(x509.DNSName):
            identities.append(dns_name.lower())
        for ip_addr in san.get_values_for_type(x509.IPAddress):
            identities.append(str(ip_addr).lower())
    except x509.ExtensionNotFound:
        pass

    for attr in cert.subject.get_attributes_for_oid(x509.NameOID.COMMON_NAME):
        val = str(attr.value).strip().lower()
        if val and val not in identities:
            identities.append(val)
    return identities


def verify_pem_certificate(
    cert_pem: bytes,
    ca_pem: bytes,
    expected_identity: Optional[str] = None,
    now: Optional[datetime] = None,
) -> Tuple[bool, str]:
    """
    Validate a PEM certificate against a trusted CA PEM, check validity window,
    and optionally enforce expected SAN/CN identity.
    """
    check_time = now or _now_utc()
    try:
        cert = x509.load_pem_x509_certificate(cert_pem)
        ca_cert = x509.load_pem_x509_certificate(ca_pem)
    except Exception as exc:
        return False, f"Malformed X.509 certificate: {exc}"

    if check_time < cert.not_valid_before_utc:
        return False, "Certificate is not yet valid."
    if check_time > cert.not_valid_after_utc:
        return False, "Certificate has expired."
    if check_time < ca_cert.not_valid_before_utc or check_time > ca_cert.not_valid_after_utc:
        return False, "CA certificate is outside its validity window."

    if cert.issuer != ca_cert.subject:
        return False, "Certificate issuer does not match trusted CA."

    ca_pub = ca_cert.public_key()
    try:
        if isinstance(ca_pub, rsa.RSAPublicKey):
            ca_pub.verify(cert.signature, cert.tbs_certificate_bytes, PKCS1v15(), cert.signature_hash_algorithm)
        elif isinstance(ca_pub, ec.EllipticCurvePublicKey):
            ca_pub.verify(cert.signature, cert.tbs_certificate_bytes, ec.ECDSA(cert.signature_hash_algorithm))
        elif isinstance(ca_pub, ed25519.Ed25519PublicKey):
            ca_pub.verify(cert.signature, cert.tbs_certificate_bytes)
        else:
            return False, "Unsupported CA public key type."
    except Exception:
        return False, "Certificate signature verification against trusted CA failed."

    if expected_identity:
        target = expected_identity.strip().lower()
        identities = extract_cert_identities(cert)
        if target not in identities:
            return False, f"Certificate identity mismatch: expected '{target}', got {identities}."

    return True, "ok"


def _require_existing_file(path_str: str, label: str) -> str:
    cleaned = path_str.strip()
    if not cleaned:
        raise ValueError(f"{label} must be configured.")
    p = Path(cleaned)
    if not p.is_file():
        raise ValueError(f"{label} file not found: {cleaned}")
    return str(p)


def build_authority_ssl_context(
    *,
    app_env: str,
    mtls_enabled: bool,
    ca_bundle_path: str,
    client_cert_path: str,
    client_key_path: str,
    client_key_password: str = "",
) -> ssl.SSLContext | bool:
    """
    Build an SSLContext for Authority -> Witness HTTPS/mTLS requests.

    In production or when mTLS is explicitly enabled, fails closed if CA bundle,
    client certificate, or client private key is missing. Never returns False.
    """
    require_mtls = app_env == "production" or mtls_enabled
    ca = ca_bundle_path.strip()
    cert = client_cert_path.strip()
    key = client_key_path.strip()

    if require_mtls:
        ca_file = _require_existing_file(ca, "WITNESS_TLS_CA_BUNDLE")
        cert_file = _require_existing_file(cert, "AUTHORITY_TLS_CERT_PATH")
        key_file = _require_existing_file(key, "AUTHORITY_TLS_KEY_PATH")
        ctx = ssl.create_default_context(ssl.Purpose.SERVER_AUTH, cafile=ca_file)
        ctx.minimum_version = ssl.TLSVersion.TLSv1_2
        ctx.verify_mode = ssl.CERT_REQUIRED
        ctx.check_hostname = True
        ctx.load_cert_chain(
            certfile=cert_file,
            keyfile=key_file,
            password=client_key_password or None,
        )
        return ctx

    if ca or cert or key:
        if (cert and not key) or (key and not cert):
            raise ValueError("Both AUTHORITY_TLS_CERT_PATH and AUTHORITY_TLS_KEY_PATH must be provided together.")
        ctx = ssl.create_default_context(
            ssl.Purpose.SERVER_AUTH,
            cafile=_require_existing_file(ca, "WITNESS_TLS_CA_BUNDLE") if ca else None,
        )
        ctx.minimum_version = ssl.TLSVersion.TLSv1_2
        ctx.verify_mode = ssl.CERT_REQUIRED
        ctx.check_hostname = True
        if cert and key:
            ctx.load_cert_chain(
                certfile=_require_existing_file(cert, "AUTHORITY_TLS_CERT_PATH"),
                keyfile=_require_existing_file(key, "AUTHORITY_TLS_KEY_PATH"),
                password=client_key_password or None,
            )
        return ctx

    return True


def build_witness_ssl_context(
    *,
    client_ca_bundle_path: str,
    server_cert_path: str,
    server_key_path: str,
    server_key_password: str = "",
) -> ssl.SSLContext:
    """
    Build an SSLContext for the Witness HTTPS server requiring client certificates (mTLS).
    """
    ca_file = _require_existing_file(client_ca_bundle_path, "WITNESS_CLIENT_CA_BUNDLE")
    cert_file = _require_existing_file(server_cert_path, "WITNESS_SERVER_CERT_PATH")
    key_file = _require_existing_file(server_key_path, "WITNESS_SERVER_KEY_PATH")

    ctx = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH, cafile=ca_file)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.verify_mode = ssl.CERT_REQUIRED
    ctx.load_cert_chain(
        certfile=cert_file,
        keyfile=key_file,
        password=server_key_password or None,
    )
    return ctx


def validate_peer_cert_dict_identity(peercert: Optional[dict], expected_identity: str) -> Tuple[bool, str]:
    """Validate an ssl_object.getpeercert() dict against an expected DNS/IP/CN identity."""
    if not peercert:
        return False, "Missing peer TLS certificate."
    target = expected_identity.strip().lower()
    if not target:
        return True, "ok"

    identities: list[str] = []
    for entry in peercert.get("subjectAltName", ()):
        if len(entry) == 2 and entry[0] in ("DNS", "IP Address"):
            identities.append(str(entry[1]).lower())
    for rdn in peercert.get("subject", ()):
        for key, value in rdn:
            if key == "commonName":
                identities.append(str(value).lower())

    if target not in identities:
        return False, f"Peer certificate identity mismatch: expected '{target}', got {identities}."
    return True, "ok"


def verify_proxy_forwarded_mtls_headers(
    *,
    headers: Iterable[tuple[str, str]] | dict,
    expected_proxy_secret: str,
    expected_authority_identity: str,
    now: Optional[datetime] = None,
) -> Tuple[bool, int, str]:
    """
    Validate mTLS client-certificate headers forwarded by a trusted TLS-terminating reverse proxy.

    Requires a matching X-BTL-Proxy-Secret (constant-time comparison) so arbitrary client-supplied
    headers are never trusted.
    """
    hdr_map = {
        str(k).lower(): str(v)
        for k, v in (headers.items() if hasattr(headers, "items") else headers)
    }

    if not expected_proxy_secret.strip():
        return False, 500, "WITNESS_PROXY_SHARED_SECRET is not configured for proxy mTLS header validation."

    provided_secret = hdr_map.get("x-btl-proxy-secret", "")
    if not provided_secret or not hmac.compare_digest(provided_secret, expected_proxy_secret.strip()):
        return False, 403, "Untrusted or missing reverse-proxy mTLS authentication secret."

    verified = hdr_map.get("x-btl-client-cert-verified", "").strip().upper()
    if verified != "SUCCESS":
        return False, 401, "Missing or unverified mTLS client certificate."

    not_after_raw = hdr_map.get("x-btl-client-cert-notafter", "").strip()
    if not_after_raw:
        try:
            not_after = datetime.fromisoformat(not_after_raw.replace("Z", "+00:00"))
            if not_after.tzinfo is None:
                not_after = not_after.replace(tzinfo=timezone.utc)
            if (now or _now_utc()) > not_after:
                return False, 401, "Forwarded mTLS client certificate has expired."
        except ValueError:
            return False, 400, "Malformed X-BTL-Client-Cert-NotAfter header."

    target_id = expected_authority_identity.strip().lower()
    if not target_id:
        return False, 500, "TRUSTED_AUTHORITY_CERT_IDENTITY is not configured."

    presented_identities = [
        item.strip().lower()
        for item in hdr_map.get("x-btl-client-cert-identity", "").split(",")
        if item.strip()
    ]
    if target_id not in presented_identities:
        return False, 403, f"mTLS client certificate identity mismatch: expected '{target_id}'."

    return True, 200, "ok"


def create_witness_httpx_client(settings, timeout: float = 5.0):
    """
    Create an httpx.Client configured with Authority TLS/mTLS verification
    and optional server certificate identity pinning (WITNESS_TLS_EXPECTED_IDENTITY).
    """
    import httpx

    expected_identity = getattr(settings, "WITNESS_TLS_EXPECTED_IDENTITY", "").strip()

    def _verify_server_identity(response: httpx.Response) -> None:
        if not expected_identity:
            return
        if response.url.scheme != "https":
            raise ssl.SSLCertVerificationError(
                f"WITNESS_TLS_EXPECTED_IDENTITY='{expected_identity}' requires HTTPS."
            )
        stream = response.extensions.get("network_stream")
        ssl_obj = stream.get_extra_info("ssl_object") if stream is not None else None
        peercert = ssl_obj.getpeercert() if ssl_obj is not None else (
            stream.get_extra_info("peercert") if stream is not None else None
        )
        ok, reason = validate_peer_cert_dict_identity(peercert, expected_identity)
        if not ok:
            raise ssl.SSLCertVerificationError(reason)

    event_hooks = {"response": [_verify_server_identity]} if expected_identity else None
    return httpx.Client(
        timeout=timeout,
        verify=settings.get_httpx_verify(),
        event_hooks=event_hooks,
    )
