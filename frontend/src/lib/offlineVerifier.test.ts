import assert from "node:assert/strict";
import test from "node:test";

const {
  bytesToHex,
  canonicalJsonStringify,
  sha256Hex,
  traceMerkleInclusion,
  verifyProofBundleOffline,
} = (await import(new URL("./offlineVerifier.ts", import.meta.url).href)) as typeof import("./offlineVerifier");

async function generateEd25519KeyPair() {
  const kp = (await globalThis.crypto.subtle.generateKey(
    { name: "Ed25519" },
    true,
    ["sign", "verify"]
  )) as CryptoKeyPair;
  const rawPub = new Uint8Array(await globalThis.crypto.subtle.exportKey("raw", kp.publicKey));
  return { privateKey: kp.privateKey, publicKeyHex: bytesToHex(rawPub) };
}

async function signDigestHex(privateKey: CryptoKey, digestHex: string): Promise<string> {
  const bytes = new Uint8Array(digestHex.length / 2);
  for (let i = 0; i < digestHex.length; i += 2) {
    bytes[i / 2] = parseInt(digestHex.slice(i, i + 2), 16);
  }
  const sig = new Uint8Array(await globalThis.crypto.subtle.sign("Ed25519", privateKey, bytes));
  return bytesToHex(sig);
}

async function computeSingleLeafRfc9162Root(docHashHex: string): Promise<string> {
  const docBytes = new Uint8Array(docHashHex.length / 2);
  for (let i = 0; i < docHashHex.length; i += 2) {
    docBytes[i / 2] = parseInt(docHashHex.slice(i, i + 2), 16);
  }
  const leafInput = new Uint8Array(1 + docBytes.length);
  leafInput[0] = 0x00;
  leafInput.set(docBytes, 1);
  const digest = await globalThis.crypto.subtle.digest("SHA-256", leafInput);
  return bytesToHex(new Uint8Array(digest));
}

