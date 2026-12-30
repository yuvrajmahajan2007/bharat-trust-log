export const TRUSTED_AUTH_STORAGE_KEY = "btl_trusted_authority_pub";
export const TRUSTED_WITNESS_STORAGE_KEY = "btl_trusted_witness_pub";

export interface KeyChangeDetail {
  role: "Authority" | "Witness";
  existingHex: string;
  existingFingerprint: string;
  fetchedHex: string;
  fetchedFingerprint: string;
}

export type PinEvaluationResult =
  | {
      status: "REJECTED";
      reason: string;
    }
  | {
      status: "NO_CHANGE";
      authHex: string;
      witnessHex: string;
    }
  | {
      status: "FIRST_TIME_PIN";
      authHex: string;
      witnessHex: string;
      authFingerprint: string;
      witnessFingerprint: string | null;
    }
  | {
      status: "CONFIRM_REQUIRED";
      changes: {
        authority?: KeyChangeDetail;
        witness?: KeyChangeDetail;
      };
      fetchedAuthHex: string;
      fetchedWitnessHex: string;
    };

const ED25519_HEX_RE = /^[0-9a-f]{64}$/;

export function normalizeHexKey(raw: string | null | undefined): string {
  return (raw ?? "").trim().toLowerCase();
}

export function isValidEd25519PublicKeyHex(raw: string | null | undefined): boolean {
  return ED25519_HEX_RE.test(normalizeHexKey(raw));
}

function hexToBytes(hex: string): Uint8Array {
  const clean = normalizeHexKey(hex);
  const out = new Uint8Array(clean.length / 2);
  for (let i = 0; i < out.length; i++) {
    out[i] = parseInt(clean.slice(i * 2, i * 2 + 2), 16);
  }
  return out;
}

/**
 * Compute the project's standard key fingerprint:
 * SHA-256 of decoded public-key bytes, formatted as four colon-separated 8-character groups.
 */
export async function computeKeyFingerprint(publicKeyHex: string): Promise<string> {
  const clean = normalizeHexKey(publicKeyHex);
  if (!isValidEd25519PublicKeyHex(clean)) {
    throw new Error("Invalid Ed25519 public key hex.");
  }
  const bytes = hexToBytes(clean);
  const digestBuf = await globalThis.crypto.subtle.digest(
    "SHA-256",
    bytes as BufferSource
  );
  const digestBytes = new Uint8Array(digestBuf);
  const digestHex = Array.from(digestBytes)
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
  return `${digestHex.slice(0, 8)}:${digestHex.slice(8, 16)}:${digestHex.slice(
    16,
    24
  )}:${digestHex.slice(24, 32)}`;
}

