"use client";

import Link from "next/link";
import {
  ArrowRight,
  Building2,
  GitBranch,
  KeyRound,
  Lock,
  QrCode,
  ShieldCheck,
  UserCheck,
} from "lucide-react";
import { useLanguage } from "@/lib/i18n";

export default function AboutPage() {
  const { t } = useLanguage();

  const flowSteps = [
    {
      step: "01",
      icon: Building2,
      title: "Authority",
      subtitle: "Salted SHA-256 + Ed25519 signing",
    },
    {
      step: "02",
      icon: GitBranch,
      title: "Append-Only Log",
      subtitle: "RFC 9162 Merkle tree + checkpoints",
    },
    {
      step: "03",
      icon: KeyRound,
      title: "Independent Witness",
      subtitle: "Co-signs root & rejects forks (409)",
    },
    {
      step: "04",
      icon: UserCheck,
      title: "Citizen Verifier",
      subtitle: "Online API or WebCrypto offline",
    },
  ];

  return (
    <div className="mx-auto max-w-5xl px-4 py-12 sm:px-6 lg:px-8">
      <div className="border-b border-slate-200 pb-6">
        <div className="inline-flex items-center gap-2 font-mono text-[11px] font-semibold uppercase tracking-widest text-teal-700">
          <ShieldCheck className="h-4 w-4" />
          {t.aboutBadge}
        </div>
        <h1 className="mt-1.5 text-3xl font-bold tracking-tight text-[#0A2540]">
          {t.aboutTitle}
        </h1>
        <p className="mt-2 text-base text-slate-600">{t.aboutSub}</p>
      </div>

      <div className="mt-6 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-xs leading-relaxed text-amber-950">
        <strong>{t.aboutDisclaimerLabel}</strong> {t.aboutDisclaimerBody}
      </div>

      {/* Authority -> Log -> Witness -> Citizen Architecture Flow */}
      <div className="sovereign-card mt-6 rounded-2xl p-6">
        <div className="font-mono text-[11px] font-semibold uppercase tracking-widest text-teal-700">
          TRUST ARCHITECTURE FLOW
        </div>
        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {flowSteps.map((s, idx) => (
            <div key={s.step} className="relative flex items-center gap-2">
              <div className="sovereign-well flex-1 rounded-xl p-4 h-full">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-[10px] font-bold text-teal-700">
                    STAGE {s.step}
                  </span>
                  <s.icon className="h-4 w-4 text-teal-600" />
                </div>
                <div className="mt-2 text-sm font-bold text-[#0A2540]">{s.title}</div>
                <div className="mt-1 text-xs text-slate-600">{s.subtitle}</div>
              </div>
              {idx < flowSteps.length - 1 && (
                <ArrowRight
                  aria-hidden="true"
                  className="hidden h-4 w-4 shrink-0 text-teal-500 lg:block"
                />
              )}
            </div>
          ))}
        </div>
      </div>

      <div className="mt-6 space-y-6 text-sm leading-relaxed text-slate-700">
        <div className="sovereign-card rounded-2xl p-6">
          <h2 className="text-lg font-bold text-[#0A2540]">{t.aboutWhyTitle}</h2>
          <p className="mt-2">{t.aboutWhyBody}</p>
        </div>

        <div className="grid gap-5 sm:grid-cols-2">
          {[
            { icon: Lock, title: t.aboutPillar1Title, text: t.aboutPillar1Text },
            { icon: GitBranch, title: t.aboutPillar2Title, text: t.aboutPillar2Text },
            { icon: KeyRound, title: t.aboutPillar3Title, text: t.aboutPillar3Text },
            { icon: QrCode, title: t.aboutPillar4Title, text: t.aboutPillar4Text },
          ].map((item) => (
            <div key={item.title} className="sovereign-card rounded-2xl p-6">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-teal-50 text-teal-700 ring-1 ring-teal-600/15">
                <item.icon className="h-5 w-5" />
              </div>
              <h3 className="mt-3 text-base font-bold text-[#0A2540]">{item.title}</h3>
              <p className="mt-1.5 text-sm text-slate-600">{item.text}</p>
            </div>
          ))}
        </div>

        <div className="flex flex-wrap gap-3 pt-2">
          <Link
            href="/verify"
            className="inline-flex items-center gap-2 rounded-xl bg-teal-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-teal-500"
          >
            Verify a Record <ArrowRight className="h-4 w-4" />
          </Link>
          <Link
            href="/auditor"
            className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-5 py-2.5 text-sm font-semibold text-[#0A2540] transition hover:bg-slate-50"
          >
            Open Auditor Console <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </div>
    </div>
  );
}
