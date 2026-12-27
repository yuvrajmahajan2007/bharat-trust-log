import assert from "node:assert/strict";
import { DICT, getMissingTranslationKeys } from "../src/lib/i18nDict.ts";
import { parseQrVerificationInput } from "../src/lib/qrHelper.ts";

// 1. Complete EN & HI translation parity & missing translation detection
const missing = getMissingTranslationKeys();
assert.deepEqual(missing.missingInHi, [], `Missing HI keys: ${missing.missingInHi}`);
assert.deepEqual(missing.missingInEn, [], `Missing EN keys: ${missing.missingInEn}`);
assert.ok(Object.keys(DICT.en).length >= 50, "Expected rich bilingual dictionary");

// 2. Technical terms preserved in Hindi explanations
assert.ok(DICT.hi.guideHashA.includes("SHA-256"));
assert.ok(DICT.hi.guideSigA.includes("Ed25519"));
assert.ok(DICT.hi.guideMerkleQ.includes("Merkle"));
assert.ok(DICT.hi.guideWitnessQ.includes("Witness"));

// 3. QR URL parsing & validation
const validUrl =
  "http://localhost:3000/verify?record=BTL-2026-000001&hash=" + "a".repeat(64);
const p1 = parseQrVerificationInput(validUrl);
assert.equal(p1.ok, true);
assert.equal(p1.recordNumber, "BTL-2026-000001");
assert.equal(p1.documentHash, "a".repeat(64));

const p2 = parseQrVerificationInput("?record=BTL-2026-000002");
assert.equal(p2.ok, true);
assert.equal(p2.recordNumber, "BTL-2026-000002");

// 4. Invalid record identifier & malformed hash rejected before API request
const pBadRec = parseQrVerificationInput("http://localhost:3000/verify?record=bad%20id!");
assert.equal(pBadRec.ok, false);

const pBadHash = parseQrVerificationInput("http://localhost:3000/verify?record=BTL-2026-000001&hash=1234");
assert.equal(pBadHash.ok, false);

const pEmpty = parseQrVerificationInput("   ");
assert.equal(pEmpty.ok, false);

console.log("ALL SPRINT 4 BILINGUAL & QR HELPER TESTS PASSED");
