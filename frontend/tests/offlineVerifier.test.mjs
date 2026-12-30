import assert from "node:assert/strict";
import crypto from "node:crypto";
import {
  canonicalJsonStringify,
  verifyMerkleInclusionOffline,
  verifyProofBundleOffline,
} from "../src/lib/offlineVerifier.ts";

function canonicalJson(obj) {
  return canonicalJsonStringify(obj);
}

function sha256Hex(input) {
  return crypto.createHash("sha256").update(input).digest("hex");
}

function rawEd25519PubHex(keyObj) {
  const der = keyObj.export({ type: "spki", format: "der" });
  return der.subarray(der.length - 32).toString("hex");
}

function signDigestHex(privKey, digestHex) {
  return crypto.sign(null, Buffer.from(digestHex, "hex"), privKey).toString("hex");
}

function makeValidBundle() {
  const authPair = crypto.generateKeyPairSync("ed25519");
  const witPair = crypto.generateKeyPairSync("ed25519");
  const authPubHex = rawEd25519PubHex(authPair.publicKey);
  const witPubHex = rawEd25519PubHex(witPair.publicKey);

  const canonical_payload = {
    category: "Land Record Extract",
    commitment_salt: "a".repeat(64),
    department: "Revenue",
    issued_by: "Synthetic Officer",
    log_index: 0,
    metadata: { synthetic: true },
    parent_record_number: "",
    previous_hash: "0".repeat(64),
    recipient_name: "Synthetic Holder",
    record_action: "ISSUED",
    record_number: "BTL-OFFLINE-0001",
    summary: "Synthetic test record",
    title: "Offline Test Extract",
    version: 1,
  };

  const document_hash = sha256Hex(Buffer.from(canonicalJson(canonical_payload), "utf-8"));
  const signature_hex = signDigestHex(authPair.privateKey, document_hash);
  const leafHash = crypto
    .createHash("sha256")
    .update(Buffer.concat([Buffer.from([0x00]), Buffer.from(document_hash, "hex")]))
    .digest("hex");

  const cpBase = {
    checkpoint_seq: 1,
    log_id: "offline-test-log",
    merkle_root: leafHash,
    timestamp: "2026-12-18T12:00:00+00:00",
    tree_size: 1,
  };
  const checkpoint_hash = sha256Hex(Buffer.from(canonicalJson(cpBase), "utf-8"));
  const checkpoint = {
    ...cpBase,
    checkpoint_hash,
    signature_hex: signDigestHex(authPair.privateKey, checkpoint_hash),
    public_key_hex: authPubHex,
    signing_key_id: "auth-ed25519-v1",
  };

  const accepted_at = "2026-12-18T12:00:01+00:00";
  const recBase = {
    accepted_at,
    checkpoint_hash,
    checkpoint_seq: 1,
    log_id: "offline-test-log",
    merkle_root: leafHash,
    tree_size: 1,
    witness_public_key_hex: witPubHex,
  };
  const receipt_hash = sha256Hex(Buffer.from(canonicalJson(recBase), "utf-8"));
  const witness_receipt = {
    ...recBase,
    receipt_hash,
    witness_signature_hex: signDigestHex(witPair.privateKey, receipt_hash),
  };

  const bundle = {
    bundle_version: "1.0",
    log_id: "offline-test-log",
    record_number: "BTL-OFFLINE-0001",
    log_index: 0,
    version: 1,
    tree_size: 1,
    canonical_payload,
    document_hash,
    signature_hex,
    public_key_hex: authPubHex,
    merkle_proof: [],
    checkpoint,
    witness_receipt,
  };

  return { bundle, authPubHex, witPubHex };
}

