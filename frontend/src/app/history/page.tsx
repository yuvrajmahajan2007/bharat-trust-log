"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { History, QrCode, Search, X } from "lucide-react";
import { api, GovernmentRecord, RecordQrJson } from "@/lib/api";
import { HashPill } from "@/components/HashPill";
import { StatusBadge } from "@/components/StatusBadge";
import { useLanguage } from "@/lib/i18n";

export default function RecordHistoryPage() {
  const { t } = useLanguage();
  const [records, setRecords] = useState<GovernmentRecord[]>([]);
  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [qrModal, setQrModal] = useState<RecordQrJson | null>(null);

  const fetchRecords = useCallback(async (q?: string, cat?: string) => {
    setLoading(true);
    try {
      const data = await api.listRecords({
        search: q || undefined,
        category: cat || undefined,
      });
      setRecords(data);
    } catch {
      setRecords([]);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchRecords();
  }, [fetchRecords]);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    fetchRecords(search.trim(), categoryFilter);
  };

  const openQr = async (recordNumber: string) => {
    try {
      const qr = await api.getRecordQr(recordNumber);
      setQrModal(qr);
    } catch {
      // ignore
    }
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8 animate-fade-in-up">
      <div className="flex flex-col gap-4 border-b border-slate-200 pb-6 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-teal-600">
            <History className="h-4 w-4" />
            {t.historyBadge}
          </div>
          <h1 className="mt-1 text-2xl font-bold text-[#0A2540] sm:text-3xl">
            {t.historyTitle}
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            {t.historySub}
          </p>
        </div>

        <form onSubmit={handleSearch} className="flex flex-wrap gap-2">
          <select
            value={categoryFilter}
            onChange={(e) => {
              const val = e.target.value;
              setCategoryFilter(val);
              fetchRecords(search.trim(), val);
            }}
            className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
          >
            <option value="">{t.allCategories}</option>
            <option value="Certificate">{t.catCertificate}</option>
            <option value="Land Record">{t.catLandRecord}</option>
            <option value="Licence">{t.catLicence}</option>
            <option value="RTI Reply">{t.catRtiReply}</option>
            <option value="Public Procurement">{t.catProcurement}</option>
            <option value="Public Grant">{t.catGrant}</option>
          </select>
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder={t.searchPlaceholder}
              className="w-56 rounded-xl border border-slate-300 bg-white py-2 pl-9 pr-3 text-sm focus:border-teal-500 focus:outline-none"
            />
          </div>
          <button
            type="submit"
            className="rounded-xl bg-[#0A2540] px-4 py-2 text-sm font-semibold text-white hover:bg-[#103559] transition"
          >
            {t.searchBtn}
          </button>
        </form>
      </div>

      <div className="mt-8 space-y-4">
        {loading ? (
          <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center text-sm text-slate-500">
            {t.loadingLogMsg}
          </div>
        ) : records.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center text-sm text-slate-500">
            {t.noRecordsFound}
          </div>
        ) : (
          records.map((rec) => (
            <div
              key={rec.id}
              className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:border-teal-300"
            >
              <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-xs font-bold text-teal-700">
                      #{rec.log_index} • {rec.record_number} (v{rec.version})
                    </span>
                    <StatusBadge status={rec.category} variant="navy" />
                    <StatusBadge
                      status={rec.record_action}
                      variant={
                        rec.record_action === "REVOKED"
                          ? "red"
                          : rec.record_action === "AMENDED"
                          ? "amber"
                          : "teal"
                      }
                    />
                    {rec.parent_record_number && (
                      <Link
                        href={`/verify?record=${encodeURIComponent(rec.parent_record_number)}`}
                        className="font-mono text-[11px] font-semibold text-slate-500 underline hover:text-teal-600"
                      >
                        {t.parentLabel} {rec.parent_record_number}
                      </Link>
                    )}
                  </div>
                  <h2 className="mt-1.5 text-lg font-bold text-[#0A2540]">{rec.title}</h2>
                  <p className="mt-1 text-xs text-slate-500">
                    {rec.department} • {t.issuedByPrefix} {rec.issued_by} •{" "}
                    {new Date(rec.created_at).toLocaleString()}
                  </p>
                </div>

                <div className="flex items-center gap-2 shrink-0">
                  <button
                    type="button"
                    onClick={() => openQr(rec.record_number)}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-[#0A2540] hover:bg-slate-50"
                  >
                    <QrCode className="h-3.5 w-3.5 text-teal-600" />
                    {t.qrCodeBtn}
                  </button>
                  <Link
                    href={`/verify?record=${encodeURIComponent(rec.record_number)}`}
                    className="rounded-lg bg-teal-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-teal-500"
                  >
                    {t.verifyLinkBtn}
                  </Link>
                </div>
              </div>

              <p className="mt-3 text-sm text-slate-700">{rec.summary}</p>

              <div className="mt-4 flex flex-wrap gap-2">
                <HashPill label="SHA-256" value={rec.document_hash} />
                <HashPill label="Prev Hash" value={rec.previous_hash} />
                <HashPill label="Merkle Root" value={rec.merkle_root_at_issue} />
              </div>
            </div>
          ))
        )}
      </div>

      {qrModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="w-full max-w-sm rounded-2xl bg-white p-6 shadow-2xl">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <span className="font-mono text-sm font-bold text-[#0A2540]">
                {qrModal.record_number}
              </span>
              <button
                type="button"
                onClick={() => setQrModal(null)}
                className="rounded-lg p-1 text-slate-400 hover:bg-slate-100"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <img
              src={qrModal.qr_data_uri}
              alt={qrModal.record_number}
              className="mx-auto mt-4 h-48 w-48 rounded-xl border border-slate-200 p-2"
            />
            <p className="mt-3 text-center text-xs text-slate-500 break-all">
              {qrModal.verification_url}
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
