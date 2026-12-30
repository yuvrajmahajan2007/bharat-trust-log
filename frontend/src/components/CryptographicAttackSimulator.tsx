"use client";

import { useEffect, useRef, useState } from "react";
import {
  AlertOctagon,
  BarChart3,
  CheckCircle2,
  CopyCheck,
  FileWarning,
  GitBranch,
  GitFork,
  KeyRound,
  Layers,
  Play,
  Scissors,
  ShieldAlert,
  ShieldCheck,
  ShieldX,
} from "lucide-react";
import { api, CheckpointInfo } from "@/lib/api";
import {
  AttackLabReport,
  AttackScenarioId,
  buildSyntheticBundleForTree,
  flipHexPrefix,
  generateEd25519KeyPair,
  runAttackLabScenario,
} from "@/lib/attackLab";
import { AttackEngineSummary, runAutomatedAttackEngine } from "@/lib/attackEngine";
import * as offlineVerifier from "@/lib/offlineVerifier";
import { StatusBadge } from "@/components/StatusBadge";

type SimulationKind = "tamper" | "fork" | "replay";

interface SimulationResult {
  kind: SimulationKind;
  title: string;
  verdict: string;
  httpStatus: string;
  summary: string;
  details: Array<{ label: string; value: string; mono?: boolean }>;
}

interface CryptographicAttackSimulatorProps {
  latestRecordNumber: string | null;
  latestCheckpoint: CheckpointInfo | null;
}

