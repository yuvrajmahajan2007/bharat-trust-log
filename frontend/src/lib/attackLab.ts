import type {
  OfflineTrustAnchors,
  OfflineVerificationResult,
} from "./offlineVerifier";

export type VerifierModule = typeof import("./offlineVerifier");

export type AttackScenarioId =
  | "sibling_tamper"
  | "checkpoint_mismatch"
  | "metadata_tamper"
  | "invalid_proof"
  | "authority_sig_forgery"
  | "witness_sig_forgery"
  | "truncated_proof"
  | "cross_field_spoof";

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

export async function generateEd25519KeyPair(verifier: VerifierModule) {
  const { bytesToHex } = verifier;
  const kp = (await globalThis.crypto.subtle.generateKey(
    { name: "Ed25519" },
    true,
    ["sign", "verify"]
  )) as CryptoKeyPair;
  const rawPub = new Uint8Array(await globalThis.crypto.subtle.exportKey("raw", kp.publicKey));
  return { privateKey: kp.privateKey, publicKeyHex: bytesToHex(rawPub) };
}

export async function signDigestHex(
  verifier: VerifierModule,
  privateKey: CryptoKey,
  digestHex: string
): Promise<string> {
  const { bytesToHex } = verifier;
  const bytes = new Uint8Array(digestHex.length / 2);
  for (let i = 0; i < digestHex.length; i += 2) {
    bytes[i / 2] = parseInt(digestHex.slice(i, i + 2), 16);
  }
  const sig = new Uint8Array(await globalThis.crypto.subtle.sign("Ed25519", privateKey, bytes));
  return bytesToHex(sig);
}

