"use client";

import { Printer, ShieldCheck, X } from "lucide-react";
import { AuditSummary, RecordQrJson, VerifyResponse } from "@/lib/api";
import { useLanguage } from "@/lib/i18n";

interface Props {
  verifyResult: VerifyResponse;
  qrData: RecordQrJson;
  auditSummary: AuditSummary | null;
  verifiedAt: string;
  onClose: () => void;
}

export function VerifiedCertificate({
  verifyResult,
  qrData,
  auditSummary,
  verifiedAt,
  onClose,
}: Props) {
  const { t } = useLanguage();
  if (!verifyResult.verified || !verifyResult.record) {
    return null;
  }

  const rec = verifyResult.record;
  const authCp = auditSummary?.latest_authority_checkpoint ?? null;
  const witCp = auditSummary?.latest_witnessed_checkpoint ?? null;
  const coversRecord = Boolean(authCp && authCp.tree_size > rec.log_index);
  const witnessOk = Boolean(auditSummary?.witness_receipt_verified && witCp);

  return (
    <div className="mt-8 rounded-2xl border-2 border-[#0A2540] bg-white p-8 shadow-md print:mt-0 print:rounded-none print:border print:p-6 print:shadow-none">
      <div className="no-print mb-4 flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 pb-4">
        <span className="text-xs font-bold uppercase tracking-wider text-teal-700">
          {t.certPreviewLabel}
        </span>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => window.print()}
            className="inline-flex items-center gap-1.5 rounded-xl bg-[#0A2540] px-4 py-2 text-xs font-semibold text-white hover:bg-[#103559]"
          >
            <Printer className="h-3.5 w-3.5" />
            {t.certPrintBtn}
          </button>
          <button
            type="button"
            onClick={onClose}
            className="inline-flex items-center gap-1 rounded-xl border border-slate-300 px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <X className="h-3.5 w-3.5" />
            {t.certCloseBtn}
          </button>
        </div>
      </div>

      {/* Certificate Header */}
      <div className="flex flex-wrap items-start justify-between gap-4 border-b-2 border-[#0A2540] pb-4">
        <div>
          <div className="text-xs font-bold uppercase tracking-widest text-teal-700">
            {t.certHeaderSub}
          </div>
          <h2 className="mt-1 text-2xl font-extrabold text-[#0A2540]">
            {t.certTitle}
          </h2>
          <p className="mt-0.5 text-xs text-slate-600">
            {t.certExtractSub}
          </p>
        </div>
        {(() => {
          const isRevoked =
            Boolean(verifyResult.is_revoked) ||
            rec.record_action === "REVOKED" ||
            rec.status === "REVOKED" ||
            verifyResult.latest_version_action === "REVOKED";
          const st = verifyResult.verification_status || (verifyResult.verified ? "VALID" : "INVALID");
          if (isRevoked) {
            return (
              <div className="inline-flex items-center gap-1.5 rounded-full border border-rose-600 bg-rose-50 px-3.5 py-1.5 text-xs font-bold text-rose-800">
                <ShieldCheck className="h-4 w-4 text-rose-700" />
                {t.certRevokedBadge}
              </div>
            );
          }
          if (st === "UNABLE_TO_VERIFY") {
            return (
              <div className="inline-flex items-center gap-1.5 rounded-full border border-amber-600 bg-amber-50 px-3.5 py-1.5 text-xs font-bold text-amber-900">
                <ShieldCheck className="h-4 w-4 text-amber-700" />
                {t.certUnableBadge}
              </div>
            );
          }
          if (st === "INVALID") {
            return (
              <div className="inline-flex items-center gap-1.5 rounded-full border border-rose-600 bg-rose-50 px-3.5 py-1.5 text-xs font-bold text-rose-800">
                <ShieldCheck className="h-4 w-4 text-rose-700" />
                {t.certInvalidBadge}
              </div>
            );
          }
          return (
            <div className="inline-flex items-center gap-1.5 rounded-full border border-teal-600 bg-teal-50 px-3.5 py-1.5 text-xs font-bold text-teal-800">
              <ShieldCheck className="h-4 w-4 text-teal-700" />
              {t.certVerifiedBadge}
            </div>
          );
        })()}
      </div>

      {verifyResult.superseded_by && (
        <div className="mt-4 rounded-xl border border-amber-400 bg-amber-50 px-4 py-2.5 text-xs text-amber-900">
          <strong>{t.certSupersededLabel}</strong> {verifyResult.latest_version_action} (
          {verifyResult.superseded_by}).
        </div>
      )}

      {(!coversRecord || !witnessOk) && (
        <div className="mt-4 rounded-xl border border-amber-300 bg-amber-50 px-4 py-2.5 text-xs text-amber-900">
          <strong>{t.certFreshnessLabel}</strong>{" "}
          {!coversRecord
            ? t.certFreshnessMissingCp
            : t.certFreshnessWitnessUnverified}
        </div>
      )}

      {/* Record & Cryptographic Details + QR */}
      <div className="mt-6 grid gap-6 sm:grid-cols-3">
        <div className="sm:col-span-2 space-y-3 text-xs">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <span className="font-semibold text-slate-500">{t.certRecordIdLabel}</span>
              <p className="font-mono font-bold text-[#0A2540]">{rec.record_number}</p>
            </div>
            <div>
              <span className="font-semibold text-slate-500">{t.certDocTypeLabel}</span>
              <p className="font-semibold text-[#0A2540]">
                {rec.category} • v{rec.version} ({rec.record_action})
              </p>
            </div>
            <div>
              <span className="font-semibold text-slate-500">{t.certIssuingDeptLabel}</span>
              <p className="font-semibold text-[#0A2540]">{rec.department}</p>
            </div>
            <div>
              <span className="font-semibold text-slate-500">{t.certVerifiedAtLabel}</span>
              <p className="font-mono text-[#0A2540]">{verifiedAt}</p>
            </div>
          </div>

          <div className="pt-2 space-y-2">
            <div>
              <span className="font-semibold text-slate-500">{t.certSha256Label}</span>
              <p className="mt-0.5 break-all rounded bg-slate-50 px-2.5 py-1.5 font-mono text-[11px] text-[#0A2540]">
                {rec.document_hash}
              </p>
            </div>
            <div className="grid grid-cols-2 gap-2 pt-1">
              <div className="rounded-lg border border-slate-200 px-3 py-2">
                <span className="text-[11px] text-slate-500">{t.certEd25519Label}</span>
                <p className="font-bold text-teal-700">
                  {verifyResult.signature_valid ? "VALID" : "INVALID"}
                </p>
              </div>
              <div className="rounded-lg border border-slate-200 px-3 py-2">
                <span className="text-[11px] text-slate-500">{t.certMerkleLabel}</span>
                <p className="font-bold text-teal-700">
                  {verifyResult.merkle_inclusion_valid ? "VALID" : "INVALID"}
                </p>
              </div>
              <div className="rounded-lg border border-slate-200 px-3 py-2">
                <span className="text-[11px] text-slate-500">{t.certCheckpointLabel}</span>
                <p className="font-mono font-bold text-[#0A2540]">
                  {authCp ? `CP#${authCp.checkpoint_seq} (size=${authCp.tree_size})` : "None"}
                </p>
              </div>
              <div className="rounded-lg border border-slate-200 px-3 py-2">
                <span className="text-[11px] text-slate-500">{t.certWitnessLabel}</span>
                <p className="font-bold text-teal-700">
                  {witnessOk ? "VERIFIED" : "UNVERIFIED / OFFLINE"}
                </p>
              </div>
            </div>
          </div>
        </div>

        <div className="flex flex-col items-center justify-center rounded-xl border border-slate-200 bg-slate-50 p-4 text-center">
          <img
            src={qrData.qr_data_uri}
            alt={`QR verification code for ${rec.record_number}`}
            className="h-36 w-36 rounded-lg border border-slate-200 bg-white p-1.5"
          />
          <p className="mt-2 text-[11px] font-semibold text-[#0A2540]">
            {t.certScanQrLabel}
          </p>
          <p className="mt-0.5 break-all font-mono text-[10px] text-slate-500">
            {qrData.verification_url}
          </p>
        </div>
      </div>

      {/* Required Legal & Factual Disclaimer */}
      <div className="mt-6 border-t border-slate-200 pt-4 text-[11px] leading-relaxed text-slate-600">
        <strong>{t.certDisclaimerLabel}</strong> {t.certDisclaimerBody}
      </div>
    </div>
  );
}
