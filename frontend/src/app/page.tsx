"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import {
  ArrowRight,
  Building2,
  CheckCircle2,
  GitBranch,
  KeyRound,
  Lock,
  QrCode,
  Search,
  ShieldCheck,
} from "lucide-react";
import { api, AuditSummary, GovernmentRecord } from "@/lib/api";
import { HashPill } from "@/components/HashPill";
import { SkeletonBlock } from "@/components/Skeleton";
import { StatusBadge } from "@/components/StatusBadge";
import { useLanguage } from "@/lib/i18n";

export default function HomePage() {
  const router = useRouter();
  const { t } = useLanguage();
  const [query, setQuery] = useState("");
  const [summary, setSummary] = useState<AuditSummary | null>(null);
  const [summaryStatus, setSummaryStatus] = useState<"loading" | "ready" | "error">("loading");
  const [recentRecords, setRecentRecords] = useState<GovernmentRecord[]>([]);

  useEffect(() => {
    let active = true;
    api
      .getAuditSummary()
      .then((data) => {
        if (!active) return;
        setSummary(data);
        setSummaryStatus("ready");
      })
      .catch(() => {
        if (!active) return;
        setSummary(null);
        setSummaryStatus("error");
      });
    api
      .listRecords()
      .then((recs) => {
        if (active) setRecentRecords(recs.slice(0, 4));
      })
      .catch(() => {
        if (active) setRecentRecords([]);
      });
    return () => {
      active = false;
    };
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
    <div>
      {/* Sovereign Hero Section */}
      <section className="sovereign-hero overflow-hidden text-white">
        <div className="relative z-10 mx-auto max-w-7xl px-4 pb-20 pt-14 sm:px-6 lg:px-8 lg:pb-24 lg:pt-20">
          <div className="grid items-center gap-10 lg:grid-cols-12 lg:gap-12">
            <div className="lg:col-span-7 min-w-0">
              <div className="inline-flex items-center gap-2 rounded-full border border-teal-400/35 bg-teal-500/12 px-3.5 py-1 text-[11px] font-semibold uppercase tracking-wider text-teal-300">
                <ShieldCheck className="h-3.5 w-3.5 shrink-0" />
                {t.heroBadge}
              </div>

              <h1 className="mt-5 text-3xl font-extrabold tracking-tight sm:text-5xl lg:text-[52px] lg:leading-[1.08]">
                BHARAT TRUST LOG
              </h1>
              <p className="mt-3 text-base font-medium text-teal-300 sm:text-xl">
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
                <div className="relative flex-1 min-w-0">
                  <Search
                    aria-hidden="true"
                    className="pointer-events-none absolute left-3.5 top-1/2 z-10 h-4 w-4 -translate-y-1/2 text-teal-300"
                  />
                  <input
                    type="text"
                    value={query}
                    onChange={(e) => setQuery(e.target.value)}
                    placeholder={t.verifyPlaceholder}
                    className="w-full rounded-xl border border-white/20 bg-[#071C30]/80 py-3.5 pl-10 pr-4 text-sm text-white placeholder-slate-400 shadow-inner focus:border-teal-400 focus:outline-none focus:ring-2 focus:ring-teal-400/40"
                  />
                </div>
                <button
                  type="submit"
                  className="inline-flex shrink-0 items-center justify-center gap-2 rounded-xl bg-teal-500 px-6 py-3.5 text-sm font-semibold text-white shadow-lg shadow-teal-900/40 transition hover:bg-teal-400 focus:outline-none focus:ring-2 focus:ring-teal-300"
                >
                  {t.verifyBtn}
                  <ArrowRight className="h-4 w-4" />
                </button>
              </form>

              <div className="mt-6 flex flex-wrap gap-3">
                <Link
                  href="/department"
                  className="inline-flex items-center gap-2 rounded-xl border border-white/15 bg-white/[0.06] px-4 py-2 text-xs font-semibold text-white transition hover:bg-white/15"
                >
                  <Building2 className="h-4 w-4 text-teal-300" />
                  {t.deptIssuanceLink}
                </Link>
                <Link
                  href="/auditor"
                  className="inline-flex items-center gap-2 rounded-xl border border-white/15 bg-white/[0.06] px-4 py-2 text-xs font-semibold text-white transition hover:bg-white/15"
                >
                  <GitBranch className="h-4 w-4 text-teal-300" />
                  {t.auditorConsoleLink}
                </Link>
              </div>
            </div>

            {/* Live Ledger Telemetry Card */}
            <div className="lg:col-span-5 min-w-0">
              <div className="rounded-2xl border border-white/15 bg-white/[0.07] p-6 backdrop-blur-md shadow-2xl shadow-black/25">
                <div className="flex items-center justify-between gap-2 border-b border-white/10 pb-4">
                  <span className="font-mono text-[11px] font-semibold uppercase tracking-widest text-teal-300">
                    {t.liveTelemetryTitle}
                  </span>
                  {summaryStatus === "loading" ? (
                    <SkeletonBlock dark className="h-5 w-20 rounded-full" />
                  ) : summaryStatus === "ready" && summary ? (
                    <span className="inline-flex shrink-0 items-center gap-1.5 rounded-full bg-teal-500/20 px-2.5 py-0.5 text-[11px] font-semibold text-teal-200 ring-1 ring-teal-400/30">
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      {summary.integrity_status || "ACTIVE"}
                    </span>
                  ) : (
                    <span className="inline-flex shrink-0 items-center rounded-full bg-white/10 px-2.5 py-0.5 text-[11px] font-semibold text-slate-300 ring-1 ring-white/20">
                      UNAVAILABLE
                    </span>
                  )}
                </div>

                <div className="mt-5 grid grid-cols-2 gap-3.5">
                  <div className="rounded-xl border border-white/10 bg-[#051525]/70 p-4">
                    <div className="text-[11px] font-medium text-slate-300">{t.anchoredRecordsLabel}</div>
                    <div className="mt-1.5 text-2xl font-bold tabular-nums text-white">
                      {summaryStatus === "loading" ? (
                        <SkeletonBlock dark className="h-7 w-12" />
                      ) : summaryStatus === "ready" && summary ? (
                        summary.total_records
                      ) : (
                        "—"
                      )}
                    </div>
                  </div>
                  <div className="rounded-xl border border-white/10 bg-[#051525]/70 p-4">
                    <div className="text-[11px] font-medium text-slate-300">{t.departmentsLabel}</div>
                    <div className="mt-1.5 text-2xl font-bold tabular-nums text-white">
                      {summaryStatus === "loading" ? (
                        <SkeletonBlock dark className="h-7 w-10" />
                      ) : summaryStatus === "ready" && summary ? (
                        summary.total_departments
                      ) : (
                        "—"
                      )}
                    </div>
                  </div>
                </div>

                <div className="mt-3.5 rounded-xl border border-white/10 bg-[#051525]/70 p-4">
                  <div className="text-[11px] font-medium text-slate-300">{t.currentMerkleRootLabel}</div>
                  <div className="mt-1.5 break-all font-mono text-[11px] leading-relaxed text-teal-300">
                    {summaryStatus === "loading" ? (
                      <SkeletonBlock dark className="h-8 w-full" />
                    ) : summaryStatus === "ready" && summary?.current_merkle_root ? (
                      summary.current_merkle_root
                    ) : (
                      <span className="text-slate-400">UNAVAILABLE</span>
                    )}
                  </div>
                </div>

                <div className="mt-3.5 rounded-xl border border-white/10 bg-[#051525]/70 p-4">
                  <div className="text-[11px] font-medium text-slate-300">{t.latestAnchoredRecordLabel}</div>
                  <div className="mt-1.5 font-mono text-sm font-semibold text-white">
                    {summaryStatus === "loading" ? (
                      <SkeletonBlock dark className="h-5 w-36" />
                    ) : summaryStatus === "ready" && summary?.latest_record_number ? (
                      summary.latest_record_number
                    ) : (
                      <span className="text-slate-400">—</span>
                    )}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Overlapping Elevated Workspace Sheet */}
      <div className="relative z-20 -mt-8 rounded-t-[2rem] bg-[#F4F7FA] shadow-[0_-8px_30px_rgba(6,24,44,0.16)]">
        {/* Architecture Pillars */}
        <section className="mx-auto max-w-7xl px-4 pb-12 pt-14 sm:px-6 lg:px-8">
          <div className="text-center">
            <div className="font-mono text-[11px] font-semibold uppercase tracking-widest text-teal-700">
              CRYPTOGRAPHIC FOUNDATION
            </div>
            <h2 className="mt-1.5 text-2xl font-bold tracking-tight text-[#0A2540] sm:text-3xl">
              {t.fourLayerTitle}
            </h2>
            <p className="mt-2 text-sm text-slate-600">{t.fourLayerSub}</p>
          </div>

          <div className="mt-9 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {[
              { icon: Lock, title: t.pillarShaTitle, desc: t.pillarShaDesc },
              { icon: GitBranch, title: t.pillarMerkleTitle, desc: t.pillarMerkleDesc },
              { icon: KeyRound, title: t.pillarEd25519Title, desc: t.pillarEd25519Desc },
              { icon: QrCode, title: t.pillarQrTitle, desc: t.pillarQrDesc },
            ].map((item) => (
              <div
                key={item.title}
                className="sovereign-card rounded-2xl p-6 transition hover:-translate-y-0.5 hover:border-teal-300/80"
              >
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-teal-50 text-teal-700 ring-1 ring-teal-600/15">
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
          <div className="flex items-end justify-between gap-4 border-b border-slate-200/80 pb-4">
            <div>
              <div className="font-mono text-[11px] font-semibold uppercase tracking-widest text-teal-700">
                APPEND-ONLY LEDGER
              </div>
              <h2 className="mt-1 text-xl font-bold text-[#0A2540]">{t.recentTitle}</h2>
              <p className="text-sm text-slate-600">{t.recentSub}</p>
            </div>
            <Link
              href="/history"
              className="inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-teal-700 shadow-xs transition hover:border-teal-300 hover:bg-teal-50"
            >
              {t.viewAll} <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>

          <div className="mt-6 grid gap-4 md:grid-cols-2">
            {recentRecords.length === 0 ? (
              <div className="col-span-full rounded-2xl border border-dashed border-slate-300 bg-white p-8 text-center text-sm text-slate-500">
                {t.emptyLedgerPrefix}{" "}
                <Link href="/department" className="font-semibold text-teal-700 underline">
                  {t.emptyLedgerDeptLink}
                </Link>{" "}
                {t.emptyLedgerSuffix}
              </div>
            ) : (
              recentRecords.map((rec) => (
                <div
                  key={rec.id}
                  className="sovereign-card flex flex-col justify-between rounded-2xl p-5 transition hover:border-teal-300"
                >
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <span className="whitespace-nowrap font-mono text-xs font-semibold text-teal-700">
                        {rec.record_number}
                      </span>
                      <h3 className="mt-1 text-base font-bold text-[#0A2540]">{rec.title}</h3>
                    </div>
                    <StatusBadge status={rec.status} />
                  </div>
                  <p className="mt-2 text-xs text-slate-500">
                    {rec.department} • {rec.category}
                  </p>
                  <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3">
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
    </div>
  );
}