async function buildSignedBundle() {
  const authKeys = await generateEd25519KeyPair();
  const witKeys = await generateEd25519KeyPair();

  const canonical_payload = {
    record_number: "BTL-2026-000013",
    log_index: 0,
    title: "Test Certificate",
    department: "Revenue",
    category: "Certificate",
    issued_by: "QA Officer",
    recipient_name: "Citizen Test",
    summary: "Bundle consistency test",
    metadata: {},
    previous_hash: "0".repeat(64),
    record_action: "ISSUED",
    version: 1,
    parent_record_number: "",
    commitment_salt: "a".repeat(64),
  };

  const document_hash = await sha256Hex(canonicalJsonStringify(canonical_payload));
  const signature_hex = await signDigestHex(authKeys.privateKey, document_hash);
  const merkle_root = await computeSingleLeafRfc9162Root(document_hash);

  const log_id = "bharat-trust-log-authority-v1";
  const checkpoint_seq = 1;
  const tree_size = 1;
  const timestamp = "2026-12-30T16:16:29.409022+00:00";

  const checkpoint_hash = await sha256Hex(
    canonicalJsonStringify({ log_id, checkpoint_seq, tree_size, merkle_root, timestamp })
  );
  const cp_sig = await signDigestHex(authKeys.privateKey, checkpoint_hash);

  const accepted_at = "2026-12-30T16:16:30.000000+00:00";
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
  const witness_signature_hex = await signDigestHex(witKeys.privateKey, receipt_hash);

  const bundle = {
    log_id,
    record_id: "11111111-1111-1111-1111-111111111111",
    record_number: "BTL-2026-000013",
    log_index: 0,
    version: 1,
    tree_size,
    canonical_payload,
    document_hash,
    signature_hex,
    public_key_hex: authKeys.publicKeyHex,
    merkle_proof: [],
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

  return {
    bundle,
    trustAnchors: {
      trustedAuthorityPubHex: authKeys.publicKeyHex,
      trustedWitnessPubHex: witKeys.publicKeyHex,
    },
  };
}

test("original untouched proof bundle returns VALID", async () => {
  const { bundle, trustAnchors } = await buildSignedBundle();
  const res = await verifyProofBundleOffline(JSON.stringify(bundle), trustAnchors);
  assert.equal(res.verdict, "VALID");
  const cons = res.checks.find((c) => c.id === "bundle_consistency");
  assert.equal(cons?.state, "PASS");
});

test("modifying any duplicated top-level or witness metadata field returns INVALID", async () => {
  const { bundle, trustAnchors } = await buildSignedBundle();

  const cases: Array<{ name: string; mutate: (b: typeof bundle) => void; expectedSubstr: string }> = [
    {
      name: "top-level record_number",
      mutate: (b) => {
        b.record_number = "BTL-9999-FAKE";
      },
      expectedSubstr: "record_number mismatch",
    },
    {
      name: "top-level log_index",
      mutate: (b) => {
        b.log_index = 99;
      },
      expectedSubstr: "log_index mismatch",
    },
    {
      name: "top-level version",
      mutate: (b) => {
        b.version = 2;
      },
      expectedSubstr: "version mismatch",
    },
    {
      name: "top-level tree_size",
      mutate: (b) => {
        b.tree_size = 5;
      },
      expectedSubstr: "tree_size mismatch",
    },
    {
      name: "top-level log_id",
      mutate: (b) => {
        b.log_id = "forged-log";
      },
      expectedSubstr: "log_id mismatch",
    },
    {
      name: "witness_receipt.tree_size",
      mutate: (b) => {
        b.witness_receipt.tree_size = 2;
      },
      expectedSubstr: "tree_size mismatch",
    },
    {
      name: "witness_receipt.log_id",
      mutate: (b) => {
        b.witness_receipt.log_id = "forged-witness-log";
      },
      expectedSubstr: "log_id mismatch",
    },
    {
      name: "witness_receipt.checkpoint_seq",
      mutate: (b) => {
        b.witness_receipt.checkpoint_seq = 99;
      },
      expectedSubstr: "checkpoint_seq mismatch",
    },
  ];

  for (const tc of cases) {
    const tampered = structuredClone(bundle);
    tc.mutate(tampered);
    const res = await verifyProofBundleOffline(JSON.stringify(tampered), trustAnchors);
    assert.equal(res.verdict, "INVALID", `Expected INVALID for ${tc.name}`);
    const cons = res.checks.find((c) => c.id === "bundle_consistency");
    assert.equal(cons?.state, "FAIL", `Expected bundle_consistency FAIL for ${tc.name}`);
    assert.ok(cons?.detail.includes(tc.expectedSubstr), `Expected '${tc.expectedSubstr}' in '${cons?.detail}'`);
  }
});

async function hashNodeHex(leftHex: string, rightHex: string): Promise<string> {
  const left = new Uint8Array(leftHex.match(/.{2}/g)!.map((b) => parseInt(b, 16)));
  const right = new Uint8Array(rightHex.match(/.{2}/g)!.map((b) => parseInt(b, 16)));
  const buf = new Uint8Array(1 + 64);
  buf[0] = 0x01;
  buf.set(left, 1);
  buf.set(right, 33);
  const digest = await globalThis.crypto.subtle.digest("SHA-256", buf);
  return bytesToHex(new Uint8Array(digest));
}

test("traceMerkleInclusion verifies multi-leaf RFC 9162 proof, single-leaf tree, and rejects invalid proofs", async () => {
  const d0 = await sha256Hex("doc-0");
  const d1 = await sha256Hex("doc-1");
  const d2 = await sha256Hex("doc-2");

  const l0 = await computeSingleLeafRfc9162Root(d0);
  const l1 = await computeSingleLeafRfc9162Root(d1);
  const l2 = await computeSingleLeafRfc9162Root(d2);

  // Single-leaf edge case (tree_size = 1)
  const singleRes = await traceMerkleInclusion(d0, [], l0, 0, 1);
  assert.equal(singleRes.valid, true);
  assert.equal(singleRes.singleLeaf, true);
  assert.equal(singleRes.computedRoot, l0);

  // Non-power-of-two 3-leaf RFC 9162 tree: k = 2 -> root = H(0x01 || H(0x01 || l0 || l1) || l2)
  const n01 = await hashNodeHex(l0, l1);
  const root3 = await hashNodeHex(n01, l2);

  // Proof for leaf index 0 in tree_size = 3: [ {hash: l1, position: "right"}, {hash: l2, position: "right"} ]
  const proof0 = [
    { hash: l1, position: "right" },
    { hash: l2, position: "right" },
  ];
  const validTrace = await traceMerkleInclusion(d0, proof0, root3, 0, 3);
  assert.equal(validTrace.valid, true);
  assert.equal(validTrace.leafHash, l0);
  assert.equal(validTrace.steps.length, 2);
  assert.equal(validTrace.steps[0].parentHash, n01);
  assert.equal(validTrace.steps[1].parentHash, root3);
  assert.equal(validTrace.computedRoot, root3);

  // Invalid sibling hash -> FAIL
  const badSibling = await traceMerkleInclusion(
    d0,
    [{ hash: "ff".repeat(32), position: "right" }, { hash: l2, position: "right" }],
    root3,
    0,
    3
  );
  assert.equal(badSibling.valid, false);
  assert.notEqual(badSibling.computedRoot, root3);

  // Missing / invalid checkpoint root -> FAIL
  const missingRoot = await traceMerkleInclusion(d0, proof0, "", 0, 3);
  assert.equal(missingRoot.valid, false);

  // Invalid hex encoding -> FAIL
  const badHex = await traceMerkleInclusion("not-hex", proof0, root3, 0, 3);
  assert.equal(badHex.valid, false);

  // Incomplete proof for tree_size = 3 -> FAIL
  const incomplete = await traceMerkleInclusion(d0, [{ hash: l1, position: "right" }], root3, 0, 3);
  assert.equal(incomplete.valid, false);
});