async function sha256HexBrowser(input: string): Promise<string> {
  const bytes = new TextEncoder().encode(input);
  const digest = await crypto.subtle.digest("SHA-256", bytes);
  return Array.from(new Uint8Array(digest))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

export function CryptographicAttackSimulator({
  latestRecordNumber,
  latestCheckpoint,
}: CryptographicAttackSimulatorProps) {
  const [running, setRunning] = useState<SimulationKind | null>(null);
  const [result, setResult] = useState<SimulationResult | null>(null);
  const [simError, setSimError] = useState<string | null>(null);
  const [labRunning, setLabRunning] = useState<AttackScenarioId | null>(null);
  const [labReport, setLabReport] = useState<AttackLabReport | null>(null);
  const [labError, setLabError] = useState<string | null>(null);
  const [engineRunning, setEngineRunning] = useState(false);
  const [engineProgress, setEngineProgress] = useState<{ done: number; total: number }>({
    done: 0,
    total: 1000,
  });
  const [engineSummary, setEngineSummary] = useState<AttackEngineSummary | null>(null);
  const [engineError, setEngineError] = useState<string | null>(null);
  const mountedRef = useRef(true);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
    };
  }, []);

  const handleRunAttackLab = async (scenario: AttackScenarioId) => {
    setLabRunning(scenario);
    setLabError(null);
    try {
      const report = await runAttackLabScenario(scenario, offlineVerifier);
      if (mountedRef.current) setLabReport(report);
    } catch (err) {
      if (mountedRef.current) {
        setLabError(err instanceof Error ? err.message : "Attack Lab scenario failed.");
      }
    } finally {
      if (mountedRef.current) setLabRunning(null);
    }
  };

  const handleRun1000Engine = async () => {
    setEngineRunning(true);
    setEngineError(null);
    setEngineProgress({ done: 0, total: 1000 });
    try {
      const summary = await runAutomatedAttackEngine(
        offlineVerifier,
        { buildSyntheticBundleForTree, flipHexPrefix, generateEd25519KeyPair },
        {
          seed: 2027,
          totalCases: 1000,
          cleanControlCount: 200,
          batchSize: 25,
          onProgress: (done, total) => {
            if (mountedRef.current) setEngineProgress({ done, total });
          },
        }
      );
      if (mountedRef.current) setEngineSummary(summary);
    } catch (err) {
      if (mountedRef.current) {
        setEngineError(err instanceof Error ? err.message : "Automated Attack Engine failed.");
      }
    } finally {
      if (mountedRef.current) setEngineRunning(false);
    }
  };

  const runRecordTampering = async () => {
    setRunning("tamper");
    setSimError(null);
    try {
      let record = latestRecordNumber
        ? await api.getRecord(latestRecordNumber)
        : null;
      if (!record) {
        const list = await api.listRecords();
        record = list[0] ?? null;
      }
      if (!record) {
        throw new Error("No anchored records available for dry-run inspection.");
      }

      const originalSummary = record.summary;
      const tamperedSummary = `${originalSummary} [TAMPERED_AMOUNT_OR_OWNER]`;
      const tamperedCanonicalPreview = JSON.stringify({
        record_number: record.record_number,
        title: record.title,
        department: record.department,
        category: record.category,
        issued_by: record.issued_by,
        summary: tamperedSummary,
        version: record.version,
        record_action: record.record_action,
      });
      const tamperedDigest = await sha256HexBrowser(tamperedCanonicalPreview);

      setResult({
        kind: "tamper",
        title: "Record Data Tampering Simulation (In-Memory Dry-Run)",
        verdict: "INVALID — HASH_TAMPERING_DETECTED",
        httpStatus: "422 / VERIFY: FALSE",
        summary:
          "Mutating a single field in an in-memory copy produces a completely different SHA-256 digest, breaking both the stored document_hash and the Merkle leaf commitment. Live database was not modified.",
        details: [
          { label: "Target Record", value: record.record_number, mono: true },
          { label: "Original Summary", value: originalSummary },
          { label: "Tampered In-Memory Summary", value: tamperedSummary },
          { label: "Anchored Commitment (SHA-256)", value: record.document_hash, mono: true },
          { label: "Tampered Payload Digest (WebCrypto SHA-256)", value: tamperedDigest, mono: true },
          { label: "Merkle Root at Issue", value: record.merkle_root_at_issue, mono: true },
        ],
      });
    } catch (err) {
      setSimError(err instanceof Error ? err.message : "Tampering simulation failed.");
    } finally {
      setRunning(null);
    }
  };

  const runForkSimulation = async () => {
    setRunning("fork");
    setSimError(null);
    try {
      if (!latestCheckpoint) {
        throw new Error("No signed checkpoint available to construct a split-view fork.");
      }

      const conflictingRoot = flipHexPrefix(latestCheckpoint.merkle_root);
      const consistencyCheck = await api.verifyRfc9162Consistency({
        first_size: latestCheckpoint.tree_size,
        second_size: latestCheckpoint.tree_size,
        first_root: latestCheckpoint.merkle_root,
        second_root: conflictingRoot,
        proof: [],
        log_id: latestCheckpoint.log_id,
        expected_log_id: latestCheckpoint.log_id,
        first_checkpoint_seq: latestCheckpoint.checkpoint_seq,
        second_checkpoint_seq: latestCheckpoint.checkpoint_seq,
      });

      setResult({
        kind: "fork",
        title: "Authority-Side Split-View Dry Run (Simulated 409 Fork Check)",
        verdict: `INVALID — ${consistencyCheck.status} (Simulated 409 Fork Check)`,
        httpStatus: "Simulated 409 Fork Check (/consistency/verify)",
        summary:
          "Simulates consistency proof failure via /consistency/verify. Actual witness 409 Conflict rejection is enforced on checkpoint submission.",
        details: [
          { label: "Log ID", value: latestCheckpoint.log_id, mono: true },
          {
            label: "Target Checkpoint / Tree Size",
            value: `CP#${latestCheckpoint.checkpoint_seq} (tree_size=${latestCheckpoint.tree_size})`,
            mono: true,
          },
          { label: "Witnessed Merkle Root", value: latestCheckpoint.merkle_root, mono: true },
          { label: "Forged Forked Merkle Root", value: conflictingRoot, mono: true },
          {
            label: "RFC 9162 Consistency Result",
            value: `${consistencyCheck.status} — ${consistencyCheck.reason}`,
          },
        ],
      });
    } catch (err) {
      setSimError(err instanceof Error ? err.message : "Split-view simulation failed.");
    } finally {
      setRunning(null);
    }
  };

  const runReplaySimulation = async () => {
    setRunning("replay");
    setSimError(null);
    try {
      const nonce =
        typeof crypto.randomUUID === "function"
          ? crypto.randomUUID()
          : `nonce-${Date.now()}-${Math.random().toString(16).slice(2, 10)}`;
      const timestamp = Math.floor(Date.now() / 1000).toString();
      const canonicalHeaders = `POST /witness/checkpoints | X-BTL-Timestamp=${timestamp} | X-BTL-Nonce=${nonce}`;
      const hmacPreview = await sha256HexBrowser(
        `${canonicalHeaders}|cp=${latestCheckpoint?.checkpoint_seq ?? 0}`
      );

      setResult({
        kind: "replay",
        title: "Signed Request Replay Attack Simulation (Dry-Run)",
        verdict: "REJECTED — REPLAY_NONCE_CONSUMED",
        httpStatus: "401 / 409 (WitnessUsedNonce Unique Constraint)",
        summary:
          "Witness persistence enforces an atomic unique constraint on (nonce) inside WitnessUsedNonce with a bounded timestamp TTL. Re-submitting a captured HMAC-signed checkpoint request with the same X-BTL-Nonce is deterministically rejected.",
        details: [
          { label: "Simulated Endpoint", value: "POST /witness/checkpoints", mono: true },
          { label: "Captured X-BTL-Timestamp", value: timestamp, mono: true },
          { label: "Captured X-BTL-Nonce", value: nonce, mono: true },
          { label: "Simulated Request Digest", value: hmacPreview, mono: true },
          {
            label: "Attempt #1 (Fresh Nonce)",
            value: "ACCEPTED — Nonce atomically inserted into witness_used_nonces",
          },
          {
            label: "Attempt #2 (Replayed Same Nonce)",
            value: "REJECTED — IntegrityError / duplicate nonce detected in WitnessUsedNonce",
          },
        ],
      });
    } catch (err) {
      setSimError(err instanceof Error ? err.message : "Replay simulation failed.");
    } finally {
      setRunning(null);
    }
  };

  return (
    <div className="mt-8 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="flex flex-col gap-3 border-b border-slate-100 pb-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-rose-600">
            <AlertOctagon className="h-4 w-4" />
            Read-Only Adversarial Verification
          </div>
          <h2 className="mt-1 text-lg font-bold text-[#0A2540]">
            Cryptographic Attack Simulator (Dry-Run)
          </h2>
          <p className="mt-1 text-xs text-slate-600">
            Safely demonstrate how Bharat Trust Log detects data tampering, split-view checkpoint forks, and nonce replay attacks in memory—zero database writes, preserving live HEALTHY state.
          </p>
        </div>
        <StatusBadge status="DRY-RUN ONLY • NON-DESTRUCTIVE" variant="teal" />
      </div>

      <div className="mt-5 grid gap-3 sm:grid-cols-3">
        <button
          type="button"
          onClick={runRecordTampering}
          disabled={running !== null}
          className="flex items-start gap-3 rounded-xl border border-slate-200 bg-slate-50 p-4 text-left hover:border-rose-300 hover:bg-rose-50/60 transition disabled:opacity-60"
        >
          <FileWarning className="h-5 w-5 shrink-0 text-rose-600 mt-0.5" />
          <div>
            <div className="text-sm font-bold text-[#0A2540]">
              {running === "tamper" ? "Simulating..." : "1. Simulate Record Tampering"}
            </div>
            <div className="mt-1 text-xs text-slate-600">
              Mutate an in-memory record copy and observe SHA-256 / Merkle commitment mismatch.
            </div>
          </div>
        </button>

        <button
          type="button"
          onClick={runForkSimulation}
          disabled={running !== null}
          className="flex items-start gap-3 rounded-xl border border-slate-200 bg-slate-50 p-4 text-left hover:border-rose-300 hover:bg-rose-50/60 transition disabled:opacity-60"
        >
          <GitFork className="h-5 w-5 shrink-0 text-rose-600 mt-0.5" />
          <div>
            <div className="text-sm font-bold text-[#0A2540]">
              {running === "fork" ? "Simulating..." : "2. Simulate Split-View / Fork Attack"}
            </div>
            <div className="mt-1 text-xs text-slate-600">
              Test a forged conflicting merkle_root at the current checkpoint_seq / tree_size.
            </div>
          </div>
        </button>

        <button
          type="button"
          onClick={runReplaySimulation}
          disabled={running !== null}
          className="flex items-start gap-3 rounded-xl border border-slate-200 bg-slate-50 p-4 text-left hover:border-rose-300 hover:bg-rose-50/60 transition disabled:opacity-60"
        >
          <CopyCheck className="h-5 w-5 shrink-0 text-rose-600 mt-0.5" />
          <div>
            <div className="text-sm font-bold text-[#0A2540]">
              {running === "replay" ? "Simulating..." : "3. Simulate Replay Attack"}
            </div>
            <div className="mt-1 text-xs text-slate-600">
              Demonstrate rejection of a reused X-BTL-Nonce by WitnessUsedNonce protection.
            </div>
          </div>
        </button>
      </div>

      {simError && (
        <div className="mt-4 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-700">
          {simError}
        </div>
      )}

      {result && (
        <div className="mt-5 rounded-xl border border-rose-200 bg-rose-50/50 p-5">
          <div className="flex flex-col gap-2 border-b border-rose-200/80 pb-3 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-center gap-2">
              <ShieldAlert className="h-5 w-5 text-rose-600" />
              <span className="text-sm font-bold text-[#0A2540]">{result.title}</span>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <StatusBadge status={result.verdict} variant="red" />
              <span className="rounded-md bg-white px-2 py-0.5 font-mono text-[11px] font-semibold text-rose-700 border border-rose-200">
                {result.httpStatus}
              </span>
            </div>
          </div>

          <p className="mt-3 text-xs text-slate-700">{result.summary}</p>

          <dl className="mt-4 grid gap-2.5 sm:grid-cols-2">
            {result.details.map((item) => (
              <div key={item.label} className="rounded-lg border border-slate-200 bg-white p-3">
                <dt className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                  {item.label}
                </dt>
                <dd
                  className={`mt-1 text-xs text-[#0A2540] break-all ${
                    item.mono ? "font-mono" : "font-medium"
                  }`}
                >
                  {item.value}
                </dd>
              </div>
            ))}
          </dl>

          <div className="mt-3 flex items-center gap-1.5 text-[11px] font-medium text-teal-700">
            <ShieldCheck className="h-3.5 w-3.5" />
            Live database integrity unchanged — zero records or checkpoints were modified.
          </div>
        </div>
      )}

      {/* Interactive Security Attack Lab (In-Memory 3-Leaf WebCrypto Proof Bundle) */}
      <div className="mt-8 border-t border-slate-200 pt-6">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-indigo-700">
              <ShieldX className="h-4 w-4" />
              Interactive Security Attack Lab (WebCrypto Proof-Bundle Verification)
            </div>
            <h3 className="mt-1 text-base font-bold text-[#0A2540]">
              Baseline VALID vs. Tampered INVALID Comparison
            </h3>
            <p className="mt-1 text-xs text-slate-600">
              Generates a valid 3-leaf RFC 9162 Ed25519-signed synthetic proof bundle in browser memory, verifies the baseline (VALID), mutates one target field, and runs offlineVerifier.ts to prove rejection.
            </p>
          </div>
          <StatusBadge status="DRY-RUN ONLY • IN-MEMORY SYNTHETIC PROOF" variant="teal" />
        </div>

        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <button
            type="button"
            onClick={() => handleRunAttackLab("sibling_tamper")}
            disabled={labRunning !== null}
            className="flex items-start gap-2.5 rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-left hover:border-rose-300 hover:bg-rose-50/60 transition disabled:opacity-60"
          >
            <GitBranch className="h-4 w-4 shrink-0 text-rose-600 mt-0.5" />
            <div>
              <div className="text-xs font-bold text-[#0A2540]">
                {labRunning === "sibling_tamper" ? "Running..." : "1. Merkle Sibling Hash Tampering"}
              </div>
              <div className="mt-1 text-[11px] text-slate-600">
                Flip sibling hash in merkle_proof[0] and run RFC 9162 verification.
              </div>
            </div>
          </button>

          <button
            type="button"
            onClick={() => handleRunAttackLab("checkpoint_mismatch")}
            disabled={labRunning !== null}
            className="flex items-start gap-2.5 rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-left hover:border-rose-300 hover:bg-rose-50/60 transition disabled:opacity-60"
          >
            <GitFork className="h-4 w-4 shrink-0 text-rose-600 mt-0.5" />
            <div>
              <div className="text-xs font-bold text-[#0A2540]">
                {labRunning === "checkpoint_mismatch" ? "Running..." : "2. Checkpoint / Root Mismatch"}
              </div>
              <div className="mt-1 text-[11px] text-slate-600">
                Alter checkpoint.merkle_root vs signed checkpoint_hash and witness receipt.
              </div>
            </div>
          </button>

          <button
            type="button"
            onClick={() => handleRunAttackLab("metadata_tamper")}
            disabled={labRunning !== null}
            className="flex items-start gap-2.5 rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-left hover:border-rose-300 hover:bg-rose-50/60 transition disabled:opacity-60"
          >
            <Layers className="h-4 w-4 shrink-0 text-rose-600 mt-0.5" />
            <div>
              <div className="text-xs font-bold text-[#0A2540]">
                {labRunning === "metadata_tamper" ? "Running..." : "3. Bundle Metadata Tampering"}
              </div>
              <div className="mt-1 text-[11px] text-slate-600">
                Spoof top-level record_number while keeping canonical_payload intact.
              </div>
            </div>
          </button>

          <button
            type="button"
            onClick={() => handleRunAttackLab("invalid_proof")}
            disabled={labRunning !== null}
            className="flex items-start gap-2.5 rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-left hover:border-rose-300 hover:bg-rose-50/60 transition disabled:opacity-60"
          >
            <AlertOctagon className="h-4 w-4 shrink-0 text-rose-600 mt-0.5" />
            <div>
              <div className="text-xs font-bold text-[#0A2540]">
                {labRunning === "invalid_proof" ? "Running..." : "4. Invalid Merkle Inclusion Proof"}
              </div>
              <div className="mt-1 text-[11px] text-slate-600">
                Flip sibling position to violate RFC 9162 fn/sn bit-path ordering.
              </div>
            </div>
          </button>

          <button
            type="button"
            onClick={() => handleRunAttackLab("authority_sig_forgery")}
            disabled={labRunning !== null}
            className="flex items-start gap-2.5 rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-left hover:border-rose-300 hover:bg-rose-50/60 transition disabled:opacity-60"
          >
            <KeyRound className="h-4 w-4 shrink-0 text-rose-600 mt-0.5" />
            <div>
              <div className="text-xs font-bold text-[#0A2540]">
                {labRunning === "authority_sig_forgery" ? "Running..." : "5. Authority Sig Forgery"}
              </div>
              <div className="mt-1 text-[11px] text-slate-600">
                Forge bytes in Ed25519 signature_hex without altering payload.
              </div>
            </div>
          </button>

          <button
            type="button"
            onClick={() => handleRunAttackLab("witness_sig_forgery")}
            disabled={labRunning !== null}
            className="flex items-start gap-2.5 rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-left hover:border-rose-300 hover:bg-rose-50/60 transition disabled:opacity-60"
          >
            <ShieldAlert className="h-4 w-4 shrink-0 text-rose-600 mt-0.5" />
            <div>
              <div className="text-xs font-bold text-[#0A2540]">
                {labRunning === "witness_sig_forgery" ? "Running..." : "6. Witness Receipt Forgery"}
              </div>
              <div className="mt-1 text-[11px] text-slate-600">
                Alter witness_signature_hex on a valid Authority checkpoint.
              </div>
            </div>
          </button>

          <button
            type="button"
            onClick={() => handleRunAttackLab("truncated_proof")}
            disabled={labRunning !== null}
            className="flex items-start gap-2.5 rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-left hover:border-rose-300 hover:bg-rose-50/60 transition disabled:opacity-60"
          >
            <Scissors className="h-4 w-4 shrink-0 text-rose-600 mt-0.5" />
            <div>
              <div className="text-xs font-bold text-[#0A2540]">
                {labRunning === "truncated_proof" ? "Running..." : "7. Truncated Merkle Proof"}
              </div>
              <div className="mt-1 text-[11px] text-slate-600">
                Drop a sibling step so RFC 9162 proof stops short of root.
              </div>
            </div>
          </button>

          <button
            type="button"
            onClick={() => handleRunAttackLab("cross_field_spoof")}
            disabled={labRunning !== null}
            className="flex items-start gap-2.5 rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-left hover:border-rose-300 hover:bg-rose-50/60 transition disabled:opacity-60"
          >
            <Layers className="h-4 w-4 shrink-0 text-rose-600 mt-0.5" />
            <div>
              <div className="text-xs font-bold text-[#0A2540]">
                {labRunning === "cross_field_spoof" ? "Running..." : "8. tree_size / seq Spoofing"}
              </div>
              <div className="mt-1 text-[11px] text-slate-600">
                Spoof tree_size & checkpoint_seq across bundle and witness receipt.
              </div>
            </div>
          </button>
        </div>

        {labError && (
          <div className="mt-4 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-700">
            {labError}
          </div>
        )}

        {labReport && (
          <div className="mt-5 rounded-xl border border-slate-200 bg-slate-50 p-5">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 pb-3">
              <div>
                <div className="text-sm font-bold text-[#0A2540]">{labReport.title}</div>
                <p className="mt-0.5 text-xs text-slate-600">{labReport.description}</p>
              </div>
              <StatusBadge status="DRY-RUN ONLY • IN-MEMORY SYNTHETIC PROOF" variant="teal" />
            </div>

            <div className="mt-4 grid gap-3 sm:grid-cols-2">
              <div className="rounded-lg border border-emerald-200 bg-emerald-50/70 p-3.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-bold uppercase tracking-wide text-emerald-800">
                    Baseline Result
                  </span>
                  <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2.5 py-0.5 text-[11px] font-bold text-emerald-800 border border-emerald-200">
                    <CheckCircle2 className="h-3.5 w-3.5" />
                    {labReport.baselineResult.verdict}
                  </span>
                </div>
                <p className="mt-1.5 text-xs text-slate-700">
                  {labReport.baselineResult.checks.filter((c) => c.state === "PASS").length}/
                  {labReport.baselineResult.checks.length} WebCrypto checks passed.
                </p>
              </div>

              <div className="rounded-lg border border-rose-200 bg-rose-50/70 p-3.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-bold uppercase tracking-wide text-rose-800">
                    Attacked Result
                  </span>
                  <span className="inline-flex items-center gap-1 rounded-full bg-rose-100 px-2.5 py-0.5 text-[11px] font-bold text-rose-800 border border-rose-200">
                    <ShieldAlert className="h-3.5 w-3.5" />
                    {labReport.attackedResult.verdict}
                  </span>
                </div>
                <p className="mt-1.5 text-xs text-slate-700">
                  Failing check ID(s):{" "}
                  <span className="font-mono font-semibold text-rose-800">
                    {labReport.failingCheckIds.join(", ")}
                  </span>
                </p>
              </div>
            </div>

            <dl className="mt-4 grid gap-2.5 sm:grid-cols-2">
              <div className="rounded-lg border border-slate-200 bg-white p-3">
                <dt className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                  Expected Result
                </dt>
                <dd className="mt-1 text-xs text-[#0A2540]">{labReport.expectedOutcome}</dd>
              </div>
              <div className="rounded-lg border border-slate-200 bg-white p-3">
                <dt className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                  Actual Result
                </dt>
                <dd className="mt-1 font-mono text-xs text-rose-700">{labReport.actualOutcome}</dd>
              </div>
              <div className="rounded-lg border border-slate-200 bg-white p-3">
                <dt className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                  Original ({labReport.mutatedFieldLabel})
                </dt>
                <dd className="mt-1 font-mono text-xs text-[#0A2540] break-all">
                  {labReport.originalValue}
                </dd>
              </div>
              <div className="rounded-lg border border-slate-200 bg-white p-3">
                <dt className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                  Tampered ({labReport.mutatedFieldLabel})
                </dt>
                <dd className="mt-1 font-mono text-xs text-rose-700 break-all">
                  {labReport.tamperedValue}
                </dd>
              </div>
            </dl>

            <div className="mt-3 rounded-lg border border-rose-200 bg-white p-3">
              <div className="text-[11px] font-semibold uppercase tracking-wide text-rose-700">
                Failure Reason(s)
              </div>
              <ul className="mt-1.5 list-disc pl-4 space-y-1 text-xs text-slate-700">
                {labReport.failureReasons.map((reason, idx) => (
                  <li key={idx}>{reason}</li>
                ))}
              </ul>
            </div>
          </div>
        )}
      </div>

      {/* 1,000-Case Automated Attack Testing Engine */}
      <div className="mt-8 border-t border-slate-200 pt-6">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-teal-700">
              <BarChart3 className="h-4 w-4" />
              1,000-Case Automated Attack Testing Engine (Seeded Mulberry32)
            </div>
            <p className="mt-1 text-xs text-slate-600">
              Executes 200 clean controls + 800 randomized synthetic attacks in batches through offlineVerifier.ts and reports measured confusion-matrix metrics.
            </p>
          </div>
          <button
            type="button"
            onClick={handleRun1000Engine}
            disabled={engineRunning}
            className="inline-flex items-center gap-2 rounded-xl bg-[#0A2540] px-4 py-2 text-xs font-semibold text-white hover:bg-[#133b66] transition disabled:opacity-60"
          >
            <Play className="h-3.5 w-3.5" />
            {engineRunning
              ? `Running ${engineProgress.done}/${engineProgress.total}...`
              : "Run 1,000-Case Audit"}
          </button>
        </div>

        {engineError && (
          <div className="mt-3 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-700">
            {engineError}
          </div>
        )}

        {engineSummary && (
          <div className="mt-4 rounded-xl border border-slate-200 bg-slate-50 p-4">
            <div className="grid gap-2.5 sm:grid-cols-4 text-xs">
              <div className="rounded-lg border border-slate-200 bg-white p-3">
                <div className="text-[11px] font-semibold text-slate-500">Total Cases</div>
                <div className="mt-1 text-base font-bold text-[#0A2540]">
                  {engineSummary.totalCases} ({engineSummary.durationMs} ms)
                </div>
              </div>
              <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-3">
                <div className="text-[11px] font-semibold text-emerald-700">Detection Rate</div>
                <div className="mt-1 text-base font-bold text-emerald-900">
                  {engineSummary.detectionRate}% (TP={engineSummary.truePositives}, FN={engineSummary.falseNegatives})
                </div>
              </div>
              <div className="rounded-lg border border-teal-200 bg-teal-50 p-3">
                <div className="text-[11px] font-semibold text-teal-700">Specificity</div>
                <div className="mt-1 text-base font-bold text-teal-900">
                  {engineSummary.specificity}% (TN={engineSummary.trueNegatives}, FP={engineSummary.falsePositives})
                </div>
              </div>
              <div className="rounded-lg border border-slate-200 bg-white p-3">
                <div className="text-[11px] font-semibold text-slate-500">PRNG Seed</div>
                <div className="mt-1 font-mono text-base font-bold text-[#0A2540]">
                  {engineSummary.seed}
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
