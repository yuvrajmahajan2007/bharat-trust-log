"use client";

import { Suspense, useCallback, useEffect, useRef, useState } from "react";
import { useSearchParams } from "next/navigation";
import {
  Award,
  BookOpen,
  CheckCircle2,
  Download,
  FileCheck2,
  KeyRound,
  Loader2,
  QrCode,
  Search,
  ShieldAlert,
  ShieldCheck,
  Upload,
  WifiOff,
} from "lucide-react";
import { api, AuditSummary, RecordQrJson, VerifyResponse } from "@/lib/api";
import {
  OfflineVerificationResult,
  verifyProofBundleOffline,
} from "@/lib/offlineVerifier";
import {
  applyPinDecisionToStorage,
  evaluateTrustAnchorPinning,
  PinEvaluationResult,
  TRUSTED_AUTH_STORAGE_KEY,
  TRUSTED_WITNESS_STORAGE_KEY,
} from "@/lib/trustAnchorPinning";
import { parseQrVerificationInput } from "@/lib/qrHelper";
import { HashPill } from "@/components/HashPill";
import { MerkleTreeExplorer } from "@/components/MerkleTreeExplorer";
import { QrScannerPanel } from "@/components/QrScannerPanel";
import { StatusBadge } from "@/components/StatusBadge";
import { VerifiedCertificate } from "@/components/VerifiedCertificate";
import { useLanguage } from "@/lib/i18n";

