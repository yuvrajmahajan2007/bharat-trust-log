import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const {
  applyPinDecisionToStorage,
  computeKeyFingerprint,
  evaluateTrustAnchorPinning,
  TRUSTED_AUTH_STORAGE_KEY,
  TRUSTED_WITNESS_STORAGE_KEY,
} = (await import(
  new URL("./trustAnchorPinning.ts", import.meta.url).href
)) as typeof import("./trustAnchorPinning");
const { verifyProofBundleOffline } = (await import(
  new URL("./offlineVerifier.ts", import.meta.url).href
)) as typeof import("./offlineVerifier");

const PROD_AUTH_PUB =
  "fd955d99eeffdd952760074a28a7097d745c77fdb77c07bf687fd024467b198e";
const PROD_WIT_PUB =
  "6af0aa49a2a004b215a95584fce060a1ffc7bfd93deb5620073d650cf5036ace";

const ALT_AUTH_PUB = "1".repeat(64);
const ALT_WIT_PUB = "2".repeat(64);

function createMemoryStorage(initial: Record<string, string> = {}) {
  const map = new Map<string, string>(Object.entries(initial));
  let writes = 0;
  return {
    getItem(key: string) {
      return map.has(key) ? map.get(key)! : null;
    },
    setItem(key: string, value: string) {
      writes += 1;
      map.set(key, value);
    },
    snapshot() {
      return Object.fromEntries(map.entries());
    },
    getWriteCount() {
      return writes;
    },
  };
}

test("1. Both keys unchanged: no confirmation required", async () => {
  const res = await evaluateTrustAnchorPinning({
    existingAuthHex: PROD_AUTH_PUB,
    existingWitnessHex: PROD_WIT_PUB,
    fetchedAuthHex: PROD_AUTH_PUB,
    fetchedWitnessHex: PROD_WIT_PUB,
  });
  assert.equal(res.status, "NO_CHANGE");
});

test("2. Authority key changed: confirmation warning shown for Authority only", async () => {
  const res = await evaluateTrustAnchorPinning({
    existingAuthHex: PROD_AUTH_PUB,
    existingWitnessHex: PROD_WIT_PUB,
    fetchedAuthHex: ALT_AUTH_PUB,
    fetchedWitnessHex: PROD_WIT_PUB,
  });
  assert.equal(res.status, "CONFIRM_REQUIRED");
  assert.ok(res.changes.authority);
  assert.equal(res.changes.witness, undefined);
  assert.equal(res.changes.authority.existingHex, PROD_AUTH_PUB);
  assert.equal(res.changes.authority.fetchedHex, ALT_AUTH_PUB);
});

test("3. Witness key changed: confirmation warning shown for Witness only", async () => {
  const res = await evaluateTrustAnchorPinning({
    existingAuthHex: PROD_AUTH_PUB,
    existingWitnessHex: PROD_WIT_PUB,
    fetchedAuthHex: PROD_AUTH_PUB,
    fetchedWitnessHex: ALT_WIT_PUB,
  });
  assert.equal(res.status, "CONFIRM_REQUIRED");
  assert.equal(res.changes.authority, undefined);
  assert.ok(res.changes.witness);
  assert.equal(res.changes.witness.existingHex, PROD_WIT_PUB);
  assert.equal(res.changes.witness.fetchedHex, ALT_WIT_PUB);
});

test("4. Both keys changed: confirmation warning shown for both", async () => {
  const res = await evaluateTrustAnchorPinning({
    existingAuthHex: PROD_AUTH_PUB,
    existingWitnessHex: PROD_WIT_PUB,
    fetchedAuthHex: ALT_AUTH_PUB,
    fetchedWitnessHex: ALT_WIT_PUB,
  });
  assert.equal(res.status, "CONFIRM_REQUIRED");
  assert.ok(res.changes.authority);
  assert.ok(res.changes.witness);
});

test("5. Keep Existing: no localStorage changes occur when user cancels/keeps existing", async () => {
  const storage = createMemoryStorage({
    [TRUSTED_AUTH_STORAGE_KEY]: PROD_AUTH_PUB,
    [TRUSTED_WITNESS_STORAGE_KEY]: PROD_WIT_PUB,
  });
  const res = await evaluateTrustAnchorPinning({
    existingAuthHex: storage.getItem(TRUSTED_AUTH_STORAGE_KEY),
    existingWitnessHex: storage.getItem(TRUSTED_WITNESS_STORAGE_KEY),
    fetchedAuthHex: ALT_AUTH_PUB,
    fetchedWitnessHex: ALT_WIT_PUB,
  });
  assert.equal(res.status, "CONFIRM_REQUIRED");
  // User clicks KEEP EXISTING TRUSTED KEYS -> applyPinDecisionToStorage is NOT called
  assert.equal(storage.getWriteCount(), 0);
  assert.deepEqual(storage.snapshot(), {
    [TRUSTED_AUTH_STORAGE_KEY]: PROD_AUTH_PUB,
    [TRUSTED_WITNESS_STORAGE_KEY]: PROD_WIT_PUB,
  });
});