async function run() {
  const { bundle, authPubHex, witPubHex } = makeValidBundle();
  const anchors = { trustedAuthorityPubHex: authPubHex, trustedWitnessPubHex: witPubHex };

  // 1. Valid bundle passes
  const rValid = await verifyProofBundleOffline(JSON.stringify(bundle), anchors);
  assert.equal(rValid.verdict, "VALID", `Expected VALID, got ${rValid.verdict}: ${JSON.stringify(rValid.checks)}`);

  // 2. Modified payload (or modified commitment_salt) fails
  const bBadPayload = structuredClone(bundle);
  bBadPayload.canonical_payload.summary = "TAMPERED";
  assert.equal((await verifyProofBundleOffline(JSON.stringify(bBadPayload), anchors)).verdict, "INVALID");

  const bBadSalt = structuredClone(bundle);
  bBadSalt.canonical_payload.commitment_salt = "b".repeat(64);
  assert.equal((await verifyProofBundleOffline(JSON.stringify(bBadSalt), anchors)).verdict, "INVALID");

  // 3. Modified document_hash fails
  const bBadHash = structuredClone(bundle);
  bBadHash.document_hash = "0".repeat(64);
  assert.equal((await verifyProofBundleOffline(JSON.stringify(bBadHash), anchors)).verdict, "INVALID");

  // 4. Modified signature fails
  const bBadSig = structuredClone(bundle);
  bBadSig.signature_hex = "0".repeat(128);
  assert.equal((await verifyProofBundleOffline(JSON.stringify(bBadSig), anchors)).verdict, "INVALID");

  // 5. Modified Merkle proof fails
  const bBadMerkle = structuredClone(bundle);
  bBadMerkle.merkle_proof = [{ hash: "1".repeat(64), position: "right" }];
  assert.equal((await verifyProofBundleOffline(JSON.stringify(bBadMerkle), anchors)).verdict, "INVALID");

  // 6. Modified checkpoint fails
  const bBadCp = structuredClone(bundle);
  bBadCp.checkpoint.tree_size = 99;
  assert.equal((await verifyProofBundleOffline(JSON.stringify(bBadCp), anchors)).verdict, "INVALID");

  // 7. Modified witness receipt fails
  const bBadWit = structuredClone(bundle);
  bBadWit.witness_receipt.witness_signature_hex = "a".repeat(128);
  assert.equal((await verifyProofBundleOffline(JSON.stringify(bBadWit), anchors)).verdict, "INVALID");

  // 8. Untrusted / missing trust anchors must NOT return VALID
  const rUntrusted = await verifyProofBundleOffline(JSON.stringify(bundle), {
    trustedAuthorityPubHex: "f".repeat(64),
    trustedWitnessPubHex: witPubHex,
  });
  assert.equal(rUntrusted.verdict, "INCOMPLETE_OR_UNTRUSTED");

  const rNoAnchors = await verifyProofBundleOffline(JSON.stringify(bundle), {});
  assert.equal(rNoAnchors.verdict, "INCOMPLETE_OR_UNTRUSTED");

  // 9. Missing fields produce INCOMPLETE_OR_UNTRUSTED
  const bMissing = structuredClone(bundle);
  delete bMissing.witness_receipt;
  assert.equal((await verifyProofBundleOffline(JSON.stringify(bMissing), anchors)).verdict, "INCOMPLETE_OR_UNTRUSTED");

  // 10. RFC 9162 unbalanced inclusion proof verification for non-power-of-2 (5) and power-of-2 (8) trees
  function hashLeaf(hex) {
    return crypto.createHash("sha256").update(Buffer.concat([Buffer.from([0x00]), Buffer.from(hex, "hex")])).digest();
  }
  function hashNode(l, r) {
    return crypto.createHash("sha256").update(Buffer.concat([Buffer.from([0x01]), l, r])).digest();
  }
  function mth(leaves) {
    if (leaves.length === 1) return hashLeaf(leaves[0]);
    const k = 1 << (Math.floor(Math.log2(leaves.length - 1)));
    return hashNode(mth(leaves.slice(0, k)), mth(leaves.slice(k)));
  }
  function rfcPath(m, leaves) {
    if (leaves.length <= 1) return [];
    const k = 1 << (Math.floor(Math.log2(leaves.length - 1)));
    if (m < k) {
      return [...rfcPath(m, leaves.slice(0, k)), { hash: mth(leaves.slice(k)).toString("hex"), position: "right" }];
    }
    return [...rfcPath(m - k, leaves.slice(k)), { hash: mth(leaves.slice(0, k)).toString("hex"), position: "left" }];
  }

  for (const size of [5, 8]) {
    const leaves = Array.from({ length: size }, (_, i) => sha256Hex(`rfc-leaf-${size}-${i}`));
    const rootHex = mth(leaves).toString("hex");
    for (let idx = 0; idx < size; idx++) {
      const p = rfcPath(idx, leaves);
      assert.equal(await verifyMerkleInclusionOffline(leaves[idx], p, rootHex, idx, size), true);
      assert.equal(await verifyMerkleInclusionOffline(leaves[idx], p, rootHex, (idx + 1) % size, size), false);
      assert.equal(await verifyMerkleInclusionOffline(leaves[idx], p, rootHex, idx, size * 2), false);
    }
  }

  console.log("ALL 10 OFFLINE WEBCRYPTO & RFC 9162 VERIFIER TESTS PASSED");
}

run();
