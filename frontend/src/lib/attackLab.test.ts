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
  assert.deepEqual(report.failingCheckIds, ["bundle_consistency"]);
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