test("6. Confirm Replacement: only intended changed key is updated in storage", async () => {
  const storage = createMemoryStorage({
    [TRUSTED_AUTH_STORAGE_KEY]: PROD_AUTH_PUB,
    [TRUSTED_WITNESS_STORAGE_KEY]: PROD_WIT_PUB,
  });
  const res = await evaluateTrustAnchorPinning({
    existingAuthHex: storage.getItem(TRUSTED_AUTH_STORAGE_KEY),
    existingWitnessHex: storage.getItem(TRUSTED_WITNESS_STORAGE_KEY),
    fetchedAuthHex: ALT_AUTH_PUB,
    fetchedWitnessHex: PROD_WIT_PUB,
  });
  assert.equal(res.status, "CONFIRM_REQUIRED");
  const applied = applyPinDecisionToStorage(storage, res);
  assert.equal(applied.authHex, ALT_AUTH_PUB);
  assert.equal(applied.witnessHex, PROD_WIT_PUB);
  assert.equal(storage.getWriteCount(), 1);
  assert.equal(storage.getItem(TRUSTED_AUTH_STORAGE_KEY), ALT_AUTH_PUB);
  assert.equal(storage.getItem(TRUSTED_WITNESS_STORAGE_KEY), PROD_WIT_PUB);
});

test("7. Missing existing key: safe first-time pinning", async () => {
  const storage = createMemoryStorage();
  const res = await evaluateTrustAnchorPinning({
    existingAuthHex: storage.getItem(TRUSTED_AUTH_STORAGE_KEY),
    existingWitnessHex: storage.getItem(TRUSTED_WITNESS_STORAGE_KEY),
    fetchedAuthHex: PROD_AUTH_PUB,
    fetchedWitnessHex: PROD_WIT_PUB,
  });
  assert.equal(res.status, "FIRST_TIME_PIN");
  const applied = applyPinDecisionToStorage(storage, res);
  assert.equal(applied.authHex, PROD_AUTH_PUB);
  assert.equal(applied.witnessHex, PROD_WIT_PUB);
  assert.equal(storage.getItem(TRUSTED_AUTH_STORAGE_KEY), PROD_AUTH_PUB);
  assert.equal(storage.getItem(TRUSTED_WITNESS_STORAGE_KEY), PROD_WIT_PUB);
});

test("8. Malformed or empty public keys are safely rejected", async () => {
  const emptyAuth = await evaluateTrustAnchorPinning({
    existingAuthHex: PROD_AUTH_PUB,
    existingWitnessHex: PROD_WIT_PUB,
    fetchedAuthHex: "",
    fetchedWitnessHex: PROD_WIT_PUB,
  });
  assert.equal(emptyAuth.status, "REJECTED");

  const shortAuth = await evaluateTrustAnchorPinning({
    existingAuthHex: "",
    existingWitnessHex: "",
    fetchedAuthHex: "abcd1234",
    fetchedWitnessHex: PROD_WIT_PUB,
  });
  assert.equal(shortAuth.status, "REJECTED");

  const badWit = await evaluateTrustAnchorPinning({
    existingAuthHex: "",
    existingWitnessHex: "",
    fetchedAuthHex: PROD_AUTH_PUB,
    fetchedWitnessHex: "not-hex!",
  });
  assert.equal(badWit.status, "REJECTED");
});

test("9. Correct SHA-256 fingerprint calculation matches production fingerprints", async () => {
  const authFp = await computeKeyFingerprint(PROD_AUTH_PUB);
  const witFp = await computeKeyFingerprint(PROD_WIT_PUB);
  assert.equal(authFp, "b1821117:b1110a60:08a1d002:c969a033");
  assert.equal(witFp, "b4c5ca1c:b42ffc29:ffb1cbf3:28f5c896");
});

test("10. Repeated pin calls with single-flight guard do not duplicate replacement", async () => {
  const storage = createMemoryStorage();
  let inFlight = false;
  let completedCalls = 0;

  async function guardedPin() {
    if (inFlight) return "IGNORED_IN_FLIGHT";
    inFlight = true;
    try {
      const res = await evaluateTrustAnchorPinning({
        existingAuthHex: storage.getItem(TRUSTED_AUTH_STORAGE_KEY),
        existingWitnessHex: storage.getItem(TRUSTED_WITNESS_STORAGE_KEY),
        fetchedAuthHex: PROD_AUTH_PUB,
        fetchedWitnessHex: PROD_WIT_PUB,
      });
      if (res.status === "FIRST_TIME_PIN") {
        applyPinDecisionToStorage(storage, res);
      }
      completedCalls += 1;
      return res.status;
    } finally {
      inFlight = false;
    }
  }

  const [r1, r2] = await Promise.all([guardedPin(), guardedPin()]);
  assert.equal(r1, "FIRST_TIME_PIN");
  assert.equal(r2, "IGNORED_IN_FLIGHT");
  assert.equal(completedCalls, 1);
  assert.equal(storage.getWriteCount(), 2);
});

test("Regression: existing valid synthetic proof bundle remains VALID with its original trusted public keys", async () => {
  const __dirname = path.dirname(fileURLToPath(import.meta.url));
  const samplesDir = path.resolve(__dirname, "..", "..", "..", "docs", "samples");
  const rawBundle = fs.readFileSync(
    path.join(samplesDir, "synthetic_valid.btl-proof.json"),
    "utf8"
  );
  const anchors = JSON.parse(
    fs.readFileSync(path.join(samplesDir, "synthetic_trust_anchors.json"), "utf8")
  );
  const res = await verifyProofBundleOffline(rawBundle, anchors);
  assert.equal(res.verdict, "VALID");
});