export async function evaluateTrustAnchorPinning(params: {
  existingAuthHex?: string | null;
  existingWitnessHex?: string | null;
  fetchedAuthHex?: string | null;
  fetchedWitnessHex?: string | null;
}): Promise<PinEvaluationResult> {
  const fetchedAuth = normalizeHexKey(params.fetchedAuthHex);
  const fetchedWit = normalizeHexKey(params.fetchedWitnessHex);
  const existingAuth = normalizeHexKey(params.existingAuthHex);
  const existingWit = normalizeHexKey(params.existingWitnessHex);

  if (!fetchedAuth) {
    return {
      status: "REJECTED",
      reason: "Authority public key is missing or empty; refusing to pin.",
    };
  }
  if (!isValidEd25519PublicKeyHex(fetchedAuth)) {
    return {
      status: "REJECTED",
      reason: "Authority public key is malformed (expected 64 hex characters).",
    };
  }
  if (fetchedWit && !isValidEd25519PublicKeyHex(fetchedWit)) {
    return {
      status: "REJECTED",
      reason: "Witness public key is malformed (expected 64 hex characters).",
    };
  }

  const authChanged =
    Boolean(existingAuth) && existingAuth !== fetchedAuth;
  const witChanged =
    Boolean(existingWit) && Boolean(fetchedWit) && existingWit !== fetchedWit;

  if (authChanged || witChanged) {
    const changes: {
      authority?: KeyChangeDetail;
      witness?: KeyChangeDetail;
    } = {};

    if (authChanged) {
      changes.authority = {
        role: "Authority",
        existingHex: existingAuth,
        existingFingerprint: isValidEd25519PublicKeyHex(existingAuth)
          ? await computeKeyFingerprint(existingAuth)
          : "malformed-existing-key",
        fetchedHex: fetchedAuth,
        fetchedFingerprint: await computeKeyFingerprint(fetchedAuth),
      };
    }

    if (witChanged) {
      changes.witness = {
        role: "Witness",
        existingHex: existingWit,
        existingFingerprint: isValidEd25519PublicKeyHex(existingWit)
          ? await computeKeyFingerprint(existingWit)
          : "malformed-existing-key",
        fetchedHex: fetchedWit,
        fetchedFingerprint: await computeKeyFingerprint(fetchedWit),
      };
    }

    return {
      status: "CONFIRM_REQUIRED",
      changes,
      fetchedAuthHex: fetchedAuth,
      fetchedWitnessHex: fetchedWit,
    };
  }

  const authUnchanged = existingAuth === fetchedAuth;
  const witUnchanged = !fetchedWit || existingWit === fetchedWit;
  if (authUnchanged && witUnchanged) {
    return {
      status: "NO_CHANGE",
      authHex: existingAuth,
      witnessHex: existingWit,
    };
  }

  return {
    status: "FIRST_TIME_PIN",
    authHex: fetchedAuth,
    witnessHex: fetchedWit || existingWit,
    authFingerprint: await computeKeyFingerprint(fetchedAuth),
    witnessFingerprint: fetchedWit
      ? await computeKeyFingerprint(fetchedWit)
      : null,
  };
}

export function applyPinDecisionToStorage(
  storage: Pick<Storage, "getItem" | "setItem">,
  result:
    | Extract<PinEvaluationResult, { status: "FIRST_TIME_PIN" }>
    | Extract<PinEvaluationResult, { status: "CONFIRM_REQUIRED" }>
): { authHex: string; witnessHex: string } {
  if (result.status === "FIRST_TIME_PIN") {
    const existingAuth = normalizeHexKey(storage.getItem(TRUSTED_AUTH_STORAGE_KEY));
    const existingWit = normalizeHexKey(storage.getItem(TRUSTED_WITNESS_STORAGE_KEY));
    if (!existingAuth && isValidEd25519PublicKeyHex(result.authHex)) {
      storage.setItem(TRUSTED_AUTH_STORAGE_KEY, result.authHex);
    }
    if (!existingWit && result.witnessHex && isValidEd25519PublicKeyHex(result.witnessHex)) {
      storage.setItem(TRUSTED_WITNESS_STORAGE_KEY, result.witnessHex);
    }
    return {
      authHex: existingAuth || result.authHex,
      witnessHex: existingWit || result.witnessHex,
    };
  }

  const existingAuth = normalizeHexKey(storage.getItem(TRUSTED_AUTH_STORAGE_KEY));
  const existingWit = normalizeHexKey(storage.getItem(TRUSTED_WITNESS_STORAGE_KEY));

  let nextAuth = existingAuth;
  let nextWit = existingWit;

  if (result.changes.authority || (!existingAuth && result.fetchedAuthHex)) {
    nextAuth = result.fetchedAuthHex;
    storage.setItem(TRUSTED_AUTH_STORAGE_KEY, nextAuth);
  }
  if (
    result.changes.witness ||
    (!existingWit && result.fetchedWitnessHex && isValidEd25519PublicKeyHex(result.fetchedWitnessHex))
  ) {
    nextWit = result.fetchedWitnessHex;
    storage.setItem(TRUSTED_WITNESS_STORAGE_KEY, nextWit);
  }

  return { authHex: nextAuth, witnessHex: nextWit };
}
