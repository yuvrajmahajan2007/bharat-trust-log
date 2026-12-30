import type {
  OfflineTrustAnchors,
  OfflineVerificationResult,
} from "./offlineVerifier";

export type VerifierModule = typeof import("./offlineVerifier");

export type AttackScenarioId =
  | "sibling_tamper"
  | "checkpoint_mismatch"
  | "metadata_tamper"
  | "invalid_proof";

export interface AttackLabReport {
  id: AttackScenarioId;
  title: string;
  description: string;
  baselineResult: OfflineVerificationResult;
  attackedResult: OfflineVerificationResult;
  expectedOutcome: string;
  actualOutcome: string;
  failingCheckIds: string[];
  failureReasons: string[];
  mutatedFieldLabel: string;
  originalValue: string;
  tamperedValue: string;
  merkleTraceValid: boolean;
}

async function generateEd25519KeyPair(verifier: VerifierModule) {
  const { bytesToHex } = verifier;
  const kp = (await globalThis.crypto.subtle.generateKey(
    { name: "Ed25519" },
    true,
    ["sign", "verify"]
  )) as CryptoKeyPair;
  const rawPub = new Uint8Array(await globalThis.crypto.subtle.exportKey("raw", kp.publicKey));
  return { privateKey: kp.privateKey, publicKeyHex: bytesToHex(rawPub) };
}

async function signDigestHex(verifier: VerifierModule, privateKey: CryptoKey, digestHex: string): Promise<string> {
  const { bytesToHex } = verifier;
  const bytes = new Uint8Array(digestHex.length / 2);
  for (let i = 0; i < digestHex.length; i += 2) {
    bytes[i / 2] = parseInt(digestHex.slice(i, i + 2), 16);
  }
  const sig = new Uint8Array(await globalThis.crypto.subtle.sign("Ed25519", privateKey, bytes));
  return bytesToHex(sig);
}

async function hashLeafHex(verifier: VerifierModule, docHashHex: string): Promise<string> {
  const { bytesToHex } = verifier;
  const docBytes = new Uint8Array(docHashHex.length / 2);
  for (let i = 0; i < docHashHex.length; i += 2) {
    docBytes[i / 2] = parseInt(docHashHex.slice(i, i + 2), 16);
  }
  const buf = new Uint8Array(1 + docBytes.length);
  buf[0] = 0x00;
  buf.set(docBytes, 1);
  const digest = await globalThis.crypto.subtle.digest("SHA-256", buf);
  return bytesToHex(new Uint8Array(digest));
}

async function hashNodeHex(verifier: VerifierModule, leftHex: string, rightHex: string): Promise<string> {
  const { bytesToHex } = verifier;
  const left = new Uint8Array(leftHex.length / 2);
  const right = new Uint8Array(rightHex.length / 2);
  for (let i = 0; i < leftHex.length; i += 2) {
    left[i / 2] = parseInt(leftHex.slice(i, i + 2), 16);
    right[i / 2] = parseInt(rightHex.slice(i, i + 2), 16);
  }
  const buf = new Uint8Array(1 + 64);
  buf[0] = 0x01;
  buf.set(left, 1);
  buf.set(right, 33);
  const digest = await globalThis.crypto.subtle.digest("SHA-256", buf);
  return bytesToHex(new Uint8Array(digest));
}

function flipHexPrefix(hex: string, prefixLen = 4): string {
  const head = hex.slice(0, prefixLen);
  const replacement = head === "0".repeat(prefixLen) ? "f".repeat(prefixLen) : "0".repeat(prefixLen);
  return `${replacement}${hex.slice(prefixLen)}`;
}

