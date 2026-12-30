import type { VerifierModule, KeyPairSet } from "./attackLab";

export type AttackCategory =
  | "leaf_payload"
  | "sibling_hash"
  | "checkpoint_root"
  | "authority_sig"
  | "witness_sig"
  | "truncated_or_reordered_proof"
  | "bundle_metadata";

export interface CategoryStat {
  total: number;
  detected: number;
  missed: number;
}

export interface AttackEngineSummary {
  seed: number;
  totalCases: number;
  cleanControls: number;
  attackCases: number;
  truePositives: number;
  trueNegatives: number;
  falsePositives: number;
  falseNegatives: number;
  detectionRate: number;
  specificity: number;
  durationMs: number;
  categoryStats: Record<AttackCategory, CategoryStat>;
}

export type LabHelpers = Pick<
  typeof import("./attackLab"),
  "buildSyntheticBundleForTree" | "flipHexPrefix" | "generateEd25519KeyPair"
>;

export function mulberry32(seed: number): () => number {
  let a = seed >>> 0;
  return function () {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const CATEGORIES: AttackCategory[] = [
  "leaf_payload",
  "sibling_hash",
  "checkpoint_root",
  "authority_sig",
  "witness_sig",
  "truncated_or_reordered_proof",
  "bundle_metadata",
];

export async function runAutomatedAttackEngine(
  verifier: VerifierModule,
  labHelpers: LabHelpers,
  options?: {
    seed?: number;
    totalCases?: number;
    cleanControlCount?: number;
    batchSize?: number;
    onProgress?: (completed: number, total: number) => void;
  }
): Promise<AttackEngineSummary> {
  const seed = options?.seed ?? 2027;
  const totalCases = options?.totalCases ?? 1000;
  const cleanControls = options?.cleanControlCount ?? 200;
  const attackCases = totalCases - cleanControls;
  const batchSize = options?.batchSize ?? 25;
  const rng = mulberry32(seed);

  const keyPool: KeyPairSet[] = [];
  for (let k = 0; k < 4; k++) {
    keyPool.push({
      auth: await labHelpers.generateEd25519KeyPair(verifier),
      wit: await labHelpers.generateEd25519KeyPair(verifier),
    });
  }

  // Build deterministic plan: cleanControls false + attackCases true, Fisher-Yates shuffled
  const plan: Array<{ isAttack: boolean; category?: AttackCategory }> = [];
  for (let i = 0; i < cleanControls; i++) {
    plan.push({ isAttack: false });
  }
  for (let i = 0; i < attackCases; i++) {
    plan.push({ isAttack: true, category: CATEGORIES[i % CATEGORIES.length] });
  }
  for (let i = plan.length - 1; i > 0; i--) {
    const j = Math.floor(rng() * (i + 1));
    [plan[i], plan[j]] = [plan[j], plan[i]];
  }

  const categoryStats: Record<AttackCategory, CategoryStat> = {
    leaf_payload: { total: 0, detected: 0, missed: 0 },
    sibling_hash: { total: 0, detected: 0, missed: 0 },
    checkpoint_root: { total: 0, detected: 0, missed: 0 },
    authority_sig: { total: 0, detected: 0, missed: 0 },
    witness_sig: { total: 0, detected: 0, missed: 0 },
    truncated_or_reordered_proof: { total: 0, detected: 0, missed: 0 },
    bundle_metadata: { total: 0, detected: 0, missed: 0 },
  };

  let truePositives = 0;
  let trueNegatives = 0;
  let falsePositives = 0;
  let falseNegatives = 0;

  const t0 = performance.now();

  for (let idx = 0; idx < plan.length; idx++) {
    const item = plan[idx];
    const treeSize = 2 + Math.floor(rng() * 7); // 2..8 leaves (includes odd & even non-power-of-two trees)
    const targetIndex = Math.floor(rng() * treeSize);
    const keySet = keyPool[idx % keyPool.length];
    const { bundle, trustAnchors } = await labHelpers.buildSyntheticBundleForTree(
      verifier,
      treeSize,
      targetIndex,
      keySet,
      `ENG${String(idx).padStart(4, "0")}`
    );

    if (!item.isAttack) {
      const res = await verifier.verifyProofBundleOffline(JSON.stringify(bundle), trustAnchors);
      if (res.verdict === "VALID") {
        trueNegatives++;
      } else {
        falsePositives++;
      }
    } else {
      const cat = item.category!;
      categoryStats[cat].total++;
      const tampered = structuredClone(bundle);

      if (cat === "leaf_payload") {
        tampered.canonical_payload.summary = `${tampered.canonical_payload.summary} [MUT-${idx}]`;
      } else if (cat === "sibling_hash") {
        const stepIdx = Math.floor(rng() * tampered.merkle_proof.length);
        tampered.merkle_proof[stepIdx].hash = labHelpers.flipHexPrefix(
          tampered.merkle_proof[stepIdx].hash,
          4
        );
      } else if (cat === "checkpoint_root") {
        tampered.checkpoint.merkle_root = labHelpers.flipHexPrefix(
          tampered.checkpoint.merkle_root,
          4
        );
      } else if (cat === "authority_sig") {
        tampered.signature_hex = labHelpers.flipHexPrefix(tampered.signature_hex, 4);
      } else if (cat === "witness_sig") {
        tampered.witness_receipt.witness_signature_hex = labHelpers.flipHexPrefix(
          tampered.witness_receipt.witness_signature_hex,
          4
        );
      } else if (cat === "truncated_or_reordered_proof") {
        if (rng() < 0.5 && tampered.merkle_proof.length > 0) {
          tampered.merkle_proof = tampered.merkle_proof.slice(0, tampered.merkle_proof.length - 1);
        } else {
          const stepIdx = Math.floor(rng() * tampered.merkle_proof.length);
          tampered.merkle_proof[stepIdx].position =
            tampered.merkle_proof[stepIdx].position === "right" ? "left" : "right";
        }
      } else {
        const metaChoice = Math.floor(rng() * 5);
        if (metaChoice === 0) tampered.record_number = `BTL-FAKE-${idx}`;
        else if (metaChoice === 1) tampered.version = tampered.version + 1;
        else if (metaChoice === 2) tampered.log_index = tampered.log_index + 1;
        else if (metaChoice === 3) tampered.tree_size = tampered.tree_size + 1;
        else tampered.witness_receipt.checkpoint_seq = tampered.witness_receipt.checkpoint_seq + 1;
      }

      const res = await verifier.verifyProofBundleOffline(JSON.stringify(tampered), trustAnchors);
      if (res.verdict === "INVALID") {
        truePositives++;
        categoryStats[cat].detected++;
      } else {
        falseNegatives++;
        categoryStats[cat].missed++;
      }
    }

    if ((idx + 1) % batchSize === 0 || idx === plan.length - 1) {
      options?.onProgress?.(idx + 1, totalCases);
      await new Promise((resolve) => setTimeout(resolve, 0));
    }
  }

  const durationMs = Math.round(performance.now() - t0);
  const detectionRate = attackCases > 0 ? Number(((truePositives / attackCases) * 100).toFixed(2)) : 0;
  const specificity = cleanControls > 0 ? Number(((trueNegatives / cleanControls) * 100).toFixed(2)) : 0;

  return {
    seed,
    totalCases,
    cleanControls,
    attackCases,
    truePositives,
    trueNegatives,
    falsePositives,
    falseNegatives,
    detectionRate,
    specificity,
    durationMs,
    categoryStats,
  };
}
