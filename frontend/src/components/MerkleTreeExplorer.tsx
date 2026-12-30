"use client";

import { useEffect, useState } from "react";
import {
  ArrowDown,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  GitCommitHorizontal,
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

function shortHex(hex: string | null | undefined): string {
  if (!hex) return "—";
  if (hex.length <= 20) return hex;
  return `${hex.slice(0, 10)}…${hex.slice(-10)}`;
}

export function MerkleTreeExplorer({
  documentHash,
  merkleProof,
  expectedRoot,
  leafIndex,
  treeSize,
  title = "Interactive Merkle Inclusion Explorer (RFC 9162)",
}: MerkleTreeExplorerProps) {
  const [trace, setTrace] = useState<MerkleTraceResult | null>(null);
  const [expandedStep, setExpandedStep] = useState<number | null>(null);

  useEffect(() => {
    let cancelled = false;
    traceMerkleInclusion(documentHash, merkleProof, expectedRoot, leafIndex, treeSize).then(
      (res) => {
        if (!cancelled) {
          setTrace(res);
          setExpandedStep(res.steps.length > 0 ? 1 : null);
        }
      }
    );
    return () => {
      cancelled = true;
    };
  }, [documentHash, merkleProof, expectedRoot, leafIndex, treeSize]);

  return (
    <div className="mt-4 rounded-xl border border-slate-200 bg-slate-50 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wide text-[#0A2540]">
          <GitCommitHorizontal className="h-4 w-4 text-teal-600" />
          <span>
            {title} ({merkleProof.length} step{merkleProof.length === 1 ? "" : "s"})
          </span>
        </div>

        {trace ? (
          <span
            className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-bold ${
              trace.valid
                ? "bg-emerald-100 text-emerald-800 border border-emerald-200"
                : "bg-rose-100 text-rose-800 border border-rose-200"
            }`}
          >
            {trace.valid ? (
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

      {trace && (
        <div className="mt-3 space-y-2.5">
          {/* 1. Record Leaf */}
          <div className="rounded-lg border border-teal-200 bg-white p-3">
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
                {trace.documentHash || "—"}
              </div>
              <div className="break-all">
                <span className="font-semibold text-teal-700">leaf_hash: </span>
                {trace.leafHash || "Invalid"}
              </div>
            </div>
          </div>

          {/* 2. Sibling Steps */}
          {trace.singleLeaf && trace.steps.length === 0 && (
            <div className="rounded-lg border border-slate-200 bg-white p-3 text-xs text-slate-600">
              Single-leaf tree (<code>tree_size = 1</code>): empty inclusion proof (<code>[]</code>). The leaf hash directly forms the Merkle root.
            </div>
          )}

          {trace.steps.map((step) => {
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
              trace.valid
                ? "border-emerald-200 bg-emerald-50/70"
                : "border-rose-200 bg-rose-50/70"
            }`}
          >
            <div className="text-xs font-bold text-[#0A2540]">
              Checkpoint Root Comparison — {trace.valid ? "MATCH (PASS)" : "MISMATCH / INVALID (FAIL)"}
            </div>
            <p className="mt-1 text-xs text-slate-700">{trace.reason}</p>
            <div className="mt-2 space-y-1 font-mono text-[11px] break-all">
              <div>
                <span className="font-semibold text-slate-600">Computed Root: </span>
                <span className="text-slate-900">{trace.computedRoot || "Not reached"}</span>
              </div>
              <div>
                <span className="font-semibold text-slate-600">Trusted Root:  </span>
                <span className="text-slate-900">{trace.expectedRoot || "Missing"}</span>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
