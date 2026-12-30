import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { verifyProofBundleOffline } from "../src/lib/offlineVerifier.ts";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const samplesDir = path.resolve(__dirname, "..", "..", "docs", "samples");
const anchors = JSON.parse(
  fs.readFileSync(path.join(samplesDir, "synthetic_trust_anchors.json"), "utf8"),
);

function loadSample(filename) {
  return fs.readFileSync(path.join(samplesDir, filename), "utf8");
}

test("synthetic_valid.btl-proof.json verifies as VALID across all 8 checks", async () => {
  const res = await verifyProofBundleOffline(loadSample("synthetic_valid.btl-proof.json"), anchors);
  assert.equal(res.verdict, "VALID");
  assert.equal(res.checks.length, 8);
  assert.deepEqual(
    res.checks.filter((c) => c.state !== "PASS").map((c) => c.id),
    [],
  );
});

test("synthetic_tampered_payload.btl-proof.json fails sha256 check as INVALID", async () => {
  const res = await verifyProofBundleOffline(
    loadSample("synthetic_tampered_payload.btl-proof.json"),
    anchors,
  );
  assert.equal(res.verdict, "INVALID");
  const failed = res.checks.filter((c) => c.state === "FAIL").map((c) => c.id);
  assert.ok(failed.includes("sha256"), `Expected sha256 in failed checks, got: ${failed}`);
});

test("synthetic_tampered_authority_sig.btl-proof.json fails record_sig check as INVALID", async () => {
  const res = await verifyProofBundleOffline(
    loadSample("synthetic_tampered_authority_sig.btl-proof.json"),
    anchors,
  );
  assert.equal(res.verdict, "INVALID");
  const failed = res.checks.filter((c) => c.state === "FAIL").map((c) => c.id);
  assert.ok(failed.includes("record_sig"), `Expected record_sig in failed checks, got: ${failed}`);
});

test("synthetic_tampered_witness_sig.btl-proof.json fails witness_sig check as INVALID", async () => {
  const res = await verifyProofBundleOffline(
    loadSample("synthetic_tampered_witness_sig.btl-proof.json"),
    anchors,
  );
  assert.equal(res.verdict, "INVALID");
  const failed = res.checks.filter((c) => c.state === "FAIL").map((c) => c.id);
  assert.ok(failed.includes("witness_sig"), `Expected witness_sig in failed checks, got: ${failed}`);
});
