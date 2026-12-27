"use client";

import { useCallback, useEffect, useState } from "react";
import { ArrowRight, GitBranch, ShieldAlert, ShieldCheck, Wrench } from "lucide-react";
import { api, CheckpointInfo } from "@/lib/api";
import { StatusBadge } from "@/components/StatusBadge";
import { useLanguage } from "@/lib/i18n";

interface Props {
  totalRecords: number;
  activeLogId?: string;
}

export function Rfc9162Inspector({ totalRecords, activeLogId }: Props) {
  const { t } = useLanguage();
  const [checkpoints, setCheckpoints] = useState<CheckpointInfo[]>([]);
  const [firstSize, setFirstSize] = useState<number>(1);
  const [secondSize, setSecondSize] = useState<number>(Math.max(1, totalRecords));
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<Awaited<ReturnType<typeof api.getRfc9162Consistency>> | null>(null);
  const [tamperCheck, setTamperCheck] = useState<{
    verified: boolean;
    status: string;
    reason: string;
  } | null>(null);

  useEffect(() => {
    setSecondSize((prev) => (totalRecords > 0 && prev < 2 ? totalRecords : prev));
  }, [totalRecords]);

  useEffect(() => {
    api
      .listCheckpoints()
      .then((cps) => setCheckpoints(cps))
      .catch(() => setCheckpoints([]));
  }, []);

  const runInspection = useCallback(async (m: number, n: number) => {
    if (m < 0 || n < 0 || m > n) {
      setError(t.rfcInvalidSizesErr);
      setResult(null);
      return;
    }
    setLoading(true);
    setError(null);
    setTamperCheck(null);
    try {
      const data = await api.getRfc9162Consistency(m, n);
      setResult(data);
    } catch (err) {
      setResult(null);
      setError(err instanceof Error ? err.message : "Failed to compute RFC 9162 consistency proof");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (totalRecords >= 1) {
      runInspection(1, totalRecords);
    }
  }, [totalRecords, runInspection]);

  const handleSimulateTamperedProof = async () => {
    if (!result) return;
    const forgedProof =
      result.proof.length > 0
        ? [
            (result.proof[0][0] === "0" ? "1" : "0") + result.proof[0].slice(1),
            ...result.proof.slice(1),
          ]
        : [];
    try {
      const res = await api.verifyRfc9162Consistency({
        first_size: result.first_size,
        second_size: result.second_size,
        first_root: result.first_root,
        second_root: result.second_root,
        proof: forgedProof,
        log_id: result.log_id,
        expected_log_id: activeLogId || result.log_id,
      });
      setTamperCheck(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Adversarial verification check failed");
    }
  };

  return (
    <div className="mt-8 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-4">
        <div>
          <div className="inline-flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-teal-600">
            <GitBranch className="h-4 w-4" />
            {t.rfcBadge}
          </div>
          <h2 className="mt-1 text-base font-bold text-[#0A2540]">
            {t.rfcTitle}
          </h2>
          <p className="text-xs text-slate-600">
            {t.rfcSub}
          </p>
        </div>
        {result && (
          <StatusBadge
            status={result.status}
            variant={
              result.status === "VALID" ? "teal" : result.status === "INVALID" ? "red" : "amber"
            }
          />
        )}
      </div>

      <div className="grid gap-4 sm:grid-cols-3 items-end">
        <div>
          <label className="block text-xs font-semibold text-slate-600">
            {t.firstTreeSizeLabel}
          </label>
          <input
            type="number"
            min={0}
            max={totalRecords}
            value={firstSize}
            onChange={(e) => setFirstSize(Number(e.target.value))}
            className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm"
          />
        </div>
        <div>
          <label className="block text-xs font-semibold text-slate-600">
            {t.secondTreeSizeLabel}
          </label>
          <input
            type="number"
            min={0}
            max={totalRecords}
            value={secondSize}
            onChange={(e) => setSecondSize(Number(e.target.value))}
            className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm"
          />
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            disabled={loading}
            onClick={() => runInspection(firstSize, secondSize)}
            className="rounded-xl bg-[#0A2540] px-4 py-2 text-xs font-semibold text-white hover:bg-[#103559] disabled:opacity-60"
          >
            {loading ? t.rfcVerifyingBtn : t.rfcInspectBtn}
          </button>
          {result && (
            <button
              type="button"
              onClick={handleSimulateTamperedProof}
              className="inline-flex items-center gap-1.5 rounded-xl border border-rose-300 bg-rose-50 px-3 py-2 text-xs font-semibold text-rose-700 hover:bg-rose-100"
            >
              <Wrench className="h-3.5 w-3.5" />
              {t.rfcTestTamperBtn}
            </button>
          )}
        </div>
      </div>

      {checkpoints.length > 0 && (
        <div className="text-xs text-slate-600 flex flex-wrap items-center gap-2">
          <span className="font-semibold text-[#0A2540]">{t.signedCheckpointsAvail}</span>
          {checkpoints.slice(-5).map((cp) => (
            <button
              key={cp.checkpoint_seq}
              type="button"
              onClick={() => {
                setSecondSize(cp.tree_size);
                if (firstSize > cp.tree_size) setFirstSize(1);
                runInspection(Math.min(firstSize, cp.tree_size), cp.tree_size);
              }}
              className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 font-mono hover:border-teal-500"
            >
              CP#{cp.checkpoint_seq} (size={cp.tree_size})
            </button>
          ))}
        </div>
      )}

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-700">
          {error}
        </div>
      )}

      {tamperCheck && (
        <div className="rounded-xl border border-rose-300 bg-rose-50 px-4 py-3 text-xs text-rose-800 flex items-center gap-2">
          <ShieldAlert className="h-4 w-4 shrink-0 text-rose-600" />
          <span>
            <strong>{t.adversarialCheckLabel} ({tamperCheck.status}):</strong> {tamperCheck.reason}
          </span>
        </div>
      )}

      {result && (
        <div className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-5 items-center rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs">
            <div className="sm:col-span-2 space-y-1">
              <div className="font-bold text-[#0A2540]">
                {t.earlierTreeLabel} ({result.first_size})
              </div>
              <div className="font-mono break-all text-slate-600">{result.first_root}</div>
              {result.first_checkpoint && (
                <div className="text-[11px] text-teal-700 font-semibold">
                  CP#{result.first_checkpoint.checkpoint_seq} • Sig:{" "}
                  {result.first_checkpoint.signature_valid ? "VALID" : "INVALID"} • Witnessed:{" "}
                  {result.first_checkpoint.witnessed ? "YES" : "NO"}
                </div>
              )}
            </div>
            <div className="flex justify-center">
              <div className="inline-flex items-center gap-1 rounded-full bg-teal-100 px-3 py-1 font-mono font-bold text-teal-800">
                <span>{result.proof.length}</span>
                <span>SUBPROOF</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </div>
            </div>
            <div className="sm:col-span-2 space-y-1">
              <div className="font-bold text-[#0A2540]">
                {t.laterTreeLabel} ({result.second_size})
              </div>
              <div className="font-mono break-all text-slate-600">{result.second_root}</div>
              {result.second_checkpoint && (
                <div className="text-[11px] text-teal-700 font-semibold">
                  CP#{result.second_checkpoint.checkpoint_seq} • Sig:{" "}
                  {result.second_checkpoint.signature_valid ? "VALID" : "INVALID"} • Witnessed:{" "}
                  {result.second_checkpoint.witnessed ? "YES" : "NO"}
                </div>
              )}
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 p-4">
            <div className="flex items-center justify-between text-xs font-bold text-[#0A2540]">
              <span className="inline-flex items-center gap-1.5">
                <ShieldCheck className="h-4 w-4 text-teal-600" />
                {t.rfcSubproofNodesLabel} ({result.subproof_steps.length}) • Log ID: {result.log_id}
              </span>
              <span className="font-mono text-teal-700">{result.algorithm}</span>
            </div>
            {result.subproof_steps.length === 0 ? (
              <p className="mt-2 text-xs text-slate-500">
                {t.rfcEmptyProofMsg}
              </p>
            ) : (
              <div className="mt-3 space-y-1.5">
                {result.subproof_steps.map((s) => (
                  <div
                    key={s.step_index}
                    className="flex flex-wrap items-center gap-2 font-mono text-xs text-slate-700"
                  >
                    <span className="rounded bg-[#0A2540] px-2 py-0.5 text-[10px] font-bold text-white">
                      STEP {s.step_index}
                    </span>
                    <span className="break-all">{s.node_hash}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
