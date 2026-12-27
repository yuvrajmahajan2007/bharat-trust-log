import base64
from io import BytesIO

import qrcode
from qrcode.constants import ERROR_CORRECT_M

from app.core.config import get_settings


def build_verification_url(record_number: str, document_hash: str) -> str:
    """Build the citizen verification URL encoded inside a record's QR code."""
    settings = get_settings()
    base = settings.PUBLIC_VERIFY_BASE_URL.rstrip("/")
    return f"{base}?record={record_number}&hash={document_hash}"


def generate_qr_png_bytes(payload: str) -> bytes:
    """Generate a PNG QR code image as raw bytes."""
    qr = qrcode.QRCode(
        version=None,
        error_correction=ERROR_CORRECT_M,
        box_size=8,
        border=2,
    )
    qr.add_data(payload)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0A2540", back_color="#FFFFFF")
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    return buffer.getvalue()


def generate_qr_data_uri(payload: str) -> str:
    """Generate a base64 PNG data URI for embedding in JSON/HTML."""
    png_bytes = generate_qr_png_bytes(payload)
    encoded = base64.b64encode(png_bytes).decode("ascii")
    return f"data:image/png;base64,{encoded}"
