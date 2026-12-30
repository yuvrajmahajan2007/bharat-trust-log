export interface ParsedQrInput {
  ok: boolean;
  recordNumber?: string;
  documentHash?: string;
  holderToken?: string;
  error?: string;
}

const RECORD_ID_RE = /^[A-Za-z0-9._-]{2,64}$/;
const SHA256_HEX_RE = /^[0-9a-fA-F]{64}$/;

/**
 * Parse and validate a QR verification URL or query string (?record=...&hash=...)
 * before making API requests. Never marks a record valid merely because the URL is valid.
 */
export function parseQrVerificationInput(rawInput: string): ParsedQrInput {
  const trimmed = rawInput.trim();
  if (!trimmed) {
    return { ok: false, error: "Enter or paste a QR verification URL." };
  }

  let params: URLSearchParams;
  try {
    if (trimmed.startsWith("http://") || trimmed.startsWith("https://")) {
      const url = new URL(trimmed);
      params = url.searchParams;
    } else if (trimmed.includes("record=") || trimmed.includes("hash=")) {
      const q = trimmed.startsWith("?") ? trimmed.slice(1) : trimmed.split("?").pop() || "";
      params = new URLSearchParams(q);
    } else if (RECORD_ID_RE.test(trimmed)) {
      return { ok: true, recordNumber: trimmed };
    } else if (SHA256_HEX_RE.test(trimmed)) {
      return { ok: true, documentHash: trimmed.toLowerCase() };
    } else {
      return { ok: false, error: "Invalid QR URL, record identifier, or SHA-256 hash format." };
    }
  } catch {
    return { ok: false, error: "Malformed QR verification URL." };
  }

  const record = (params.get("record") || "").trim();
  const hash = (params.get("hash") || "").trim();
  const token = (params.get("token") || "").trim();

  if (!record && !hash) {
    return { ok: false, error: "QR URL must include a 'record' or 'hash' parameter." };
  }
  if (record && !RECORD_ID_RE.test(record)) {
    return { ok: false, error: "Invalid 'record' identifier in QR URL." };
  }
  if (hash && !SHA256_HEX_RE.test(hash)) {
    return { ok: false, error: "Invalid 64-character SHA-256 'hash' in QR URL." };
  }

  return {
    ok: true,
    recordNumber: record || undefined,
    documentHash: hash ? hash.toLowerCase() : undefined,
    holderToken: token || undefined,
  };
}