export async function buildSyntheticThreeLeafBundle(verifier: VerifierModule) {
  const { canonicalJsonStringify, sha256Hex } = verifier;
  const authKeys = await generateEd25519KeyPair(verifier);
  const witKeys = await generateEd25519KeyPair(verifier);

  const canonical_payload = {
    record_number: "BTL-2026-LAB001",
    log_index: 0,
    title: "Synthetic Lab Certificate",
    department: "State Revenue & Land Records",
    category: "Certificate",
    issued_by: "Lab Synthetic Officer",
    recipient_name: "Synthetic Citizen",
    summary: "In-memory 3-leaf RFC 9162 synthetic proof bundle.",
    metadata: {},
    previous_hash: "0".repeat(64),
    record_action: "ISSUED",
    version: 1,
    parent_record_number: "",
    commitment_salt: "a".repeat(64),
  };

  const d0 = await sha256Hex(canonicalJsonStringify(canonical_payload));
  const d1 = await sha256Hex("synthetic-leaf-1");
  const d2 = await sha256Hex("synthetic-leaf-2");

  const l0 = await hashLeafHex(verifier, d0);
  const l1 = await hashLeafHex(verifier, d1);
  const l2 = await hashLeafHex(verifier, d2);

  // Non-power-of-two 3-leaf RFC 9162 tree: k = 2 -> root = H(0x01 || H(0x01 || l0 || l1) || l2)
  const n01 = await hashNodeHex(verifier, l0, l1);
  const merkle_root = await hashNodeHex(verifier, n01, l2);

  const signature_hex = await signDigestHex(verifier, authKeys.privateKey, d0);
  const log_id = "bharat-trust-log-lab-v1";
  const checkpoint_seq = 1;
  const tree_size = 3;
  const timestamp = "2026-12-30T18:00:00.000000+00:00";

  const checkpoint_hash = await sha256Hex(
    canonicalJsonStringify({ log_id, checkpoint_seq, tree_size, merkle_root, timestamp })
  );
  const cp_sig = await signDigestHex(verifier, authKeys.privateKey, checkpoint_hash);

  const accepted_at = "2026-12-30T18:00:01.000000+00:00";
  const receipt_hash = await sha256Hex(
    canonicalJsonStringify({
      log_id,
      checkpoint_seq,
      tree_size,
      merkle_root,
      checkpoint_hash,
      accepted_at,
      witness_public_key_hex: witKeys.publicKeyHex,
    })
  );
  const witness_signature_hex = await signDigestHex(verifier, witKeys.privateKey, receipt_hash);

  const bundle = {
    log_id,
    record_id: "00000000-0000-4000-8000-000000000001",
    record_number: "BTL-2026-LAB001",
    log_index: 0,
    version: 1,
    tree_size,
    canonical_payload,
    document_hash: d0,
    signature_hex,
    public_key_hex: authKeys.publicKeyHex,
    merkle_proof: [
      { hash: l1, position: "right" },
      { hash: l2, position: "right" },
    ],
    checkpoint: {
      log_id,
      checkpoint_seq,
      tree_size,
      merkle_root,
      timestamp,
      checkpoint_hash,
      signature_hex: cp_sig,
      public_key_hex: authKeys.publicKeyHex,
    },
    witness_receipt: {
      log_id,
      checkpoint_seq,
      tree_size,
      merkle_root,
      checkpoint_hash,
      accepted_at,
      receipt_hash,
      witness_signature_hex,
      witness_public_key_hex: witKeys.publicKeyHex,
    },
  };

  const trustAnchors: OfflineTrustAnchors = {
    trustedAuthorityPubHex: authKeys.publicKeyHex,
    trustedWitnessPubHex: witKeys.publicKeyHex,
  };

  return { bundle, trustAnchors };
}

