"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Building2, CheckCircle2, FilePlus2, Lock, Loader2, QrCode } from "lucide-react";
import { api, GovernmentRecord, RecordQrJson } from "@/lib/api";
import { HashPill } from "@/components/HashPill";
import { SkeletonBlock } from "@/components/Skeleton";
import { StatusBadge } from "@/components/StatusBadge";
import { useLanguage } from "@/lib/i18n";
import { useAuth } from "@/lib/auth";

const DEPARTMENTS = [
  "Ministry of Road Transport & Highways",
  "Ministry of Finance",
  "Ministry of Health & Family Welfare",
  "Ministry of Electronics & IT",
  "Ministry of Education",
  "State Revenue & Land Records",
];

const CATEGORIES = [
  "Certificate",
  "Land Record",
  "Licence",
  "RTI Reply",
  "Public Procurement",
  "Public Grant",
  "Gazette Notification",
  "Sanction Order",
];

export default function DepartmentDashboardPage() {
  const { t } = useLanguage();
  const { user, loading: authLoading } = useAuth();
  const [title, setTitle] = useState("");
  const [department, setDepartment] = useState(DEPARTMENTS[0]);

  useEffect(() => {
    if (user?.department) {
      setDepartment(user.department);
    }
  }, [user]);
  const [category, setCategory] = useState(CATEGORIES[0]);
  const [issuedBy, setIssuedBy] = useState("");
  const [recipientName, setRecipientName] = useState("");
  const [summary, setSummary] = useState("");
  const [referenceCode, setReferenceCode] = useState("");
  const [recordAction, setRecordAction] = useState<"ISSUED" | "AMENDED" | "REVOKED">("ISSUED");
  const [parentRecordNumber, setParentRecordNumber] = useState("");
  const [claimedIssueDate, setClaimedIssueDate] = useState("");

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [createdRecord, setCreatedRecord] = useState<GovernmentRecord | null>(null);
  const [qrData, setQrData] = useState<RecordQrJson | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      const record = await api.createRecord({
        title,
        department,
        category,
        issued_by: issuedBy,
        recipient_name: recipientName || undefined,
        summary,
        metadata: referenceCode ? { reference_code: referenceCode } : {},
        record_action: recordAction,
        parent_record_number:
          recordAction !== "ISSUED" && parentRecordNumber.trim()
            ? parentRecordNumber.trim()
            : undefined,
        claimed_issue_date: claimedIssueDate || undefined,
      });
      setCreatedRecord(record);
      const qr = await api.getRecordQr(record.record_number, record.holder_token || undefined);
      setQrData(qr);
      setTitle("");
      setIssuedBy("");
      setRecipientName("");
      setSummary("");
      setReferenceCode("");
      setParentRecordNumber("");
      setClaimedIssueDate("");
      setRecordAction("ISSUED");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to anchor record");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8 animate-fade-in-up">
      <div className="flex flex-col gap-2 border-b border-slate-200 pb-6 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-teal-600">
            <Building2 className="h-4 w-4" />
            {t.deptPortalBadge}
          </div>
          <h1 className="mt-1 text-2xl font-bold text-[#0A2540] sm:text-3xl">
            {t.deptTitle}
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            {t.deptSub}
          </p>
        </div>
        <Link
          href="/history"
          className="inline-flex items-center justify-center rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-[#0A2540] hover:bg-slate-50 transition"
        >
          {t.viewIssuedLedgerBtn}
        </Link>
      </div>

      <div className="mt-8 grid gap-8 lg:grid-cols-12">
        {authLoading ? (
          <div className="sovereign-card lg:col-span-7 rounded-2xl p-6 space-y-5" aria-busy="true" aria-label="Checking authentication status">
            <div className="flex items-center gap-2 border-b border-slate-100 pb-3">
              <SkeletonBlock className="h-5 w-5 rounded" />
              <SkeletonBlock className="h-5 w-56" />
            </div>
            <SkeletonBlock className="h-10 w-full rounded-xl" />
            <div className="grid gap-4 sm:grid-cols-2">
              <SkeletonBlock className="h-10 w-full rounded-xl" />
              <SkeletonBlock className="h-10 w-full rounded-xl" />
            </div>
            <SkeletonBlock className="h-24 w-full rounded-xl" />
            <SkeletonBlock className="h-11 w-48 rounded-xl" />
          </div>
        ) : !user || user.role !== "ISSUING_OFFICER" ? (
          <div className="lg:col-span-7 rounded-2xl border border-amber-200 bg-amber-50 p-6 text-sm text-amber-950 space-y-3">
            <div className="flex items-center gap-2 font-bold">
              <Lock className="h-5 w-5 text-amber-700" />
              {t.officerAuthReqTitle}
            </div>
            <p className="text-xs leading-relaxed">
              {user
                ? `${t.signedInAsLabel} ${user.username} (${user.role}). ${t.deptLoginRequired}`
                : t.officerAuthAnonMsg}
            </p>
            <Link
              href="/login"
              className="inline-flex items-center rounded-xl bg-[#0A2540] px-4 py-2 text-xs font-semibold text-white hover:bg-[#103559]"
            >
              {t.deptGoLogin}
            </Link>
          </div>
        ) : (
        <form
          onSubmit={handleSubmit}
          className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-7 space-y-5"
        >
          <div className="flex items-center gap-2 border-b border-slate-100 pb-3">
            <FilePlus2 className="h-5 w-5 text-teal-600" />
            <h2 className="text-lg font-bold text-[#0A2540]">{t.issueHeading}</h2>
          </div>

          {error && (
            <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
              {error}
            </div>
          )}

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wide text-slate-600">
              {t.recordTitleLabel}
            </label>
            <input
              type="text"
              required
              minLength={3}
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder={t.recordTitlePlaceholder}
              className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-teal-500 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
            />
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wide text-slate-600">
                {t.deptMinistryLabel}
              </label>
              <select
                value={department}
                onChange={(e) => setDepartment(e.target.value)}
                className="mt-1.5 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm focus:border-teal-500 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
              >
                {DEPARTMENTS.map((d) => (
                  <option key={d} value={d}>
                    {d}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wide text-slate-600">
                {t.recordCategoryLabel}
              </label>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="mt-1.5 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm focus:border-teal-500 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
              >
                {CATEGORIES.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wide text-slate-600">
                {t.issuingOfficerLabel}
              </label>
              <input
                type="text"
                required
                minLength={2}
                value={issuedBy}
                onChange={(e) => setIssuedBy(e.target.value)}
                placeholder={t.issuingOfficerPlaceholder}
                className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-teal-500 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wide text-slate-600">
                {t.recipientBeneficiaryLabel}
              </label>
              <input
                type="text"
                value={recipientName}
                onChange={(e) => setRecipientName(e.target.value)}
                placeholder={t.recipientPlaceholder}
                className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-teal-500 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wide text-slate-600">
              {t.recordActionLabel}
            </label>
            <div className="mt-1.5 grid gap-4 sm:grid-cols-2">
              <select
                value={recordAction}
                onChange={(e) =>
                  setRecordAction(e.target.value as "ISSUED" | "AMENDED" | "REVOKED")
                }
                className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm focus:border-teal-500 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
              >
                <option value="ISSUED">{t.actionIssuedOpt}</option>
                <option value="AMENDED">{t.actionAmendedOpt}</option>
                <option value="REVOKED">{t.actionRevokedOpt}</option>
              </select>

              {recordAction !== "ISSUED" && (
                <input
                  type="text"
                  required
                  value={parentRecordNumber}
                  onChange={(e) => setParentRecordNumber(e.target.value)}
                  placeholder={t.parentRecordPlaceholder}
                  className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 font-mono text-sm focus:border-teal-500 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
                />
              )}
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wide text-slate-600">
              {t.deptRefCodeLabel}
            </label>
            <input
              type="text"
              value={referenceCode}
              onChange={(e) => setReferenceCode(e.target.value)}
              placeholder={t.deptRefCodePlaceholder}
              className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm font-mono focus:border-teal-500 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wide text-slate-600">
              Claimed Issue Date (Optional — Backdating Check)
            </label>
            <input
              type="date"
              value={claimedIssueDate}
              onChange={(e) => setClaimedIssueDate(e.target.value)}
              className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm font-mono focus:border-teal-500 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wide text-slate-600">
              {t.officialSummaryLabel}
            </label>
            <textarea
              required
              minLength={5}
              rows={4}
              value={summary}
              onChange={(e) => setSummary(e.target.value)}
              placeholder={t.officialSummaryPlaceholder}
              className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-teal-500 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
            />
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-[#0A2540] px-5 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-[#103559] disabled:opacity-60"
          >
            {submitting ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                {t.anchoringBtnMsg}
              </>
            ) : (
              <>
                <CheckCircle2 className="h-4 w-4 text-teal-400" />
                {t.issueBtn}
              </>
            )}
          </button>
        </form>
        )}

        {/* Issuance Receipt + QR */}
        <div className="lg:col-span-5">
          {createdRecord ? (
            <div className="rounded-2xl border border-teal-200 bg-white p-6 shadow-sm space-y-5">
              <div className="flex items-center justify-between border-b border-slate-100 pb-3">
                <div>
                  <span className="font-mono text-xs font-bold text-teal-600">
                    {createdRecord.record_number}
                  </span>
                  <h3 className="text-lg font-bold text-[#0A2540]">
                    {t.cryptoReceiptTitle}
                  </h3>
                </div>
                <StatusBadge status={t.anchoredBadge} variant="teal" />
              </div>

              <div className="space-y-2.5 text-sm">
                <div>
                  <span className="text-xs font-semibold text-slate-500">{t.titleFieldLabel}</span>
                  <p className="font-semibold text-[#0A2540]">{createdRecord.title}</p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <HashPill label="SHA-256" value={createdRecord.document_hash} />
                  <HashPill label="Merkle Root" value={createdRecord.merkle_root_at_issue} />
                  <HashPill label="Ed25519 Sig" value={createdRecord.signature_hex} />
                </div>
              </div>

              {qrData && (
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 text-center">
                  <div className="flex items-center justify-center gap-1.5 text-xs font-semibold text-[#0A2540]">
                    <QrCode className="h-4 w-4 text-teal-600" />
                    {t.citizenQrTitle}
                  </div>
                  <img
                    src={qrData.qr_data_uri}
                    alt={`QR Code for ${createdRecord.record_number}`}
                    className="mx-auto mt-3 h-40 w-40 rounded-lg border border-slate-200 bg-white p-2"
                  />
                  <Link
                    href={
                      createdRecord.holder_token
                        ? `/verify?record=${encodeURIComponent(createdRecord.record_number)}&token=${encodeURIComponent(createdRecord.holder_token)}`
                        : `/verify?record=${encodeURIComponent(createdRecord.record_number)}`
                    }
                    className="mt-3 inline-block text-xs font-semibold text-teal-600 hover:underline"
                  >
                    {t.openVerifyPageLink}
                  </Link>
                </div>
              )}
            </div>
          ) : (
            <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-8 text-center">
              <QrCode className="mx-auto h-10 w-10 text-slate-300" />
              <h3 className="mt-3 text-base font-bold text-[#0A2540]">
                {t.cryptoReceiptPlaceholderTitle}
              </h3>
              <p className="mt-1.5 text-sm text-slate-500">
                {t.cryptoReceiptPlaceholderDesc}
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
