"use client";

import { useState } from "react";
import { Check, Copy } from "lucide-react";

interface HashPillProps {
  label?: string;
  value: string;
  truncate?: boolean;
}

export function HashPill({ label, value, truncate = true }: HashPillProps) {
  const [copied, setCopied] = useState(false);

  const display =
    truncate && value.length > 20
      ? `${value.slice(0, 10)}...${value.slice(-10)}`
      : value;

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(value);
      setCopied(true);
      setTimeout(() => setCopied(false), 1600);
    } catch {
      // ignore clipboard errors
    }
  };

  return (
    <div className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 font-mono text-xs text-slate-700">
      {label && <span className="font-sans font-semibold text-slate-500">{label}:</span>}
      <span title={value} className="break-all">
        {display}
      </span>
      <button
        type="button"
        onClick={handleCopy}
        className="rounded p-0.5 text-slate-400 hover:bg-slate-200 hover:text-slate-700 transition"
        title="Copy full value"
      >
        {copied ? <Check className="h-3.5 w-3.5 text-teal-600" /> : <Copy className="h-3.5 w-3.5" />}
      </button>
    </div>
  );
}