export async function hashLeafHex(verifier: VerifierModule, docHashHex: string): Promise<string> {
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

export async function hashNodeHex(
  verifier: VerifierModule,
  leftHex: string,
  rightHex: string
): Promise<string> {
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

function largestPowerOfTwoLessThan(n: number): number {
  let k = 1;
  while (k * 2 < n) k *= 2;
  return k;
}

async function mthHex(verifier: VerifierModule, docHashes: string[]): Promise<string> {
  if (docHashes.length === 1) {
    return hashLeafHex(verifier, docHashes[0]);
  }
  const k = largestPowerOfTwoLessThan(docHashes.length);
  const left = await mthHex(verifier, docHashes.slice(0, k));
  const right = await mthHex(verifier, docHashes.slice(k));
  return hashNodeHex(verifier, left, right);
}

async function inclusionPathHex(
  verifier: VerifierModule,
  targetIndex: number,
  docHashes: string[]
): Promise<Array<{ hash: string; position: "left" | "right" }>> {
  const n = docHashes.length;
  if (n <= 1) return [];
  const k = largestPowerOfTwoLessThan(n);
  if (targetIndex < k) {
    const sub = await inclusionPathHex(verifier, targetIndex, docHashes.slice(0, k));
    const rightHash = await mthHex(verifier, docHashes.slice(k));
    return [...sub, { hash: rightHash, position: "right" }];
  }
  const sub = await inclusionPathHex(verifier, targetIndex - k, docHashes.slice(k));
  const leftHash = await mthHex(verifier, docHashes.slice(0, k));
  return [...sub, { hash: leftHash, position: "left" }];
}

export function flipHexPrefix(hex: string, prefixLen = 4): string {
  const head = hex.slice(0, prefixLen);
  const replacement = head === "0".repeat(prefixLen) ? "f".repeat(prefixLen) : "0".repeat(prefixLen);
  return `${replacement}${hex.slice(prefixLen)}`;
}

export interface KeyPairSet {
  auth: { privateKey: CryptoKey; publicKeyHex: string };
  wit: { privateKey: CryptoKey; publicKeyHex: string };
}

export async function buildSyntheticBundleForTree(
  verifier: VerifierModule,
  treeSize: number,
  targetIndex: number,
  keySet?: KeyPairSet,
  recordSuffix = "LAB001"
) {
  const { canonicalJsonStringify, sha256Hex } = verifier;
  const authKeys = keySet?.auth ?? (await generateEd25519KeyPair(verifier));
  const witKeys = keySet?.wit ?? (await generateEd25519KeyPair(verifier));

  const canonical_payload = {
    record_number: `BTL-2026-${recordSuffix}`,
    log_index: targetIndex,
    title: `Synthetic Lab Certificate ${recordSuffix}`,
    department: "State Revenue & Land Records",
    category: "Certificate",
    issued_by: "Lab Synthetic Officer",
    recipient_name: "Synthetic Citizen",
    summary: `In-memory ${treeSize}-leaf RFC 9162 synthetic proof bundle.`,
    metadata: {},
    previous_hash: "0".repeat(64),
    record_action: "ISSUED",
    version: 1,
    parent_record_number: "",
    commitment_salt: "a".repeat(64),
  };

  const docHashes: string[] = [];
  for (let i = 0; i < treeSize; i++) {
    if (i === targetIndex) {
      docHashes.push(await sha256Hex(canonicalJsonStringify(canonical_payload)));
    } else {
      docHashes.push(await sha256Hex(`synthetic-leaf-${recordSuffix}-${i}`));
    }
  }

  const targetDocHash = docHashes[targetIndex];
  const merkle_root = await mthHex(verifier, docHashes);
  const merkle_proof = await inclusionPathHex(verifier, targetIndex, docHashes);

  const signature_hex = await signDigestHex(verifier, authKeys.privateKey, targetDocHash);
  const log_id = "bharat-trust-log-lab-v1";
  const checkpoint_seq = 1;
  const timestamp = "2026-12-30T18:00:00.000000+00:00";

  const checkpoint_hash = await sha256Hex(
    canonicalJsonStringify({ log_id, checkpoint_seq, tree_size: treeSize, merkle_root, timestamp })
  );
  const cp_sig = await signDigestHex(verifier, authKeys.privateKey, checkpoint_hash);

  const accepted_at = "2026-12-30T18:00:01.000000+00:00";
  const receipt_hash = await sha256Hex(
    canonicalJsonStringify({
      log_id,
      checkpoint_seq,
      tree_size: treeSize,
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
    record_number: canonical_payload.record_number,
    log_index: targetIndex,
    version: 1,
    tree_size: treeSize,
    canonical_payload,
    document_hash: targetDocHash,
    signature_hex,
    public_key_hex: authKeys.publicKeyHex,
    merkle_proof,
    checkpoint: {
      log_id,
      checkpoint_seq,
      tree_size: treeSize,
      merkle_root,
      timestamp,
      checkpoint_hash,
      signature_hex: cp_sig,
      public_key_hex: authKeys.publicKeyHex,
    },
    witness_receipt: {
      log_id,
      checkpoint_seq,
      tree_size: treeSize,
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

export async function buildSyntheticThreeLeafBundle(verifier: VerifierModule) {
  return buildSyntheticBundleForTree(verifier, 3, 0);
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
  } else if (scenario === "invalid_proof") {
    title = "4. Invalid / Malformed Merkle Inclusion Proof";
    description =
      "Flips merkle_proof[0].position from 'right' to 'left', violating RFC 9162 bit-path (fn/sn) ordering for leaf_index=0, tree_size=3.";
    expectedOutcome = "INVALID (merkle check must FAIL on RFC 9162 bit-path position/root validation)";
    mutatedFieldLabel = "merkle_proof[0].position";
    originalValue = bundle.merkle_proof[0].position;
    tamperedValue = "left";
    tampered.merkle_proof[0].position = "left";
  } else if (scenario === "authority_sig_forgery") {
    title = "5. Authority Ed25519 Signature Forgery";
    description =
      "Forges bytes in signature_hex (or substitutes an untrusted Authority signature) without modifying the document payload or hash.";
    expectedOutcome = "INVALID (record_sig check must FAIL)";
    mutatedFieldLabel = "bundle.signature_hex";
    originalValue = bundle.signature_hex;
    tamperedValue = flipHexPrefix(originalValue, 4);
    tampered.signature_hex = tamperedValue;
  } else if (scenario === "witness_sig_forgery") {
    title = "6. Witness Receipt Signature Forgery";
    description =
      "Alters witness_receipt.witness_signature_hex while leaving the Authority record, Merkle proof, and checkpoint intact.";
    expectedOutcome = "INVALID (witness_sig check must FAIL)";
    mutatedFieldLabel = "witness_receipt.witness_signature_hex";
    originalValue = bundle.witness_receipt.witness_signature_hex;
    tamperedValue = flipHexPrefix(originalValue, 4);
    tampered.witness_receipt.witness_signature_hex = tamperedValue;
  } else if (scenario === "truncated_proof") {
    title = "7. Truncated Merkle Inclusion Proof";
    description =
      "Drops the final sibling step from the 3-leaf inclusion proof so verification fails to reach the tree root (sn != 0).";
    expectedOutcome = "INVALID (merkle check must FAIL as incomplete proof)";
    mutatedFieldLabel = "merkle_proof.length";
    originalValue = `${bundle.merkle_proof.length} step(s)`;
    tampered.merkle_proof = tampered.merkle_proof.slice(0, 1);
    tamperedValue = `${tampered.merkle_proof.length} step(s)`;
  } else {
    title = "8. Cross-Field tree_size / checkpoint_seq Spoofing";
    description =
      "Alters top-level bundle.tree_size and witness_receipt.checkpoint_seq while keeping canonical_payload and checkpoint intact.";
    expectedOutcome = "INVALID (bundle_consistency check must FAIL on tree_size and checkpoint_seq mismatches)";
    mutatedFieldLabel = "bundle.tree_size & witness_receipt.checkpoint_seq";
    originalValue = `tree_size=${bundle.tree_size}, checkpoint_seq=${bundle.witness_receipt.checkpoint_seq}`;
    tampered.tree_size = bundle.tree_size + 1;
    tampered.witness_receipt.checkpoint_seq = bundle.witness_receipt.checkpoint_seq + 1;
    tamperedValue = `tree_size=${tampered.tree_size}, checkpoint_seq=${tampered.witness_receipt.checkpoint_seq}`;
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
  if (
    (scenario === "invalid_proof" || scenario === "truncated_proof") &&
    !merkleTrace.valid &&
    !failureReasons.some((r) => r.includes(merkleTrace.reason))
  ) {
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
