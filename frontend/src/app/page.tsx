"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import {
  ArrowRight,
  Building2,
  CheckCircle2,
  FileSearch,
  GitBranch,
  KeyRound,
  Lock,
  QrCode,
  ShieldCheck,
} from "lucide-react";
import { api, AuditSummary, GovernmentRecord } from "@/lib/api";
import { HashPill } from "@/components/HashPill";
import { StatusBadge } from "@/components/StatusBadge";
import { useLanguage } from "@/lib/i18n";

export default function HomePage() {
  const router = useRouter();
  const { t } = useLanguage();
  const [query, setQuery] = useState("");
  const [summary, setSummary] = useState<AuditSummary | null>(null);
  const [recentRecords, setRecentRecords] = useState<GovernmentRecord[]>([]);

  useEffect(() => {
    api.getAuditSummary().then(setSummary).catch(() => null);
    api.listRecords().then((recs) => setRecentRecords(recs.slice(0, 4))).catch(() => null);
  }, []);

  const handleQuickVerify = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = query.trim();
    if (!trimmed) return;
    if (/^[a-fA-F0-9]{64}$/.test(trimmed)) {
      router.push(`/verify?hash=${encodeURIComponent(trimmed)}`);
    } else {
      router.push(`/verify?record=${encodeURIComponent(trimmed)}`);
    }
  };

  return (
    <div className="animate-fade-in-up">
      {/* Hero Section */}
      <section className="relative overflow-hidden bg-gradient-to-br from-[#06182C] via-[#0A2540] to-[#0F3A5E] text-white">
        <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8 lg:py-24">
          <div className="grid items-center gap-12 lg:grid-cols-12">
            <div className="lg:col-span-7">
              <div className="inline-flex items-center gap-2 rounded-full border border-teal-400/30 bg-teal-500/10 px-3.5 py-1 text-xs font-semibold tracking-wide text-teal-300">
                <ShieldCheck className="h-4 w-4" />
                {t.heroBadge}
              </div>

              <h1 className="mt-5 text-3xl font-extrabold tracking-tight sm:text-5xl lg:leading-tight">
                BHARAT TRUST LOG
              </h1>
              <p className="mt-3 text-lg font-medium text-teal-300 sm:text-xl">
                {t.heroSubtitle}
              </p>
              <p className="mt-4 max-w-2xl text-sm leading-relaxed text-slate-300 sm:text-base">
                {t.heroDesc}
              </p>

              {/* Quick Verify Search */}
              <form
                onSubmit={handleQuickVerify}
                className="mt-8 flex flex-col gap-3 sm:flex-row"
              >
                <div className="relative flex-1">
                  <FileSearch className="pointer-events-none absolute left-3.5 top-1/2 h-5 w-5 -translate-y-1/2 text-slate-400" />
                  <input
                    type="text"
                    value={query}
                    onChange={(e) => setQuery(e.target.value)}
                    placeholder={t.verifyPlaceholder}
                    className="w-full rounded-xl border border-white/20 bg-white/10 py-3.5 pl-11 pr-4 text-sm text-white placeholder-slate-300 backdrop-blur focus:border-teal-400 focus:outline-none focus:ring-2 focus:ring-teal-400/40"
                  />
                </div>
                <button
                  type="submit"
                  className="inline-flex items-center justify-center gap-2 rounded-xl bg-teal-500 px-6 py-3.5 text-sm font-semibold text-white shadow-lg shadow-teal-500/25 transition hover:bg-teal-400"
                >
                  {t.verifyBtn}
                  <ArrowRight className="h-4 w-4" />
                </button>
              </form>

              <div className="mt-6 flex flex-wrap gap-3">
                <Link
                  href="/department"
                  className="inline-flex items-center gap-2 rounded-lg border border-white/20 bg-white/5 px-4 py-2 text-xs font-semibold text-white hover:bg-white/15 transition"
                >
                  <Building2 className="h-4 w-4 text-teal-300" />
                  {t.deptIssuanceLink}
                </Link>
                <Link
                  href="/auditor"
                  className="inline-flex items-center gap-2 rounded-lg border border-white/20 bg-white/5 px-4 py-2 text-xs font-semibold text-white hover:bg-white/15 transition"
                >
                  <GitBranch className="h-4 w-4 text-teal-300" />
                  {t.auditorConsoleLink}
                </Link>
              </div>
            </div>

            {/* Live Ledger Telemetry Card */}
            <div className="lg:col-span-5">
              <div className="rounded-2xl border border-white/15 bg-white/10 p-6 backdrop-blur-md shadow-2xl">
                <div className="flex items-center justify-between border-b border-white/10 pb-4">
                  <span className="text-xs font-semibold uppercase tracking-wider text-teal-300">
                    {t.liveTelemetryTitle}
                  </span>
                  <span className="inline-flex items-center gap-1.5 rounded-full bg-teal-500/20 px-2.5 py-0.5 text-xs font-semibold text-teal-300">
                    <CheckCircle2 className="h-3.5 w-3.5" />
                    {summary?.integrity_status || "ACTIVE"}
                  </span>
                </div>

                <div className="mt-5 grid grid-cols-2 gap-4">
                  <div className="rounded-xl bg-[#06182C]/60 p-4">
                    <div className="text-xs text-slate-300">{t.anchoredRecordsLabel}</div>
                    <div className="mt-1 text-2xl font-bold text-white">
                      {summary ? summary.total_records : "—"}
                    </div>
                  </div>
                  <div className="rounded-xl bg-[#06182C]/60 p-4">
                    <div className="text-xs text-slate-300">{t.departmentsLabel}</div>
                    <div className="mt-1 text-2xl font-bold text-white">
                      {summary ? summary.total_departments : "—"}
                    </div>
                  </div>
                </div>

                <div className="mt-4 rounded-xl bg-[#06182C]/60 p-4">
                  <div className="text-xs text-slate-300">{t.currentMerkleRootLabel}</div>
                  <div className="mt-1.5 break-all font-mono text-xs text-teal-300">
                    {summary?.current_merkle_root || t.waitingBackendMsg}
                  </div>
                </div>

                <div className="mt-4 rounded-xl bg-[#06182C]/60 p-4">
                  <div className="text-xs text-slate-300">{t.latestAnchoredRecordLabel}</div>
                  <div className="mt-1 font-mono text-sm font-semibold text-white">
                    {summary?.latest_record_number || t.noRecordsYetMsg}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Architecture Pillars */}
      <section className="mx-auto max-w-7xl px-4 py-14 sm:px-6 lg:px-8">
        <div className="text-center">
          <h2 className="text-2xl font-bold tracking-tight text-[#0A2540] sm:text-3xl">
            {t.fourLayerTitle}
          </h2>
          <p className="mt-2 text-sm text-slate-600">
            {t.fourLayerSub}
          </p>
        </div>

        <div className="mt-10 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {[
            {
              icon: Lock,
              title: t.pillarShaTitle,
              desc: t.pillarShaDesc,
            },
            {
              icon: GitBranch,
              title: t.pillarMerkleTitle,
              desc: t.pillarMerkleDesc,
            },
            {
              icon: KeyRound,
              title: t.pillarEd25519Title,
              desc: t.pillarEd25519Desc,
            },
            {
              icon: QrCode,
              title: t.pillarQrTitle,
              desc: t.pillarQrDesc,
            },
          ].map((item) => (
            <div
              key={item.title}
              className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm transition hover:-translate-y-0.5 hover:shadow-md"
            >
              <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-teal-50 text-teal-600">
                <item.icon className="h-5 w-5" />
              </div>
              <h3 className="mt-4 text-base font-bold text-[#0A2540]">{item.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-600">{item.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Recent Anchored Records */}
      <section className="mx-auto max-w-7xl px-4 pb-16 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between gap-4">
          <div>
            <h2 className="text-xl font-bold text-[#0A2540]">{t.recentTitle}</h2>
            <p className="text-sm text-slate-600">
              {t.recentSub}
            </p>
          </div>
          <Link
            href="/history"
            className="inline-flex shrink-0 items-center gap-1.5 text-sm font-semibold text-teal-600 hover:text-teal-700"
          >
            {t.viewAll} <ArrowRight className="h-4 w-4" />
          </Link>
        </div>

        <div className="mt-6 grid gap-4 md:grid-cols-2">
          {recentRecords.length === 0 ? (
            <div className="col-span-2 rounded-2xl border border-dashed border-slate-300 bg-white p-8 text-center text-sm text-slate-500">
              {t.emptyLedgerPrefix}{" "}
              <Link href="/department" className="font-semibold text-teal-600 underline">
                {t.emptyLedgerDeptLink}
              </Link>{" "}
              {t.emptyLedgerSuffix}
            </div>
          ) : (
            recentRecords.map((rec) => (
              <div
                key={rec.id}
                className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:border-teal-300"
              >
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <span className="font-mono text-xs font-semibold text-teal-700">
                      {rec.record_number}
                    </span>
                    <h3 className="mt-1 text-base font-bold text-[#0A2540]">{rec.title}</h3>
                  </div>
                  <StatusBadge status={rec.status} variant="teal" />
                </div>
                <p className="mt-2 text-xs text-slate-500">
                  {rec.department} • {rec.category}
                </p>
                <div className="mt-4 flex flex-wrap items-center justify-between gap-2">
                  <HashPill label="SHA-256" value={rec.document_hash} />
                  <Link
                    href={`/verify?record=${encodeURIComponent(rec.record_number)}`}
                    className="text-xs font-semibold text-teal-600 hover:text-teal-700"
                  >
                    {t.verifyProofLink} →
                  </Link>
                </div>
              </div>
            ))
          )}
        </div>
      </section>
    </div>
  );
}
