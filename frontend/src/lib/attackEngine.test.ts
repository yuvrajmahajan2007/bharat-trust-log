import assert from "node:assert/strict";
import test from "node:test";
import type { VerifierModule } from "./attackLab";

const verifier = (await import(
  new URL("./offlineVerifier.ts", import.meta.url).href
)) as VerifierModule;
const labHelpers = (await import(
  new URL("./attackLab.ts", import.meta.url).href
)) as typeof import("./attackLab");
const { runAutomatedAttackEngine } = (await import(
  new URL("./attackEngine.ts", import.meta.url).href
)) as typeof import("./attackEngine");

test("1,000-case deterministic attack engine executes 200 clean controls and 800 randomized attacks", async () => {
  const summary = await runAutomatedAttackEngine(verifier, labHelpers, {
    seed: 2027,
    totalCases: 1000,
    cleanControlCount: 200,
    batchSize: 50,
  });

  assert.equal(summary.totalCases, 1000);
  assert.equal(summary.cleanControls, 200);
  assert.equal(summary.attackCases, 800);
  assert.equal(summary.trueNegatives + summary.falsePositives, 200);
  assert.equal(summary.truePositives + summary.falseNegatives, 800);
  assert.equal(summary.falsePositives, 0);
  assert.equal(summary.falseNegatives, 0);
  assert.equal(summary.detectionRate, 100);
  assert.equal(summary.specificity, 100);
});