function VerifyContent() {
  const { t } = useLanguage();
  const searchParams = useSearchParams();
  const initialRecord = searchParams.get("record") || "";
  const initialHash = searchParams.get("hash") || "";
  const initialToken = searchParams.get("token") || "";

  const [recordNumber, setRecordNumber] = useState(initialRecord);
  const [documentHash, setDocumentHash] = useState(initialHash);
  const [holderToken, setHolderToken] = useState(initialToken);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<VerifyResponse | null>(null);

  const [mode, setMode] = useState<"online" | "offline">("online");
  const [bundleText, setBundleText] = useState("");
  const [trustedAuthPub, setTrustedAuthPub] = useState("");
  const [trustedWitnessPub, setTrustedWitnessPub] = useState("");
  const [pinStatus, setPinStatus] = useState<string | null>(null);
  const [pinBusy, setPinBusy] = useState(false);
  const [pendingKeyChange, setPendingKeyChange] = useState<Extract<
    PinEvaluationResult,
    { status: "CONFIRM_REQUIRED" }
  > | null>(null);
  const mountedRef = useRef(true);
  const [offlineResult, setOfflineResult] = useState<OfflineVerificationResult | null>(null);
  const [offlineBusy, setOfflineBusy] = useState(false);
  const [certQr, setCertQr] = useState<RecordQrJson | null>(null);
  const [certAudit, setCertAudit] = useState<AuditSummary | null>(null);
  const [certTimestamp, setCertTimestamp] = useState<string>("");
  const [certLoading, setCertLoading] = useState(false);
  const [qrUrlInput, setQrUrlInput] = useState("");
  const [qrOrigin, setQrOrigin] = useState("https://btl-web-cop4.onrender.com");

  useEffect(() => {
    setQrOrigin(window.location.origin);
  }, []);

  useEffect(() => {
    mountedRef.current = true;
    try {
      const savedAuth = localStorage.getItem(TRUSTED_AUTH_STORAGE_KEY) || "";
      const savedWit = localStorage.getItem(TRUSTED_WITNESS_STORAGE_KEY) || "";
      if (savedAuth) setTrustedAuthPub(savedAuth);
      if (savedWit) setTrustedWitnessPub(savedWit);
    } catch {
      // ignore storage errors
    }
    return () => {
      mountedRef.current = false;
    };
  }, []);

  const handlePinLiveKeys = async () => {
    if (pinBusy || pendingKeyChange) return;
    setPinBusy(true);
    setPinStatus(null);
    try {
      const summary = await api.getAuditSummary();
      if (!mountedRef.current) return;

      let existingAuth = trustedAuthPub;
      let existingWit = trustedWitnessPub;
      try {
        existingAuth = localStorage.getItem(TRUSTED_AUTH_STORAGE_KEY) ?? existingAuth;
        existingWit = localStorage.getItem(TRUSTED_WITNESS_STORAGE_KEY) ?? existingWit;
      } catch {
        // fallback to in-memory state
      }

      const evaluation = await evaluateTrustAnchorPinning({
        existingAuthHex: existingAuth,
        existingWitnessHex: existingWit,
        fetchedAuthHex: summary.public_key_hex || "",
        fetchedWitnessHex:
          summary.latest_witnessed_checkpoint?.witness_public_key_hex || "",
      });
      if (!mountedRef.current) return;

      if (evaluation.status === "REJECTED") {
        setPinStatus(`Key pinning rejected: ${evaluation.reason}`);
        return;
      }

      if (evaluation.status === "NO_CHANGE") {
        setPinStatus(
          "Existing trusted Authority and Witness keys already match the live Authority API response."
        );
        return;
      }

      if (evaluation.status === "CONFIRM_REQUIRED") {
        setPendingKeyChange(evaluation);
        return;
      }

      try {
        const applied = applyPinDecisionToStorage(localStorage, evaluation);
        setTrustedAuthPub(applied.authHex);
        setTrustedWitnessPub(applied.witnessHex);
      } catch {
        setTrustedAuthPub(evaluation.authHex);
        if (evaluation.witnessHex) setTrustedWitnessPub(evaluation.witnessHex);
      }
      setPinStatus(evaluation.witnessHex ? t.pinSuccessBoth : t.pinSuccessAuthOnly);
    } catch (err) {
      if (!mountedRef.current) return;
      setPinStatus(
        err instanceof Error
          ? `${t.pinErrorPrefix} (${err.message}).`
          : t.pinErrorPrefix
      );
    } finally {
      if (mountedRef.current) {
        setPinBusy(false);
      }
    }
  };

  const handleKeepExistingKeys = () => {
    setPendingKeyChange(null);
    setPinStatus("Kept existing trusted keys. No keys were replaced.");
  };

  const handleConfirmKeyReplacement = () => {
    if (!pendingKeyChange) return;
    try {
      const applied = applyPinDecisionToStorage(localStorage, pendingKeyChange);
      setTrustedAuthPub(applied.authHex);
      setTrustedWitnessPub(applied.witnessHex);
    } catch {
      if (pendingKeyChange.changes.authority) {
        setTrustedAuthPub(pendingKeyChange.fetchedAuthHex);
      }
      if (pendingKeyChange.changes.witness && pendingKeyChange.fetchedWitnessHex) {
        setTrustedWitnessPub(pendingKeyChange.fetchedWitnessHex);
      }
    }
    setPendingKeyChange(null);
    setPinStatus("Replaced changed trusted key(s) from Authority API response.");
  };

  const handleRunOfflineVerify = async (jsonStr?: string) => {
    const raw = jsonStr ?? bundleText;
    if (!raw.trim()) return;
    setOfflineBusy(true);
    try {
      const res = await verifyProofBundleOffline(raw, {
        trustedAuthorityPubHex: trustedAuthPub,
        trustedWitnessPubHex: trustedWitnessPub,
      });
      setOfflineResult(res);
    } finally {
      setOfflineBusy(false);
    }
  };

  const handleDownloadProofBundle = async (recNum: string) => {
    setError(null);
    try {
      const bundle = await api.getProofBundle(recNum, holderToken || undefined);
      const blob = new Blob([JSON.stringify(bundle, null, 2)], {
        type: "application/json",
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${recNum}.btl-proof.json`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(
        err instanceof Error
          ? `${err.message} — Sign in as an authorized department officer to export unredacted proof bundles.`
          : "Sign in as an authorized department officer to export unredacted proof bundles."
      );
    }
  };

  const handleLoadCurrentBundleToOffline = async (recNum: string) => {
    setError(null);
    try {
      const bundle = await api.getProofBundle(recNum, holderToken || undefined);
      const pretty = JSON.stringify(bundle, null, 2);
      setBundleText(pretty);
      setMode("offline");
      await handleRunOfflineVerify(pretty);
    } catch (err) {
      setError(
        err instanceof Error
          ? `${err.message} — Sign in as an authorized department officer to export unredacted proof bundles, or upload a saved .btl-proof.json file in Verify Offline.`
          : "Failed to export proof bundle"
      );
    }
  };

  const handleGenerateCertificate = async (recNum: string) => {
    setCertLoading(true);
    setError(null);
    try {
      const [qr, summary] = await Promise.all([
        api.getRecordQr(recNum),
        api.getAuditSummary().catch(() => null),
      ]);
      setCertQr(qr);
      setCertAudit(summary);
      setCertTimestamp(new Date().toISOString());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to generate certificate");
    } finally {
      setCertLoading(false);
    }
  };

  const runVerification = useCallback(async (rec: string, hash: string) => {
    if (!rec.trim() && !hash.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const res = await api.verifyRecord({
        record_number: rec.trim() || undefined,
        document_hash: hash.trim() || undefined,
      });
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Verification request failed");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (initialRecord || initialHash) {
      const qs = new URLSearchParams();
      if (initialRecord) qs.set("record", initialRecord);
      if (initialHash) qs.set("hash", initialHash);
      const parsed = parseQrVerificationInput(`?${qs.toString()}`);
      if (!parsed.ok) {
        setError(parsed.error || "Invalid QR verification URL parameters.");
        return;
      }
      runVerification(parsed.recordNumber || "", parsed.documentHash || "");
    }
  }, [initialRecord, initialHash, runVerification]);

  const processQrPayload = useCallback(
    async (rawPayload: string) => {
      setError(null);
      const parsed = parseQrVerificationInput(rawPayload);
      if (!parsed.ok) {
        setError(parsed.error || "Invalid QR URL.");
        return;
      }
      const rec = parsed.recordNumber || "";
      const h = parsed.documentHash || "";
      setRecordNumber(rec);
      setDocumentHash(h);
      if (parsed.holderToken) setHolderToken(parsed.holderToken);
      await runVerification(rec, h);
    },
    [runVerification]
  );

  const handleQrUrlSubmit = async () => {
    await processQrPayload(qrUrlInput);
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    runVerification(recordNumber, documentHash);
  };

  return (
    <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6 lg:px-8 animate-fade-in-up">
      <div className="no-print border-b border-slate-200 pb-6">
        <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-teal-600">
          <FileCheck2 className="h-4 w-4" />
          {t.verifyPortalBadge}
        </div>
        <h1 className="mt-1 text-2xl font-bold text-[#0A2540] sm:text-3xl">
          {t.verifyTitle}
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          {t.verifySub}
        </p>

        <div className="mt-4 inline-flex rounded-xl border border-slate-200 bg-slate-100 p-1">
          <button
            type="button"
            onClick={() => setMode("online")}
            className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-xs font-semibold transition ${
              mode === "online"
                ? "bg-[#0A2540] text-white shadow-xs"
                : "text-slate-600 hover:text-[#0A2540]"
            }`}
          >
            <Search className="h-3.5 w-3.5" />
            {t.verifyOnlineTab}
          </button>
          <button
            type="button"
            onClick={() => setMode("offline")}
            className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-xs font-semibold transition ${
              mode === "offline"
                ? "bg-teal-600 text-white shadow-xs"
                : "text-slate-600 hover:text-[#0A2540]"
            }`}
          >
            <WifiOff className="h-3.5 w-3.5" />
            {t.verifyOfflineTab}
          </button>
        </div>
      </div>

      {mode === "offline" && (
        <div className="mt-8 space-y-6">
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2 text-sm font-bold text-[#0A2540]">
                <KeyRound className="h-4 w-4 text-teal-600" />
                {t.trustedAnchorsHeading}
              </div>
              <button
                type="button"
                onClick={handlePinLiveKeys}
                disabled={pinBusy || Boolean(pendingKeyChange)}
                className="inline-flex items-center gap-1.5 rounded-lg border border-teal-600 px-3 py-1.5 text-xs font-semibold text-teal-700 hover:bg-teal-50 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {pinBusy && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                {t.pinKeysBtn}
              </button>
            </div>
            {pendingKeyChange && (
              <div
                role="dialog"
                aria-modal="true"
                aria-labelledby="key-change-dialog-title"
                className="rounded-xl border-2 border-amber-400 bg-amber-50 p-4 text-xs text-amber-950 space-y-3"
              >
                <div className="flex items-start gap-2">
                  <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
                  <div className="space-y-1">
                    <div id="key-change-dialog-title" className="font-bold text-sm text-amber-950">
                      Trusted Key Change Detected (
                      {pendingKeyChange.changes.authority && pendingKeyChange.changes.witness
                        ? "Authority & Witness"
                        : pendingKeyChange.changes.authority
                        ? "Authority"
                        : "Witness"}
                      )
                    </div>
                    <p className="text-amber-900">
                      Confirming replacement trusts the key returned by the Authority API. It does NOT independently authenticate that key.
                    </p>
                  </div>
                </div>
                <div className="space-y-2">
                  {pendingKeyChange.changes.authority && (
                    <div className="rounded-lg border border-amber-200 bg-white p-2.5 font-mono text-[11px] space-y-1">
                      <div className="font-sans font-semibold text-amber-900">Authority Public Key Changed</div>
                      <div>
                        <span className="font-semibold">Existing fingerprint:</span>{" "}
                        {pendingKeyChange.changes.authority.existingFingerprint}
                      </div>
                      <div>
                        <span className="font-semibold">Newly fetched fingerprint:</span>{" "}
                        {pendingKeyChange.changes.authority.fetchedFingerprint}
                      </div>
                    </div>
                  )}
                  {pendingKeyChange.changes.witness && (
                    <div className="rounded-lg border border-amber-200 bg-white p-2.5 font-mono text-[11px] space-y-1">
                      <div className="font-sans font-semibold text-amber-900">Witness Public Key Changed</div>
                      <div>
                        <span className="font-semibold">Existing fingerprint:</span>{" "}
                        {pendingKeyChange.changes.witness.existingFingerprint}
                      </div>
                      <div>
                        <span className="font-semibold">Newly fetched fingerprint:</span>{" "}
                        {pendingKeyChange.changes.witness.fetchedFingerprint}
                      </div>
                    </div>
                  )}
                </div>
                <div className="flex flex-wrap gap-2 pt-1">
                  <button
                    type="button"
                    onClick={handleKeepExistingKeys}
                    className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-800 hover:bg-slate-100"
                  >
                    KEEP EXISTING TRUSTED KEYS
                  </button>
                  <button
                    type="button"
                    onClick={handleConfirmKeyReplacement}
                    className="rounded-lg bg-amber-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-amber-800"
                  >
                    CONFIRM KEY REPLACEMENT
                  </button>
                </div>
              </div>
            )}
            {pinStatus && (
              <div className="rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2 text-xs text-slate-700">
                {pinStatus}
              </div>
            )}
            <div className="space-y-3.5">
              <div>
                <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-600">
                  {t.trustedAuthPubLabel}
                </label>
                <input
                  type="text"
                  value={trustedAuthPub}
                  onChange={(e) => {
                    setTrustedAuthPub(e.target.value);
                    try {
                      localStorage.setItem(TRUSTED_AUTH_STORAGE_KEY, e.target.value);
                    } catch {
                      // ignore
                    }
                  }}
                  placeholder={t.trustedAuthPubPlaceholder}
                  className="mt-1.5 w-full rounded-xl border border-slate-300 bg-slate-50/70 px-3.5 py-2.5 font-mono text-[11px] text-[#0A2540] focus:border-teal-500 focus:bg-white focus:outline-none focus:ring-2 focus:ring-teal-500/20"
                />
              </div>
              <div>
                <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-600">
                  {t.trustedWitnessPubLabel}
                </label>
                <input
                  type="text"
                  value={trustedWitnessPub}
                  onChange={(e) => {
                    setTrustedWitnessPub(e.target.value);
                    try {
                      localStorage.setItem(TRUSTED_WITNESS_STORAGE_KEY, e.target.value);
                    } catch {
                      // ignore
                    }
                  }}
                  placeholder={t.trustedWitnessPubPlaceholder}
                  className="mt-1.5 w-full rounded-xl border border-slate-300 bg-slate-50/70 px-3.5 py-2.5 font-mono text-[11px] text-[#0A2540] focus:border-teal-500 focus:bg-white focus:outline-none focus:ring-2 focus:ring-teal-500/20"
                />
              </div>
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <label className="text-sm font-bold text-[#0A2540]">
                {t.uploadOrPasteLabel}
              </label>
              <label className="inline-flex cursor-pointer items-center gap-2 rounded-lg border border-slate-300 bg-slate-50 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100">
                <Upload className="h-3.5 w-3.5" />
                {t.offlineUploadBtn}
                <input
                  type="file"
                  accept=".json,.btl-proof.json,application/json"
                  className="hidden"
                  onChange={async (e) => {
                    const file = e.target.files?.[0];
                    if (!file) return;
                    const text = await file.text();
                    setBundleText(text);
                    await handleRunOfflineVerify(text);
                  }}
                />
              </label>
            </div>
            <textarea
              rows={8}
              value={bundleText}
              onChange={(e) => setBundleText(e.target.value)}
              placeholder={t.bundleTextareaPlaceholder}
              className="w-full rounded-xl border border-slate-300 p-3 font-mono text-xs focus:border-teal-500 focus:outline-none"
            />
            <div className="flex flex-wrap items-center gap-3">
              <button
                type="button"
                disabled={offlineBusy || !bundleText.trim()}
                onClick={() => handleRunOfflineVerify()}
                className="inline-flex items-center gap-2 rounded-xl bg-teal-600 px-6 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-teal-500 disabled:cursor-not-allowed disabled:opacity-55"
              >
                {offlineBusy ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    {t.runningWebCryptoMsg}
                  </>
                ) : (
                  <>
                    <ShieldCheck className="h-4 w-4" />
                    {t.offlineVerifyBtn}
                  </>
                )}
              </button>
              {!bundleText.trim() && (
                <span className="text-xs text-slate-500">
                  Upload or paste a <code className="font-mono text-[11px] text-[#0A2540]">.btl-proof.json</code> bundle above to enable offline WebCrypto verification.
                </span>
              )}
            </div>
          </div>

          {offlineResult && (
            <div
              className={`rounded-2xl border p-6 shadow-sm space-y-4 ${
                offlineResult.verdict === "VALID"
                  ? "border-teal-300 bg-teal-50/70"
                  : offlineResult.verdict === "INVALID"
                    ? "border-rose-300 bg-rose-50/70"
                    : "border-amber-300 bg-amber-50/70"
              }`}
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-lg font-bold text-[#0A2540]">
                  {t.offlineVerdictTitle}
                </h2>
                <StatusBadge
                  status={
                    offlineResult.verdict === "VALID"
                      ? "VALID"
                      : offlineResult.verdict === "INVALID"
                        ? "INVALID"
                        : "INCOMPLETE / UNTRUSTED"
                  }
                  variant={
                    offlineResult.verdict === "VALID"
                      ? "teal"
                      : offlineResult.verdict === "INVALID"
                        ? "red"
                        : "amber"
                  }
                />
              </div>
              <p className="text-sm text-slate-700">{offlineResult.summary}</p>
              <div className="grid gap-3 sm:grid-cols-2">
                {offlineResult.checks.map((c) => (
                  <div
                    key={c.id}
                    className="rounded-xl border border-slate-200 bg-white p-3 text-xs space-y-1"
                  >
                    <div className="flex items-center justify-between font-bold text-[#0A2540]">
                      <span>{c.label}</span>
                      <span
                        className={
                          c.state === "PASS"
                            ? "text-teal-600"
                            : c.state === "FAIL"
                              ? "text-rose-600"
                              : "text-amber-600"
                        }
                      >
                        {c.state}
                      </span>
                    </div>
                    <p className="text-slate-600">{c.detail}</p>
                  </div>
                ))}
              </div>
              <div className="rounded-xl border border-slate-200 bg-white/80 px-3.5 py-2.5 text-xs text-slate-600">
                <strong>{t.offlineLimitationsLabel}</strong> {t.offlineLimitationsBody}{" "}
                {offlineResult.recordSummary?.checkpoint_timestamp
                  ? `(${offlineResult.recordSummary.checkpoint_timestamp})`
                  : ""}
                .
              </div>
              <details className="rounded-xl border border-slate-200 bg-white/90 text-xs">
                <summary className="cursor-pointer select-none px-3.5 py-2.5 font-semibold text-[#0A2540] hover:text-teal-700">
                  Inspect Raw Proof Bundle JSON
                </summary>
                <pre className="max-h-64 overflow-auto border-t border-slate-200 bg-slate-50 p-3 font-mono text-[11px] leading-relaxed text-slate-700 break-all whitespace-pre-wrap">
                  {bundleText}
                </pre>
              </details>
            </div>
          )}

          {/* Private DB vs Public Zero-PII Boundary Callout */}
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="sovereign-card rounded-2xl p-4 space-y-1.5">
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-[10px] font-bold uppercase tracking-wider text-slate-500">
                  Private Authority DB
                </span>
                <StatusBadge status="RESTRICTED" variant="navy" />
              </div>
              <p className="text-xs leading-relaxed text-slate-600">
                Stores citizen PII and secret per-record commitment salts. Never published on the public transparency log or Witness.
              </p>
            </div>
            <div className="sovereign-card rounded-2xl p-4 space-y-1.5">
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-[10px] font-bold uppercase tracking-wider text-teal-700">
                  Public Log Entry (Zero PII)
                </span>
                <StatusBadge status="HASHES ONLY" variant="teal" />
              </div>
              <p className="text-xs leading-relaxed text-slate-600">
                Exposes only salted SHA-256 leaf commitments, Ed25519 signatures, Merkle proofs, and Witnessed checkpoints for independent verification.
              </p>
            </div>
          </div>
        </div>
      )}

      {mode === "online" && (
      <>

      <form
        onSubmit={handleSubmit}
        className="no-print mt-8 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4"
      >
        <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5 space-y-2">
          <label
            htmlFor="qr-url-input"
            className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-[#0A2540]"
          >
            <QrCode className="h-3.5 w-3.5 text-teal-600" />
            {t.qrUrlLabel}
          </label>
          <div className="flex flex-col gap-2 sm:flex-row">
            <input
              id="qr-url-input"
              type="text"
              value={qrUrlInput}
              onChange={(e) => setQrUrlInput(e.target.value)}
              placeholder={
                t.qrUrlPlaceholder.includes("localhost:3000")
                  ? t.qrUrlPlaceholder.replace("http://localhost:3000", qrOrigin)
                  : t.qrUrlPlaceholder
              }
              className="flex-1 rounded-xl border border-slate-300 bg-white px-3.5 py-2 font-mono text-xs focus:border-teal-500 focus:outline-none"
            />
            <button
              type="button"
              onClick={handleQrUrlSubmit}
              className="rounded-xl bg-[#0A2540] px-4 py-2 text-xs font-semibold text-white hover:bg-[#103559]"
            >
              {t.qrParseBtn}
            </button>
          </div>
          <QrScannerPanel onDecoded={processQrPayload} />
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label
              htmlFor="verify-record-number"
              className="block text-xs font-semibold uppercase tracking-wide text-slate-600"
            >
              {t.recordNumberLabel}
            </label>
            <input
              id="verify-record-number"
              type="text"
              value={recordNumber}
              onChange={(e) => setRecordNumber(e.target.value)}
              placeholder="e.g. BTL-2026-000001"
              className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 font-mono text-sm focus:border-teal-500 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
            />
          </div>

          <div>
            <label
              htmlFor="verify-doc-hash"
              className="block text-xs font-semibold uppercase tracking-wide text-slate-600"
            >
              {t.docHashLabel}
            </label>
            <input
              id="verify-doc-hash"
              type="text"
              value={documentHash}
              onChange={(e) => setDocumentHash(e.target.value)}
              placeholder={t.docHashPlaceholder}
              className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 font-mono text-sm focus:border-teal-500 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
            />
          </div>
        </div>

        {error && (
          <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
            {error}
          </div>
        )}

        <button
          type="submit"
          disabled={loading}
          className="inline-flex items-center gap-2 rounded-xl bg-teal-600 px-6 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-teal-500 disabled:opacity-60"
        >
          {loading ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              {t.verifyingProofsMsg}
            </>
          ) : (
            <>
              <Search className="h-4 w-4" />
              {t.verifyAuthBtn}
            </>
          )}
        </button>
      </form>

      {result && (() => {
        const verStatus =
          result.verification_status || (result.verified ? "VALID" : "INVALID");
        const isRevoked =
          Boolean(result.is_revoked) ||
          result.record?.record_action === "REVOKED" ||
          result.record?.status === "REVOKED" ||
          result.latest_version_action === "REVOKED";

        const bannerTone = isRevoked
          ? "border-rose-300 bg-rose-50/70"
          : verStatus === "VALID"
          ? "border-teal-300 bg-teal-50/60"
          : verStatus === "UNABLE_TO_VERIFY"
          ? "border-amber-300 bg-amber-50/70"
          : "border-rose-300 bg-rose-50/60";

        const titleText = isRevoked
          ? t.revokedRecordTitle
          : verStatus === "VALID"
          ? t.docVerifiedTitle
          : verStatus === "UNABLE_TO_VERIFY"
          ? t.unableToVerifyTitle
          : t.verifyFailedTitle;

        const badgeStatus = isRevoked
          ? t.revokedBadge
          : verStatus === "VALID"
          ? t.cryptoValidBadge
          : verStatus === "UNABLE_TO_VERIFY"
          ? t.unableToVerifyBadge
          : t.invalidNotFoundBadge;

        const badgeVariant: "teal" | "amber" | "red" = isRevoked
          ? "red"
          : verStatus === "VALID"
          ? "teal"
          : verStatus === "UNABLE_TO_VERIFY"
          ? "amber"
          : "red";

        return (
        <div className={`mt-8 space-y-6 ${certQr ? "no-print" : ""}`}>
          <div className={`rounded-2xl border p-6 shadow-sm ${bannerTone}`}>
            <div className="flex items-start gap-4">
              {!isRevoked && verStatus === "VALID" ? (
                <ShieldCheck className="h-9 w-9 shrink-0 text-teal-600" />
              ) : (
                <ShieldAlert
                  className={`h-9 w-9 shrink-0 ${
                    verStatus === "UNABLE_TO_VERIFY" && !isRevoked
                      ? "text-amber-600"
                      : "text-rose-600"
                  }`}
                />
              )}
              <div className="flex-1">
                <div className="flex flex-wrap items-center gap-3">
                  <h2 className="text-lg font-bold text-[#0A2540]">
                    {titleText}
                  </h2>
                  <StatusBadge status={badgeStatus} variant={badgeVariant} />
                </div>
                <p className="mt-1 text-sm text-slate-700">{result.reason}</p>

                {result.superseded_by && (
                  <div className="mt-3 rounded-xl border border-amber-300 bg-amber-50 px-3.5 py-2.5 text-xs text-amber-900">
                    <strong>{t.versionNoticeLabel}</strong>{" "}
                    <span className="font-semibold">{result.latest_version_action}</span>{" "}
                    (
                    <a
                      href={`/verify?record=${encodeURIComponent(result.superseded_by)}`}
                      className="font-mono font-bold underline"
                    >
                      {result.superseded_by}
                    </a>
                    ).
                  </div>
                )}

                <div className="mt-3 rounded-xl border border-slate-200 bg-white/80 px-3.5 py-2 text-xs text-slate-600">
                  <strong>{t.scopeOfVerificationLabel}</strong> {result.integrity_disclaimer}
                </div>

                <div className="mt-4 grid gap-3 sm:grid-cols-3">
                  {[
                    { label: t.checkSigHash, ok: result.signature_valid },
                    { label: t.checkMerkle, ok: result.merkle_inclusion_valid },
                    { label: t.checkChain, ok: result.chain_link_valid },
                  ].map((check) => (
                    <div
                      key={check.label}
                      className="flex items-center gap-2 rounded-xl bg-white px-3.5 py-2.5 text-xs font-semibold shadow-xs"
                    >
                      <CheckCircle2
                        className={`h-4 w-4 ${check.ok ? "text-teal-600" : "text-rose-500"}`}
                      />
                      <span>{check.label}</span>
                    </div>
                  ))}
                </div>

                {result.witness_checkpoint_seq != null && (
                  <div className="mt-3 flex flex-wrap gap-4 rounded-xl border border-teal-200 bg-white/90 px-3.5 py-2 text-xs text-[#0A2540]">
                    <span>
                      <strong>{t.witnessedCheckpointLabel}:</strong>{" "}
                      <span className="font-mono font-bold">CP#{result.witness_checkpoint_seq}</span>
                    </span>
                    {result.witness_tree_size != null && (
                      <span>
                        <strong>{t.witnessTreeSizeLabel}:</strong>{" "}
                        <span className="font-mono font-bold">{result.witness_tree_size}</span>
                      </span>
                    )}
                    {result.witness_accepted_at && (
                      <span>
                        <strong>{t.witnessAcceptedAtLabel}:</strong>{" "}
                        <span className="font-mono">
                          {new Date(result.witness_accepted_at).toLocaleString()}
                        </span>
                      </span>
                    )}
                  </div>
                )}
              </div>
            </div>
          </div>

          {result.record && (
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
                <div>
                  <span className="font-mono text-xs font-semibold text-teal-600">
                    {result.record.record_number} ({t.logIndexLabel} #{result.record.log_index})
                  </span>
                  <h3 className="text-lg font-bold text-[#0A2540]">{result.record.title}</h3>
                </div>
                {result.record.record_action === "REVOKED" || result.record.status === "REVOKED" ? (
                  <StatusBadge status={t.revokedBadge} variant="red" />
                ) : (
                  <StatusBadge status={result.record.category} variant="navy" />
                )}
              </div>

              <div className="no-print flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => handleDownloadProofBundle(result.record!.record_number)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-slate-50 px-3 py-1.5 text-xs font-semibold text-[#0A2540] hover:bg-slate-100"
                >
                  <Download className="h-3.5 w-3.5 text-teal-600" />
                  {t.downloadBundleBtn}
                </button>
                <button
                  type="button"
                  onClick={() => handleLoadCurrentBundleToOffline(result.record!.record_number)}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-teal-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-teal-500"
                >
                  <WifiOff className="h-3.5 w-3.5" />
                  {t.offlineVerifyBtn}
                </button>
                {!isRevoked && verStatus === "VALID" && (
                  <button
                    type="button"
                    disabled={certLoading}
                    onClick={() => handleGenerateCertificate(result.record!.record_number)}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-[#0A2540] px-3 py-1.5 text-xs font-semibold text-white hover:bg-[#103559] disabled:opacity-60"
                  >
                    <Award className="h-3.5 w-3.5 text-teal-300" />
                    {certLoading ? t.generatingCertMsg : t.generateCertBtn}
                  </button>
                )}
              </div>

              <div className="grid gap-4 text-sm sm:grid-cols-2">
                <div>
                  <span className="text-xs font-semibold text-slate-500">{t.deptLabel}</span>
                  <p className="font-medium text-[#0A2540]">{result.record.department}</p>
                </div>
                <div>
                  <span className="text-xs font-semibold text-slate-500">{t.issuedByLabel}</span>
                  <p className="font-medium text-[#0A2540]">{result.record.issued_by}</p>
                </div>
                {result.record.recipient_name ? (
                  <div>
                    <span className="text-xs font-semibold text-slate-500">{t.recipientLabel}</span>
                    <p className="font-medium text-[#0A2540]">{result.record.recipient_name}</p>
                  </div>
                ) : result.record.recipient_redacted ? (
                  <div>
                    <span className="text-xs font-semibold text-slate-500">{t.recipientProtectedLabel}</span>
                    <p className="font-medium text-slate-600 italic">
                      {t.recipientRedactedNote}
                    </p>
                  </div>
                ) : null}
                <div>
                  <span className="text-xs font-semibold text-slate-500">{t.anchoredAtLabel}</span>
                  <p className="font-medium text-[#0A2540]">
                    {new Date(result.record.created_at).toLocaleString()}
                  </p>
                </div>
                <div>
                  <span className="text-xs font-semibold text-slate-500">Claimed Issue Date</span>
                  <p className="font-medium text-[#0A2540]">
                    {result.record.claimed_issue_date || "Not specified (date verification not performed)"}
                  </p>
                  {result.date_verification_status && result.date_verification_status !== "NOT_PERFORMED" && (
                    <span
                      className={`mt-1 inline-block rounded px-2 py-0.5 text-[11px] font-semibold ${
                        result.date_verification_status === "SUSPICIOUS_BACKDATING_REVIEW_REQUIRED"
                          ? "bg-amber-100 text-amber-900"
                          : result.date_verification_status === "CHECKPOINT_VALIDATION_FAILED"
                            ? "bg-red-100 text-red-900"
                            : "bg-teal-100 text-teal-800"
                      }`}
                    >
                      {result.date_verification_status}
                      {typeof result.date_discrepancy_days === "number"
                        ? ` (${result.date_discrepancy_days}d, ${result.date_timestamp_source || "log"})`
                        : ""}
                    </span>
                  )}
                </div>
              </div>

              <div>
                <span className="text-xs font-semibold text-slate-500">{t.summaryLabel}</span>
                <p className="mt-1 text-sm leading-relaxed text-slate-700">
                  {result.record.summary}
                </p>
              </div>

              <div className="flex flex-wrap gap-2 pt-2">
                <HashPill label="Document SHA-256" value={result.record.document_hash} />
                <HashPill label="Current Merkle Root" value={result.current_merkle_root} />
                <HashPill label="Ed25519 Public Key" value={result.record.public_key_hex} />
              </div>

              <MerkleTreeExplorer
                documentHash={result.record.document_hash}
                merkleProof={result.merkle_proof}
                expectedRoot={result.current_merkle_root}
                leafIndex={result.record.log_index}
                title={t.merkleInclusionTitle}
              />
            </div>
          )}
        </div>
        );
      })()}
      {result?.record && certQr && (
        <VerifiedCertificate
          verifyResult={result}
          qrData={certQr}
          auditSummary={certAudit}
          verifiedAt={certTimestamp}
          onClose={() => setCertQr(null)}
        />
      )}
      </>
      )}

      {/* Bilingual Plain-Language Cryptographic Guide */}
      <section className="no-print mt-12 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex items-center gap-2 text-sm font-bold text-[#0A2540]">
          <BookOpen className="h-4 w-4 text-teal-600" />
          {t.cryptoGuideTitle}
        </div>
        <div className="mt-4 grid gap-4 sm:grid-cols-2">
          {[
            [t.guideHashQ, t.guideHashA],
            [t.guideSigQ, t.guideSigA],
            [t.guideMerkleQ, t.guideMerkleA],
            [t.guideWitnessQ, t.guideWitnessA],
            [t.guideOfflineQ, t.guideOfflineA],
            [t.guideFreshnessQ, t.guideFreshnessA],
            [t.guideValidMeansQ, t.guideValidMeansA],
            [t.guideValidNotMeansQ, t.guideValidNotMeansA],
          ].map(([q, a]) => (
            <div key={q} className="rounded-xl border border-slate-100 bg-slate-50 p-4 space-y-1">
              <h3 className="text-xs font-bold text-[#0A2540]">{q}</h3>
              <p className="text-xs leading-relaxed text-slate-600">{a}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}

export default function VerifyPage() {
  return (
    <Suspense
      fallback={
        <div className="mx-auto max-w-5xl px-4 py-16 text-center text-sm text-slate-500">
          Loading verification portal...
        </div>
      }
    >
      <VerifyContent />
    </Suspense>
  );
}
