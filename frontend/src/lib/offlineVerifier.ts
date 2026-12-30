export type CheckState = "PASS" | "FAIL" | "MISSING" | "UNTRUSTED" | "UNSUPPORTED";
export type OfflineVerdict = "VALID" | "INVALID" | "INCOMPLETE_OR_UNTRUSTED";

export interface OfflineTrustAnchors {
  trustedAuthorityPubHex?: string;
  trustedWitnessPubHex?: string;
}

export interface OfflineCheckDetail {
  id: string;
  label: string;
  state: CheckState;
  detail: string;
}

export interface OfflineVerificationResult {
  verdict: OfflineVerdict;
  summary: string;
  checks: OfflineCheckDetail[];
  recordSummary?: {
    record_number: string;
    title: string;
    department: string;
    category: string;
    version: number;
    record_action: string;
    log_id: string;
    checkpoint_seq?: number;
    tree_size?: number;
    checkpoint_timestamp?: string;
  };
}

function sortValue(val: unknown): unknown {
  if (Array.isArray(val)) {
    return val.map(sortValue);
  }
  if (val !== null && typeof val === "object") {
    const out: Record<string, unknown> = {};
    for (const k of Object.keys(val as Record<string, unknown>).sort()) {
      out[k] = sortValue((val as Record<string, unknown>)[k]);
    }
    return out;
  }
  return val;
}

export function canonicalJsonStringify(obj: unknown): string {
  return JSON.stringify(sortValue(obj));
}

export function hexToBytes(hex: string): Uint8Array | null {
  if (typeof hex !== "string") return null;
  const clean = hex.trim().toLowerCase();
  if (!clean || clean.length % 2 !== 0 || !/^[0-9a-f]+$/.test(clean)) {
    return null;
  }
  const bytes = new Uint8Array(clean.length / 2);
  for (let i = 0; i < clean.length; i += 2) {
    bytes[i / 2] = parseInt(clean.slice(i, i + 2), 16);
  }
  return bytes;
}

