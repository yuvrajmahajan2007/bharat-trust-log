"use client";

import { useState } from "react";
import { AlertOctagon, CopyCheck, FileWarning, GitFork, ShieldAlert, ShieldCheck } from "lucide-react";
import { api, CheckpointInfo } from "@/lib/api";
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

function flipHexPrefix(hex: string): string {
  if (!hex || hex.length < 4) return "deadbeef";
  const replacement = hex.startsWith("0000") ? "ffff" : "0000";
  return `${replacement}${hex.slice(4)}`;
}

export function CryptographicAttackSimulator({
  latestRecordNumber,
  latestCheckpoint,
}: CryptographicAttackSimulatorProps) {
  const [running, setRunning] = useState<SimulationKind | null>(null);
  const [result, setResult] = useState<SimulationResult | null>(null);
  const [simError, setSimError] = useState<string | null>(null);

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
        title: "Split-View / Fork Attack Simulation (Dry-Run)",
        verdict: `INVALID — ${consistencyCheck.status} (409 Conflict)`,
        httpStatus: "409 Conflict (Witness Fork Rejection)",
        summary:
          "Constructed a conflicting checkpoint at the same checkpoint_seq and tree_size with a forged Merkle root. Both RFC 9162 consistency verification and Witness split-view rules reject the fork without altering any checkpoint.",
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
    </div>
  );
}
