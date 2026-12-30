import assert from "node:assert/strict";
import test from "node:test";
import type { VerifierModule } from "./attackLab";

const verifier = (await import(
  new URL("./offlineVerifier.ts", import.meta.url).href
)) as VerifierModule;
const { buildSyntheticThreeLeafBundle, runAttackLabScenario } = (await import(
  new URL("./attackLab.ts", import.meta.url).href
)) as typeof import("./attackLab");

test("synthetic 3-leaf baseline proof bundle passes all 8 verification checks (VALID)", async () => {
  const report = await runAttackLabScenario("sibling_tamper", verifier);
  assert.equal(report.baselineResult.verdict, "VALID");
  assert.equal(report.baselineResult.checks.length, 8);
  assert.ok(report.baselineResult.checks.every((c) => c.state === "PASS"));
});

test("1. Merkle sibling hash tampering returns INVALID and fails merkle check", async () => {
  const report = await runAttackLabScenario("sibling_tamper", verifier);
  assert.equal(report.baselineResult.verdict, "VALID");
  assert.equal(report.attackedResult.verdict, "INVALID");
  assert.ok(report.failingCheckIds.includes("merkle"));
  assert.equal(report.merkleTraceValid, false);
});

test("2. Checkpoint/root mismatch returns INVALID and fails merkle, checkpoint_sig, and witness_sig", async () => {
  const report = await runAttackLabScenario("checkpoint_mismatch", verifier);
  assert.equal(report.baselineResult.verdict, "VALID");
  assert.equal(report.attackedResult.verdict, "INVALID");
  assert.ok(report.failingCheckIds.includes("merkle"));
  assert.ok(report.failingCheckIds.includes("checkpoint_sig"));
  assert.ok(report.failingCheckIds.includes("witness_sig"));
});

test("3. Proof bundle metadata tampering returns INVALID and fails bundle_consistency", async () => {
  const report = await runAttackLabScenario("metadata_tamper", verifier);
  assert.equal(report.baselineResult.verdict, "VALID");
  assert.equal(report.attackedResult.verdict, "INVALID");
  assert.ok(report.failingCheckIds.includes("bundle_consistency"));
  assert.ok(report.failureReasons.some((r) => r.includes("record_number mismatch")));
});

test("4. Invalid/malformed Merkle inclusion proof returns INVALID and fails merkle check", async () => {
  const report = await runAttackLabScenario("invalid_proof", verifier);
  assert.equal(report.baselineResult.verdict, "VALID");
  assert.equal(report.attackedResult.verdict, "INVALID");
  assert.ok(report.failingCheckIds.includes("merkle"));
  assert.equal(report.merkleTraceValid, false);
  const { bundle } = await buildSyntheticThreeLeafBundle(verifier);
  assert.equal(bundle.tree_size, 3);
});

test("5. Authority Ed25519 signature forgery returns INVALID and fails record_sig", async () => {
  const report = await runAttackLabScenario("authority_sig_forgery", verifier);
  assert.equal(report.baselineResult.verdict, "VALID");
  assert.equal(report.attackedResult.verdict, "INVALID");
  assert.deepEqual(report.failingCheckIds, ["record_sig"]);
});

test("6. Witness receipt signature forgery returns INVALID and fails witness_sig", async () => {
  const report = await runAttackLabScenario("witness_sig_forgery", verifier);
  assert.equal(report.baselineResult.verdict, "VALID");
  assert.equal(report.attackedResult.verdict, "INVALID");
  assert.deepEqual(report.failingCheckIds, ["witness_sig"]);
});

test("7. Truncated Merkle inclusion proof returns INVALID and fails merkle", async () => {
  const report = await runAttackLabScenario("truncated_proof", verifier);
  assert.equal(report.baselineResult.verdict, "VALID");
  assert.equal(report.attackedResult.verdict, "INVALID");
  assert.ok(report.failingCheckIds.includes("merkle"));
  assert.equal(report.merkleTraceValid, false);
});

test("8. Cross-field tree_size/checkpoint_seq spoofing returns INVALID and fails bundle_consistency", async () => {
  const report = await runAttackLabScenario("cross_field_spoof", verifier);
  assert.equal(report.baselineResult.verdict, "VALID");
  assert.equal(report.attackedResult.verdict, "INVALID");
  assert.ok(report.failingCheckIds.includes("bundle_consistency"));
  assert.ok(report.failureReasons.some((r) => r.includes("tree_size mismatch")));
  assert.ok(report.failureReasons.some((r) => r.includes("checkpoint_seq mismatch")));
});