export function bytesToHex(bytes: Uint8Array): string {
  return Array.from(bytes)
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

function toArrayBuffer(u8: Uint8Array): ArrayBuffer {
  return u8.buffer.slice(u8.byteOffset, u8.byteOffset + u8.byteLength) as ArrayBuffer;
}

export async function sha256Hex(input: string | Uint8Array): Promise<string> {
  const bytes = typeof input === "string" ? new TextEncoder().encode(input) : input;
  const digest = await globalThis.crypto.subtle.digest("SHA-256", toArrayBuffer(bytes));
  return bytesToHex(new Uint8Array(digest));
}

export async function verifyEd25519Digest(
  publicKeyHex: string,
  signatureHex: string,
  digestHex: string
): Promise<"PASS" | "FAIL" | "UNSUPPORTED"> {
  const pubBytes = hexToBytes(publicKeyHex);
  const sigBytes = hexToBytes(signatureHex);
  const msgBytes = hexToBytes(digestHex);
  if (!pubBytes || pubBytes.length !== 32 || !sigBytes || sigBytes.length !== 64 || !msgBytes || msgBytes.length !== 32) {
    return "FAIL";
  }

  try {
    const key = await globalThis.crypto.subtle.importKey(
      "raw",
      toArrayBuffer(pubBytes),
      { name: "Ed25519" },
      false,
      ["verify"]
    );
    const ok = await globalThis.crypto.subtle.verify(
      "Ed25519",
      key,
      toArrayBuffer(sigBytes),
      toArrayBuffer(msgBytes)
    );
    return ok ? "PASS" : "FAIL";
  } catch (err) {
    const name = err instanceof Error ? err.name : "";
    if (name === "NotSupportedError") {
      return "UNSUPPORTED";
    }
    return "FAIL";
  }
}

export interface MerkleTraceStep {
  stepNumber: number;
  position: "left" | "right";
  siblingHash: string;
  inputLeft: string;
  inputRight: string;
  parentHash: string;
}

export interface MerkleTraceResult {
  valid: boolean;
  reason: string;
  documentHash: string;
  leafHash: string | null;
  computedRoot: string | null;
  expectedRoot: string;
  singleLeaf: boolean;
  steps: MerkleTraceStep[];
}

export async function traceMerkleInclusion(
  documentHashHex: string,
  proof: Array<{ hash: string; position: string }>,
  expectedRootHex: string,
  leafIndex?: number,
  treeSize?: number
): Promise<MerkleTraceResult> {
  const cleanDoc = typeof documentHashHex === "string" ? documentHashHex.trim().toLowerCase() : "";
  const cleanExpected = typeof expectedRootHex === "string" ? expectedRootHex.trim().toLowerCase() : "";

  const docBytes = hexToBytes(cleanDoc);
  if (!docBytes || docBytes.length !== 32) {
    return {
      valid: false,
      reason: "Invalid or missing 32-byte document_hash hex.",
      documentHash: cleanDoc,
      leafHash: null,
      computedRoot: null,
      expectedRoot: cleanExpected,
      singleLeaf: false,
      steps: [],
    };
  }

  const expectedBytes = hexToBytes(cleanExpected);
  if (!expectedBytes || expectedBytes.length !== 32) {
    return {
      valid: false,
      reason: "Missing or invalid 32-byte expected checkpoint Merkle root.",
      documentHash: cleanDoc,
      leafHash: null,
      computedRoot: null,
      expectedRoot: cleanExpected,
      singleLeaf: false,
      steps: [],
    };
  }

  if (!Array.isArray(proof)) {
    return {
      valid: false,
      reason: "Invalid merkle_proof array.",
      documentHash: cleanDoc,
      leafHash: null,
      computedRoot: null,
      expectedRoot: cleanExpected,
      singleLeaf: false,
      steps: [],
    };
  }

  const leafInput = new Uint8Array(1 + docBytes.length);
  leafInput[0] = 0x00;
  leafInput.set(docBytes, 1);
  let current = new Uint8Array(await globalThis.crypto.subtle.digest("SHA-256", toArrayBuffer(leafInput)));
  const leafHash = bytesToHex(current);
  const steps: MerkleTraceStep[] = [];

  if (typeof leafIndex === "number" && typeof treeSize === "number") {
    if (!Number.isInteger(leafIndex) || !Number.isInteger(treeSize) || leafIndex < 0 || treeSize <= 0 || leafIndex >= treeSize) {
      return {
        valid: false,
        reason: `Invalid leaf_index (${String(leafIndex)}) or tree_size (${String(treeSize)}).`,
        documentHash: cleanDoc,
        leafHash,
        computedRoot: null,
        expectedRoot: cleanExpected,
        singleLeaf: false,
        steps: [],
      };
    }
    if (treeSize === 1) {
      const ok = proof.length === 0 && leafHash === cleanExpected;
      return {
        valid: ok,
        reason: ok
          ? "Single-leaf RFC 9162 tree: leaf hash matches checkpoint Merkle root."
          : proof.length !== 0
            ? "Single-leaf tree must have an empty inclusion proof."
            : "Single-leaf hash does not match expected Merkle root.",
        documentHash: cleanDoc,
        leafHash,
        computedRoot: leafHash,
        expectedRoot: cleanExpected,
        singleLeaf: true,
        steps: [],
      };
    }

    let fn = leafIndex;
    let sn = treeSize - 1;
    for (let i = 0; i < proof.length; i++) {
      const step = proof[i];
      if (sn === 0 || !step) {
        return {
          valid: false,
          reason: "Malformed or over-long RFC 9162 inclusion proof.",
          documentHash: cleanDoc,
          leafHash,
          computedRoot: null,
          expectedRoot: cleanExpected,
          singleLeaf: false,
          steps,
        };
      }
      const sibling = hexToBytes(step.hash);
      if (!sibling || sibling.length !== 32) {
        return {
          valid: false,
          reason: `Invalid 32-byte sibling hash at proof step #${i + 1}.`,
          documentHash: cleanDoc,
          leafHash,
          computedRoot: null,
          expectedRoot: cleanExpected,
          singleLeaf: false,
          steps,
        };
      }
      const currentHexBefore = bytesToHex(current);
      const siblingHex = bytesToHex(sibling);
      const nodeInput = new Uint8Array(1 + 64);
      nodeInput[0] = 0x01;
      let pos: "left" | "right";
      let inputLeft: string;
      let inputRight: string;
      if ((fn & 1) !== 0 || fn === sn) {
        if (step.position && step.position !== "left") {
          return {
            valid: false,
            reason: `Proof ordering mismatch at step #${i + 1}: expected 'left' sibling, got '${step.position}'.`,
            documentHash: cleanDoc,
            leafHash,
            computedRoot: null,
            expectedRoot: cleanExpected,
            singleLeaf: false,
            steps,
          };
        }
        pos = "left";
        inputLeft = siblingHex;
        inputRight = currentHexBefore;
        nodeInput.set(sibling, 1);
        nodeInput.set(current, 33);
        while (fn !== 0 && (fn & 1) === 0) {
          fn >>= 1;
          sn >>= 1;
        }
      } else {
        if (step.position && step.position !== "right") {
          return {
            valid: false,
            reason: `Proof ordering mismatch at step #${i + 1}: expected 'right' sibling, got '${step.position}'.`,
            documentHash: cleanDoc,
            leafHash,
            computedRoot: null,
            expectedRoot: cleanExpected,
            singleLeaf: false,
            steps,
          };
        }
        pos = "right";
        inputLeft = currentHexBefore;
        inputRight = siblingHex;
        nodeInput.set(current, 1);
        nodeInput.set(sibling, 33);
      }
      current = new Uint8Array(await globalThis.crypto.subtle.digest("SHA-256", toArrayBuffer(nodeInput)));
      steps.push({
        stepNumber: i + 1,
        position: pos,
        siblingHash: siblingHex,
        inputLeft,
        inputRight,
        parentHash: bytesToHex(current),
      });
      fn >>= 1;
      sn >>= 1;
    }

    const computedRoot = bytesToHex(current);
    const ok = sn === 0 && computedRoot === cleanExpected;
    return {
      valid: ok,
      reason: ok
        ? `RFC 9162 inclusion path verified across ${steps.length} step(s).`
        : sn !== 0
          ? "Incomplete RFC 9162 inclusion proof (did not reach tree root)."
          : "Computed Merkle root does not match expected checkpoint root.",
      documentHash: cleanDoc,
      leafHash,
      computedRoot,
      expectedRoot: cleanExpected,
      singleLeaf: false,
      steps,
    };
  }

  for (let i = 0; i < proof.length; i++) {
    const step = proof[i];
    if (!step || (step.position !== "left" && step.position !== "right")) {
      return {
        valid: false,
        reason: `Invalid sibling position at proof step #${i + 1}.`,
        documentHash: cleanDoc,
        leafHash,
        computedRoot: null,
        expectedRoot: cleanExpected,
        singleLeaf: false,
        steps,
      };
    }
    const sibling = hexToBytes(step.hash);
    if (!sibling || sibling.length !== 32) {
      return {
        valid: false,
        reason: `Invalid 32-byte sibling hash at proof step #${i + 1}.`,
        documentHash: cleanDoc,
        leafHash,
        computedRoot: null,
        expectedRoot: cleanExpected,
        singleLeaf: false,
        steps,
      };
    }
    const currentHexBefore = bytesToHex(current);
    const siblingHex = bytesToHex(sibling);
    const nodeInput = new Uint8Array(1 + 64);
    nodeInput[0] = 0x01;
    const inputLeft = step.position === "right" ? currentHexBefore : siblingHex;
    const inputRight = step.position === "right" ? siblingHex : currentHexBefore;
    if (step.position === "right") {
      nodeInput.set(current, 1);
      nodeInput.set(sibling, 33);
    } else {
      nodeInput.set(sibling, 1);
      nodeInput.set(current, 33);
    }
    current = new Uint8Array(await globalThis.crypto.subtle.digest("SHA-256", toArrayBuffer(nodeInput)));
    steps.push({
      stepNumber: i + 1,
      position: step.position,
      siblingHash: siblingHex,
      inputLeft,
      inputRight,
      parentHash: bytesToHex(current),
    });
  }

  const computedRoot = bytesToHex(current);
  const ok = computedRoot === cleanExpected;
  return {
    valid: ok,
    reason: ok
      ? proof.length === 0
        ? "Single-leaf tree: leaf hash matches expected Merkle root."
        : `Merkle inclusion path verified across ${steps.length} step(s).`
      : "Computed Merkle root does not match expected checkpoint root.",
    documentHash: cleanDoc,
    leafHash,
    computedRoot,
    expectedRoot: cleanExpected,
    singleLeaf: proof.length === 0,
    steps,
  };
}

export async function verifyMerkleInclusionOffline(
  documentHashHex: string,
  proof: Array<{ hash: string; position: string }>,
  expectedRootHex: string,
  leafIndex?: number,
  treeSize?: number
): Promise<boolean> {
  const trace = await traceMerkleInclusion(
    documentHashHex,
    proof,
    expectedRootHex,
    leafIndex,
    treeSize
  );
  return trace.valid;
}

export async function verifyProofBundleOffline(
  rawJson: string,
  trustAnchors: OfflineTrustAnchors
): Promise<OfflineVerificationResult> {
  let bundle: Record<string, unknown>;
  try {
    bundle = JSON.parse(rawJson);
  } catch {
    return {
      verdict: "INVALID",
      summary: "Malformed JSON: could not parse proof bundle.",
      checks: [
        { id: "json", label: "Bundle JSON Syntax", state: "FAIL", detail: "Invalid JSON syntax." },
      ],
    };
  }

  if (!bundle || typeof bundle !== "object") {
    return {
      verdict: "INVALID",
      summary: "Proof bundle must be a JSON object.",
      checks: [],
    };
  }

  const checks: OfflineCheckDetail[] = [];
  const payload = bundle.canonical_payload as Record<string, unknown> | undefined;
  const docHash = typeof bundle.document_hash === "string" ? bundle.document_hash : "";
  const sigHex = typeof bundle.signature_hex === "string" ? bundle.signature_hex : "";
  const pubHex = typeof bundle.public_key_hex === "string" ? bundle.public_key_hex : "";
  const proof = Array.isArray(bundle.merkle_proof)
    ? (bundle.merkle_proof as Array<{ hash: string; position: string }>)
    : null;
  const cp = (bundle.checkpoint ?? null) as Record<string, unknown> | null;
  const wit = (bundle.witness_receipt ?? null) as Record<string, unknown> | null;

  // 0. Bundle Metadata Consistency (cross-validate duplicated identity & tree fields)
  const consistencyErrors: string[] = [];
  if (payload && typeof payload === "object") {
    if (
      typeof bundle.record_number !== "string" ||
      typeof payload.record_number !== "string" ||
      bundle.record_number !== payload.record_number
    ) {
      consistencyErrors.push(
        `record_number mismatch (bundle=${JSON.stringify(bundle.record_number)}, canonical_payload=${JSON.stringify(payload.record_number)})`
      );
    }
    if (
      typeof bundle.log_index !== "number" ||
      !Number.isInteger(bundle.log_index) ||
      typeof payload.log_index !== "number" ||
      !Number.isInteger(payload.log_index) ||
      bundle.log_index !== payload.log_index
    ) {
      consistencyErrors.push(
        `log_index mismatch (bundle=${JSON.stringify(bundle.log_index)}, canonical_payload=${JSON.stringify(payload.log_index)})`
      );
    }
    if (
      typeof bundle.version !== "number" ||
      !Number.isInteger(bundle.version) ||
      typeof payload.version !== "number" ||
      !Number.isInteger(payload.version) ||
      bundle.version !== payload.version
    ) {
      consistencyErrors.push(
        `version mismatch (bundle=${JSON.stringify(bundle.version)}, canonical_payload=${JSON.stringify(payload.version)})`
      );
    }
  } else {
    consistencyErrors.push("missing canonical_payload for metadata cross-validation");
  }

  if (cp && typeof cp === "object") {
    if (
      typeof bundle.tree_size !== "number" ||
      !Number.isInteger(bundle.tree_size) ||
      typeof cp.tree_size !== "number" ||
      !Number.isInteger(cp.tree_size) ||
      bundle.tree_size !== cp.tree_size
    ) {
      consistencyErrors.push(
        `tree_size mismatch (bundle=${JSON.stringify(bundle.tree_size)}, checkpoint=${JSON.stringify(cp.tree_size)})`
      );
    }
    if (
      typeof bundle.log_id !== "string" ||
      typeof cp.log_id !== "string" ||
      bundle.log_id !== cp.log_id
    ) {
      consistencyErrors.push(
        `log_id mismatch (bundle=${JSON.stringify(bundle.log_id)}, checkpoint=${JSON.stringify(cp.log_id)})`
      );
    }
  }

  if (wit && typeof wit === "object" && cp && typeof cp === "object") {
    if (
      typeof wit.tree_size !== "number" ||
      !Number.isInteger(wit.tree_size) ||
      wit.tree_size !== cp.tree_size
    ) {
      consistencyErrors.push(
        `tree_size mismatch (witness_receipt=${JSON.stringify(wit.tree_size)}, checkpoint=${JSON.stringify(cp.tree_size)})`
      );
    }
    if (
      typeof wit.log_id !== "string" ||
      typeof cp.log_id !== "string" ||
      wit.log_id !== cp.log_id
    ) {
      consistencyErrors.push(
        `log_id mismatch (witness_receipt=${JSON.stringify(wit.log_id)}, checkpoint=${JSON.stringify(cp.log_id)})`
      );
    }
    if (
      typeof wit.checkpoint_seq !== "number" ||
      !Number.isInteger(wit.checkpoint_seq) ||
      typeof cp.checkpoint_seq !== "number" ||
      !Number.isInteger(cp.checkpoint_seq) ||
      wit.checkpoint_seq !== cp.checkpoint_seq
    ) {
      consistencyErrors.push(
        `checkpoint_seq mismatch (witness_receipt=${JSON.stringify(wit.checkpoint_seq)}, checkpoint=${JSON.stringify(cp.checkpoint_seq)})`
      );
    }
  }

  checks.push({
    id: "bundle_consistency",
    label: "Bundle Metadata Consistency",
    state: consistencyErrors.length === 0 ? "PASS" : "FAIL",
    detail:
      consistencyErrors.length === 0
        ? "Top-level bundle metadata matches canonical_payload, checkpoint, and witness_receipt."
        : `Inconsistent bundle metadata: ${consistencyErrors.join("; ")}.`,
  });

  // 1. Canonical SHA-256
  if (!payload || !docHash) {
    checks.push({
      id: "sha256",
      label: "Canonical SHA-256 Digest",
      state: "MISSING",
      detail: "Missing canonical_payload or document_hash.",
    });
  } else {
    const canonicalCopy: Record<string, unknown> = { ...payload };
    if (canonicalCopy.claimed_issue_date == null || canonicalCopy.claimed_issue_date === "") {
      delete canonicalCopy.claimed_issue_date;
    }
    const recomputed = await sha256Hex(canonicalJsonStringify(canonicalCopy));
    const ok = recomputed === docHash.trim().toLowerCase();
    checks.push({
      id: "sha256",
      label: "Canonical SHA-256 Digest",
      state: ok ? "PASS" : "FAIL",
      detail: ok
        ? "Recomputed SHA-256 matches document_hash."
        : "Canonical payload hash mismatch (document tampered or corrupted).",
    });
  }

  // 2. Record Ed25519 signature
  if (!docHash || !sigHex || !pubHex) {
    checks.push({
      id: "record_sig",
      label: "Record Ed25519 Signature",
      state: "MISSING",
      detail: "Missing document_hash, signature_hex, or public_key_hex.",
    });
  } else {
    const sigState = await verifyEd25519Digest(pubHex, sigHex, docHash);
    checks.push({
      id: "record_sig",
      label: "Record Ed25519 Signature",
      state: sigState,
      detail:
        sigState === "PASS"
          ? "Ed25519 signature verified against embedded public_key_hex."
          : sigState === "UNSUPPORTED"
            ? "Browser WebCrypto does not support Ed25519."
            : "Ed25519 signature verification failed.",
    });
  }

  // 3. Authority Trust Anchor
  const trustedAuth = (trustAnchors.trustedAuthorityPubHex || "").trim().toLowerCase();
  if (!trustedAuth) {
    checks.push({
      id: "auth_trust",
      label: "Authority Trust Anchor",
      state: "UNTRUSTED",
      detail: "No Trusted Authority Public Key configured; refusing to blindly trust bundle key.",
    });
  } else if (!pubHex || pubHex.trim().toLowerCase() !== trustedAuth) {
    checks.push({
      id: "auth_trust",
      label: "Authority Trust Anchor",
      state: "UNTRUSTED",
      detail: "Bundle public_key_hex does not match the configured Trusted Authority Public Key.",
    });
  } else {
    checks.push({
      id: "auth_trust",
      label: "Authority Trust Anchor",
      state: "PASS",
      detail: "Signing key matches configured Trusted Authority Public Key.",
    });
  }

  // 4. Merkle Inclusion Proof + Signed Checkpoint
  if (!cp || !proof || typeof cp.merkle_root !== "string") {
    checks.push({
      id: "merkle",
      label: "Merkle Inclusion Proof",
      state: "MISSING",
      detail: "Missing signed checkpoint or merkle_proof.",
    });
    checks.push({
      id: "checkpoint_sig",
      label: "Checkpoint Ed25519 Signature",
      state: "MISSING",
      detail: "No signed checkpoint included in bundle.",
    });
  } else {
    const rawLeafIdx =
      typeof bundle.log_index === "number"
        ? bundle.log_index
        : typeof payload?.log_index === "number"
          ? payload.log_index
          : undefined;
    const rawTreeSize = typeof cp.tree_size === "number" ? cp.tree_size : undefined;
    const merkleOk = docHash
      ? await verifyMerkleInclusionOffline(docHash, proof, cp.merkle_root, rawLeafIdx, rawTreeSize)
      : false;
    checks.push({
      id: "merkle",
      label: "Merkle Inclusion Proof",
      state: merkleOk ? "PASS" : "FAIL",
      detail: merkleOk
        ? `Leaf included in checkpoint #${String(cp.checkpoint_seq ?? "?")} (tree_size=${String(cp.tree_size ?? "?")}).`
        : "Merkle inclusion proof does not resolve to checkpoint merkle_root.",
    });

    const cpCanonical = canonicalJsonStringify({
      log_id: cp.log_id,
      checkpoint_seq: cp.checkpoint_seq,
      tree_size: cp.tree_size,
      merkle_root: cp.merkle_root,
      timestamp: cp.timestamp,
    });
    const cpHash = await sha256Hex(cpCanonical);
    const cpHashOk =
      typeof cp.checkpoint_hash === "string" && cpHash === cp.checkpoint_hash.trim().toLowerCase();
    const cpPub = typeof cp.public_key_hex === "string" ? cp.public_key_hex : "";
    const cpSig = typeof cp.signature_hex === "string" ? cp.signature_hex : "";
    const cpSigState = cpHashOk ? await verifyEd25519Digest(cpPub, cpSig, cpHash) : "FAIL";
    const cpTrusted = !trustedAuth || cpPub.trim().toLowerCase() === trustedAuth;
    checks.push({
      id: "checkpoint_sig",
      label: "Checkpoint Ed25519 Signature",
      state: !cpHashOk || cpSigState === "FAIL" ? "FAIL" : !cpTrusted ? "UNTRUSTED" : cpSigState,
      detail:
        !cpHashOk || cpSigState === "FAIL"
          ? "Checkpoint canonical hash or Ed25519 signature invalid."
          : !cpTrusted
            ? "Checkpoint key does not match Trusted Authority Public Key."
            : "Signed checkpoint hash and Ed25519 signature verified.",
    });
  }

  // 5. Witness Receipt Signature & Trust Anchor
  if (!wit || !cp || typeof wit.witness_public_key_hex !== "string" || typeof wit.witness_signature_hex !== "string") {
    checks.push({
      id: "witness_sig",
      label: "Witness Receipt Signature",
      state: "MISSING",
      detail: "No Witness acceptance receipt included in bundle.",
    });
    checks.push({
      id: "witness_trust",
      label: "Witness Trust Anchor",
      state: "MISSING",
      detail: "Witness receipt missing.",
    });
  } else {
    const recCanonical = canonicalJsonStringify({
      log_id: wit.log_id,
      checkpoint_seq: wit.checkpoint_seq,
      tree_size: wit.tree_size,
      merkle_root: wit.merkle_root,
      checkpoint_hash: wit.checkpoint_hash,
      accepted_at: wit.accepted_at,
      witness_public_key_hex: wit.witness_public_key_hex,
    });
    const recHash = await sha256Hex(recCanonical);
    const recMatch =
      typeof wit.receipt_hash === "string" &&
      recHash === wit.receipt_hash.trim().toLowerCase() &&
      wit.checkpoint_hash === cp.checkpoint_hash &&
      wit.merkle_root === cp.merkle_root;
    const witSigState = recMatch
      ? await verifyEd25519Digest(wit.witness_public_key_hex, wit.witness_signature_hex, recHash)
      : "FAIL";
    checks.push({
      id: "witness_sig",
      label: "Witness Receipt Signature",
      state: witSigState,
      detail:
        witSigState === "PASS"
          ? "Witness receipt hash, checkpoint binding, and Ed25519 signature verified."
          : witSigState === "UNSUPPORTED"
            ? "Browser WebCrypto does not support Ed25519."
            : "Witness receipt hash, binding, or Ed25519 signature invalid.",
    });

    const trustedWit = (trustAnchors.trustedWitnessPubHex || "").trim().toLowerCase();
    const witTrusted = Boolean(trustedWit) && wit.witness_public_key_hex.trim().toLowerCase() === trustedWit;
    checks.push({
      id: "witness_trust",
      label: "Witness Trust Anchor",
      state: witTrusted ? "PASS" : "UNTRUSTED",
      detail: !trustedWit
        ? "No Trusted Witness Public Key configured."
        : witTrusted
          ? "Witness key matches configured Trusted Witness Public Key."
          : "Witness receipt key does not match configured Trusted Witness Public Key.",
    });
  }

  const hasFail = checks.some((c) => c.state === "FAIL");
  const hasIncompleteOrUntrusted = checks.some(
    (c) => c.state === "MISSING" || c.state === "UNTRUSTED" || c.state === "UNSUPPORTED"
  );

  const verdict: OfflineVerdict = hasFail
    ? "INVALID"
    : hasIncompleteOrUntrusted
      ? "INCOMPLETE_OR_UNTRUSTED"
      : "VALID";

  const summary =
    verdict === "VALID"
      ? "All offline WebCrypto checks passed against your configured Authority and Witness trust anchors."
      : verdict === "INVALID"
        ? "One or more cryptographic checks FAILED. Do not trust this proof bundle."
        : "Cryptographic verification is incomplete or lacks a matching Trust Anchor.";

  return {
    verdict,
    summary,
    checks,
    recordSummary: payload
      ? {
          record_number: String(payload.record_number ?? bundle.record_number ?? ""),
          title: String(payload.title ?? ""),
          department: String(payload.department ?? ""),
          category: String(payload.category ?? ""),
          version: Number(payload.version ?? bundle.version ?? 1),
          record_action: String(payload.record_action ?? "ISSUED"),
          log_id: String(bundle.log_id ?? ""),
          checkpoint_seq: cp ? Number(cp.checkpoint_seq) : undefined,
          tree_size: cp ? Number(cp.tree_size) : undefined,
          checkpoint_timestamp: cp && typeof cp.timestamp === "string" ? cp.timestamp : undefined,
        }
      : undefined,
  };
}
