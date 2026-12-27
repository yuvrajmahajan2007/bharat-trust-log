"use client";

import Link from "next/link";
import { ShieldCheck } from "lucide-react";
import { useLanguage } from "@/lib/i18n";

export function Footer() {
  const { t } = useLanguage();
  return (
    <footer className="mt-auto border-t border-slate-200 bg-[#0A2540] text-slate-300">
      <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
        <div className="grid gap-8 md:grid-cols-3">
          <div>
            <div className="flex items-center gap-2.5 text-white">
              <ShieldCheck className="h-5 w-5 text-teal-400" />
              <span className="font-bold tracking-wider">BHARAT TRUST LOG</span>
            </div>
            <p className="mt-3 text-sm leading-relaxed text-slate-400">
              {t.footerDesc}
            </p>
          </div>

          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-teal-400">
              {t.footerPortalsTitle}
            </h3>
            <ul className="mt-3 space-y-2 text-sm">
              <li>
                <Link href="/department" className="hover:text-white transition">
                  {t.footerPortalDept}
                </Link>
              </li>
              <li>
                <Link href="/verify" className="hover:text-white transition">
                  {t.footerPortalVerify}
                </Link>
              </li>
              <li>
                <Link href="/auditor" className="hover:text-white transition">
                  {t.footerPortalAuditor}
                </Link>
              </li>
              <li>
                <Link href="/history" className="hover:text-white transition">
                  {t.footerPortalHistory}
                </Link>
              </li>
            </ul>
          </div>

          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-teal-400">
              {t.footerGuaranteesTitle}
            </h3>
            <div className="mt-3 flex flex-wrap gap-2">
              {["SHA-256", "Ed25519", "Merkle Tree", "QR Verifiable", "PostgreSQL"].map(
                (badge) => (
                  <span
                    key={badge}
                    className="rounded-md bg-white/10 px-2.5 py-1 font-mono text-xs text-teal-200"
                  >
                    {badge}
                  </span>
                )
              )}
            </div>
          </div>
        </div>

        <div className="mt-8 border-t border-white/10 pt-6 text-xs text-slate-400 flex flex-col sm:flex-row justify-between gap-2">
          <span>{t.footerCopyright}</span>
          <span>{t.footerTagline}</span>
        </div>
      </div>
    </footer>
  );
}
