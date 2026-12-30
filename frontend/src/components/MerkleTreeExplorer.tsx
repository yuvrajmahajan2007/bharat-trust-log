"use client";

import { useEffect, useState } from "react";
import {
  ArrowDown,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  FlaskConical,
  GitCommitHorizontal,
  RotateCcw,
  ShieldAlert,
} from "lucide-react";
import { MerkleTraceResult, traceMerkleInclusion } from "@/lib/offlineVerifier";

interface MerkleTreeExplorerProps {
  documentHash: string;
  merkleProof: Array<{ hash: string; position: string }>;
  expectedRoot: string;
  leafIndex?: number;
  treeSize?: number;
  title?: string;
}

type PreviewTamperMode = "none" | "leaf" | "sibling";

function shortHex(hex: string | null | undefined): string {
  if (!hex) return "—";
  if (hex.length <= 20) return hex;
  return `${hex.slice(0, 10)}…${hex.slice(-10)}`;
}

function flipFirstByte(hex: string): string {
  if (!hex || hex.length < 4) return "deadbeef";
  const prefix = hex.startsWith("0000") ? "ffff" : "0000";
  return `${prefix}${hex.slice(4)}`;
}

export function MerkleTreeExplorer({
  documentHash,
  merkleProof,
  expectedRoot,
  leafIndex,
  treeSize,
  title = "Interactive Merkle Inclusion Explorer (RFC 9162)",
}: MerkleTreeExplorerProps) {
  const [originalTrace, setOriginalTrace] = useState<MerkleTraceResult | null>(null);
  const [previewTrace, setPreviewTrace] = useState<MerkleTraceResult | null>(null);
  const [tamperMode, setTamperMode] = useState<PreviewTamperMode>("none");
  const [expandedStep, setExpandedStep] = useState<number | null>(null);

  useEffect(() => {
    let cancelled = false;
    setTamperMode("none");
    setPreviewTrace(null);
    traceMerkleInclusion(documentHash, merkleProof, expectedRoot, leafIndex, treeSize).then(
      (res) => {
        if (!cancelled) {
          setOriginalTrace(res);
          setExpandedStep(res.steps.length > 0 ? 1 : null);
        }
      }
    );
    return () => {
      cancelled = true;
    };
  }, [documentHash, merkleProof, expectedRoot, leafIndex, treeSize]);

  const handlePreviewTamper = async (mode: PreviewTamperMode) => {
    setTamperMode(mode);
    if (mode === "none") {
      setPreviewTrace(null);
      return;
    }
    const simDocHash = mode === "leaf" ? flipFirstByte(documentHash) : documentHash;
    const simProof =
      mode === "sibling" && merkleProof.length > 0
        ? merkleProof.map((step, i) =>
            i === 0 ? { ...step, hash: flipFirstByte(step.hash) } : step
          )
        : merkleProof;
    const res = await traceMerkleInclusion(simDocHash, simProof, expectedRoot, leafIndex, treeSize);
    setPreviewTrace(res);
    if (res.steps.length > 0) setExpandedStep(1);
  };

  const activeTrace = tamperMode !== "none" && previewTrace ? previewTrace : originalTrace;

  return (
    <div className="mt-4 rounded-xl border border-slate-200 bg-slate-50 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wide text-[#0A2540]">
          <GitCommitHorizontal className="h-4 w-4 text-teal-600" />
          <span>
            {title} ({merkleProof.length} step{merkleProof.length === 1 ? "" : "s"})
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {tamperMode !== "none" && (
            <span className="inline-flex items-center gap-1 rounded-full border border-amber-300 bg-amber-100 px-2.5 py-0.5 text-[10px] font-bold uppercase text-amber-900">
              <FlaskConical className="h-3 w-3" />
              IN-MEMORY TAMPER PREVIEW
            </span>
          )}
          {activeTrace ? (
            <span
              className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-bold ${
                activeTrace.valid
                  ? "bg-emerald-100 text-emerald-800 border border-emerald-200"
                  : "bg-rose-100 text-rose-800 border border-rose-200"
              }`}
            >
              {activeTrace.valid ? (
                <>
                  <CheckCircle2 className="h-3.5 w-3.5" />
                  PASS
                </>
              ) : (
                <>
                  <ShieldAlert className="h-3.5 w-3.5" />
                  FAIL
                </>
              )}
            </span>
          ) : (
            <span className="text-[11px] text-slate-500">Computing WebCrypto trace...</span>
          )}
        </div>
      </div>

      {/* Visual Path Legend */}
      <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1.5 rounded-lg border border-slate-200/80 bg-white px-3 py-2 text-[11px] font-medium text-slate-600">
        <span className="font-mono text-[10px] font-bold uppercase tracking-wider text-slate-500">
          Legend
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-full bg-emerald-600" />
          Verified Path
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-full bg-sky-500" />
          Sibling Proof Node
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-full bg-rose-600" />
          Tampered / Mismatched
        </span>
      </div>

      {/* Non-destructive In-Memory Tamper Propagation Controls */}
      <div className="mt-3 flex flex-wrap items-center gap-2 rounded-lg border border-slate-200 bg-white px-3 py-2">
        <span className="text-[11px] font-semibold text-slate-600">
          IN-MEMORY TAMPER PREVIEW:
        </span>
        <button
          type="button"
          onClick={() => handlePreviewTamper("leaf")}
          className={`rounded-md px-2.5 py-1 text-[11px] font-semibold border transition ${
            tamperMode === "leaf"
              ? "border-rose-300 bg-rose-100 text-rose-800"
              : "border-slate-200 bg-slate-50 text-slate-700 hover:border-rose-300"
          }`}
        >
          Tamper Leaf Hash
        </button>
        {merkleProof.length > 0 && (
          <button
            type="button"
            onClick={() => handlePreviewTamper("sibling")}
            className={`rounded-md px-2.5 py-1 text-[11px] font-semibold border transition ${
              tamperMode === "sibling"
                ? "border-rose-300 bg-rose-100 text-rose-800"
                : "border-slate-200 bg-slate-50 text-slate-700 hover:border-rose-300"
            }`}
          >
            Tamper Sibling #1
          </button>
        )}
        {tamperMode !== "none" && (
          <button
            type="button"
            onClick={() => handlePreviewTamper("none")}
            className="ml-auto inline-flex items-center gap-1 rounded-md border border-teal-300 bg-teal-50 px-2.5 py-1 text-[11px] font-semibold text-teal-800 hover:bg-teal-100 transition"
          >
            <RotateCcw className="h-3 w-3" />
            Reset to Original Proof
          </button>
        )}
      </div>

      {activeTrace && (
        <div className="mt-3 space-y-2.5">
          {/* Visual Level-by-Level Leaf-to-Root Tree Diagram */}
          <div className="rounded-lg border border-slate-200 bg-white p-3">
            <div className="text-[11px] font-bold uppercase tracking-wide text-slate-500">
              Visual Level-by-Level Hash Propagation (Leaf → Root)
            </div>
            <div className="mt-2 space-y-2">
              <div className="flex flex-wrap items-center gap-2 text-[11px] font-mono">
                <span className="rounded bg-slate-100 px-2 py-0.5 font-semibold text-slate-700">
                  L0 (Leaf)
                </span>
                <span
                  className={`rounded px-2 py-0.5 border ${
                    tamperMode === "leaf"
                      ? "border-rose-300 bg-rose-50 text-rose-800 font-semibold"
                      : "border-teal-200 bg-teal-50 text-teal-800"
                  }`}
                >
                  {shortHex(activeTrace.leafHash)}
                </span>
                {tamperMode === "leaf" && originalTrace?.leafHash && (
                  <span className="text-rose-600 text-[10px]">
                    (diverged from {shortHex(originalTrace.leafHash)})
                  </span>
                )}
              </div>

              {activeTrace.steps.map((step, idx) => {
                const origStep = originalTrace?.steps[idx];
                const diverged =
                  tamperMode !== "none" &&
                  origStep &&
                  origStep.parentHash !== step.parentHash;
                return (
                  <div key={step.stepNumber} className="flex flex-wrap items-center gap-2 text-[11px] font-mono">
                    <span className="rounded bg-slate-100 px-2 py-0.5 font-semibold text-slate-700">
                      L{step.stepNumber}
                    </span>
                    <span
                      className={`rounded px-2 py-0.5 border ${
                        step.position === "left"
                          ? "border-indigo-200 bg-indigo-50 text-indigo-800"
                          : "border-amber-200 bg-amber-50 text-amber-800"
                      }`}
                    >
                      {step.position.toUpperCase()} {shortHex(step.siblingHash)}
                    </span>
                    <span className="text-slate-400">→</span>
                    <span
                      className={`rounded px-2 py-0.5 border ${
                        diverged
                          ? "border-rose-300 bg-rose-50 text-rose-800 font-semibold"
                          : "border-emerald-200 bg-emerald-50 text-emerald-800"
                      }`}
                    >
                      {shortHex(step.parentHash)}
                    </span>
                    {diverged && (
                      <span className="text-[10px] font-sans font-semibold text-rose-600">
                        tamper propagated
                      </span>
                    )}
                  </div>
                );
              })}
            </div>
          </div>

          {/* 1. Record Leaf */}
          <div
            className={`rounded-lg border p-3 bg-white ${
              tamperMode === "leaf" ? "border-rose-300" : "border-teal-200"
            }`}
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-[11px] font-bold uppercase tracking-wide text-teal-700">
                Record Leaf{typeof leafIndex === "number" ? ` (Index #${leafIndex})` : ""}
              </span>
              <span className="font-mono text-[11px] text-slate-500">
                Leaf = SHA-256(0x00 || document_hash)
              </span>
            </div>
            <div className="mt-1.5 grid gap-1 font-mono text-xs text-slate-700">
              <div className="break-all">
                <span className="font-semibold text-slate-500">document_hash: </span>
                {activeTrace.documentHash || "—"}
              </div>
              <div className="break-all">
                <span className="font-semibold text-teal-700">leaf_hash: </span>
                {activeTrace.leafHash || "Invalid"}
              </div>
            </div>
          </div>

          {/* 2. Sibling Steps */}
          {activeTrace.singleLeaf && activeTrace.steps.length === 0 && (
            <div className="rounded-lg border border-slate-200 bg-white p-3 text-xs text-slate-600">
              Single-leaf tree (<code>tree_size = 1</code>): empty inclusion proof (<code>[]</code>). The leaf hash directly forms the Merkle root.
            </div>
          )}

          {activeTrace.steps.map((step) => {
            const isOpen = expandedStep === step.stepNumber;
            const isLeftSibling = step.position === "left";
            return (
              <div key={step.stepNumber}>
                <div className="flex justify-center py-0.5 text-slate-400">
                  <ArrowDown className="h-3.5 w-3.5" />
                </div>
                <div className="rounded-lg border border-slate-200 bg-white">
                  <button
                    type="button"
                    aria-expanded={isOpen}
                    onClick={() => setExpandedStep(isOpen ? null : step.stepNumber)}
                    className="flex w-full flex-wrap items-center justify-between gap-2 px-3 py-2.5 text-left hover:bg-slate-50 transition"
                  >
                    <div className="flex flex-wrap items-center gap-2">
                      {isOpen ? (
                        <ChevronDown className="h-4 w-4 text-slate-400" />
                      ) : (
                        <ChevronRight className="h-4 w-4 text-slate-400" />
                      )}
                      <span className="text-xs font-bold text-[#0A2540]">
                        Step {step.stepNumber}
                      </span>
                      <span
                        className={`rounded px-2 py-0.5 font-mono text-[10px] font-bold uppercase ${
                          isLeftSibling
                            ? "bg-indigo-100 text-indigo-800"
                            : "bg-amber-100 text-amber-800"
                        }`}
                      >
                        {isLeftSibling ? "LEFT SIBLING" : "RIGHT SIBLING"}
                      </span>
                      <span className="font-mono text-xs text-slate-600">
                        {shortHex(step.siblingHash)}
                      </span>
                    </div>
                    <span className="font-mono text-[11px] text-teal-700">
                      → {shortHex(step.parentHash)}
                    </span>
                  </button>

                  {isOpen && (
                    <div className="border-t border-slate-100 bg-slate-50/70 px-3 py-2.5 font-mono text-[11px] space-y-1.5">
                      <div className="text-slate-500">
                        Parent = SHA-256(0x01 ||{" "}
                        {isLeftSibling ? "Sibling (Left) || Current (Right)" : "Current (Left) || Sibling (Right)"})
                      </div>
                      <div className="break-all">
                        <span className="font-semibold text-slate-600">
                          Left Input ({isLeftSibling ? "Sibling" : "Current"}):{" "}
                        </span>
                        <span className={isLeftSibling ? "text-indigo-700 font-semibold" : "text-slate-800"}>
                          {step.inputLeft}
                        </span>
                      </div>
                      <div className="break-all">
                        <span className="font-semibold text-slate-600">
                          Right Input ({isLeftSibling ? "Current" : "Sibling"}):{" "}
                        </span>
                        <span className={!isLeftSibling ? "text-amber-700 font-semibold" : "text-slate-800"}>
                          {step.inputRight}
                        </span>
                      </div>
                      <div className="break-all pt-1 border-t border-slate-200/70">
                        <span className="font-semibold text-teal-700">Intermediate Parent Hash: </span>
                        <span className="text-slate-900">{step.parentHash}</span>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            );
          })}

          <div className="flex justify-center py-0.5 text-slate-400">
            <ArrowDown className="h-3.5 w-3.5" />
          </div>

          {/* 3. Final Root Comparison */}
          <div
            className={`rounded-lg border p-3 ${
              activeTrace.valid
                ? "border-emerald-200 bg-emerald-50/70"
                : "border-rose-200 bg-rose-50/70"
            }`}
          >
            <div className="text-xs font-bold text-[#0A2540]">
              Checkpoint Root Comparison — {activeTrace.valid ? "MATCH (PASS)" : "MISMATCH / INVALID (FAIL)"}
            </div>
            <p className="mt-1 text-xs text-slate-700">{activeTrace.reason}</p>
            <div className="mt-2 space-y-1 font-mono text-[11px] break-all">
              <div>
                <span className="font-semibold text-slate-600">Computed Root: </span>
                <span className="text-slate-900">{activeTrace.computedRoot || "Not reached"}</span>
              </div>
              <div>
                <span className="font-semibold text-slate-600">Trusted Root:  </span>
                <span className="text-slate-900">{activeTrace.expectedRoot || "Missing"}</span>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