export async function runAttackLabScenario(
  scenario: AttackScenarioId,
  verifier: VerifierModule
): Promise<AttackLabReport> {
  const { traceMerkleInclusion, verifyProofBundleOffline } = verifier;
  const { bundle, trustAnchors } = await buildSyntheticThreeLeafBundle(verifier);
  const baselineResult = await verifyProofBundleOffline(JSON.stringify(bundle), trustAnchors);
  const tampered = structuredClone(bundle);

  let title = "";
  let description = "";
  let expectedOutcome = "";
  let mutatedFieldLabel = "";
  let originalValue = "";
  let tamperedValue = "";

  if (scenario === "sibling_tamper") {
    title = "1. Merkle Sibling Hash Tampering";
    description =
      "Alters one sibling hash inside merkle_proof[0] while keeping the signed record, checkpoint, and witness receipt untouched.";
    expectedOutcome = "INVALID (merkle check must FAIL because recomputed root does not match checkpoint merkle_root)";
    mutatedFieldLabel = "merkle_proof[0].hash";
    originalValue = bundle.merkle_proof[0].hash;
    tamperedValue = flipHexPrefix(originalValue, 4);
    tampered.merkle_proof[0].hash = tamperedValue;
  } else if (scenario === "checkpoint_mismatch") {
    title = "2. Checkpoint / Merkle Root Mismatch";
    description =
      "Substitutes a conflicting merkle_root inside checkpoint while keeping the Authority checkpoint_hash and Witness receipt unchanged.";
    expectedOutcome = "INVALID (merkle, checkpoint_sig, and witness_sig checks must FAIL)";
    mutatedFieldLabel = "checkpoint.merkle_root";
    originalValue = bundle.checkpoint.merkle_root;
    tamperedValue = flipHexPrefix(originalValue, 4);
    tampered.checkpoint.merkle_root = tamperedValue;
  } else if (scenario === "metadata_tamper") {
    title = "3. Proof Bundle Metadata Tampering";
    description =
      "Spoofs top-level bundle.record_number while keeping canonical_payload.record_number and all cryptographic signatures untouched.";
    expectedOutcome = "INVALID (bundle_consistency check must FAIL even though all 7 cryptographic checks pass)";
    mutatedFieldLabel = "bundle.record_number";
    originalValue = bundle.record_number;
    tamperedValue = "BTL-9999-FAKE";
    tampered.record_number = tamperedValue;
  } else {
    title = "4. Invalid / Malformed Merkle Inclusion Proof";
    description =
      "Flips merkle_proof[0].position from 'right' to 'left', violating RFC 9162 bit-path (fn/sn) ordering for leaf_index=0, tree_size=3.";
    expectedOutcome = "INVALID (merkle check must FAIL on RFC 9162 bit-path position/root validation)";
    mutatedFieldLabel = "merkle_proof[0].position";
    originalValue = bundle.merkle_proof[0].position;
    tamperedValue = "left";
    tampered.merkle_proof[0].position = tamperedValue;
  }

  const attackedResult = await verifyProofBundleOffline(JSON.stringify(tampered), trustAnchors);
  const merkleTrace = await traceMerkleInclusion(
    tampered.document_hash,
    tampered.merkle_proof,
    tampered.checkpoint.merkle_root,
    tampered.log_index,
    tampered.checkpoint.tree_size
  );

  const failingChecks = attackedResult.checks.filter((c) => c.state === "FAIL");
  const failingCheckIds = failingChecks.map((c) => c.id);
  const failureReasons = failingChecks.map((c) => `${c.label}: ${c.detail}`);
  if (scenario === "invalid_proof" && !merkleTrace.valid && !failureReasons.some((r) => r.includes(merkleTrace.reason))) {
    failureReasons.push(`RFC 9162 Trace: ${merkleTrace.reason}`);
  }

  const actualOutcome = `${attackedResult.verdict} (failing checks: ${failingCheckIds.join(", ") || "none"})`;

  return {
    id: scenario,
    title,
    description,
    baselineResult,
    attackedResult,
    expectedOutcome,
    actualOutcome,
    failingCheckIds,
    failureReasons,
    mutatedFieldLabel,
    originalValue,
    tamperedValue,
    merkleTraceValid: merkleTrace.valid,
  };
}
