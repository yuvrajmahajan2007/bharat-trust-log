"use client";

import { GitBranch, KeyRound, Lock, QrCode, ShieldCheck } from "lucide-react";
import { useLanguage } from "@/lib/i18n";

export default function AboutPage() {
  const { t } = useLanguage();

  return (
    <div className="mx-auto max-w-5xl px-4 py-12 sm:px-6 lg:px-8 animate-fade-in-up">
      <div className="border-b border-slate-200 pb-6">
        <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-teal-600">
          <ShieldCheck className="h-4 w-4" />
          {t.aboutBadge}
        </div>
        <h1 className="mt-1 text-3xl font-bold text-[#0A2540]">
          {t.aboutTitle}
        </h1>
        <p className="mt-2 text-base text-slate-600">
          {t.aboutSub}
        </p>
      </div>

      <div className="mt-6 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900">
        <strong>{t.aboutDisclaimerLabel}</strong> {t.aboutDisclaimerBody}
      </div>

      <div className="mt-6 space-y-6 text-sm leading-relaxed text-slate-700">
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="text-lg font-bold text-[#0A2540]">{t.aboutWhyTitle}</h2>
          <p className="mt-2">{t.aboutWhyBody}</p>
        </div>

        <div className="grid gap-5 sm:grid-cols-2">
          {[
            {
              icon: Lock,
              title: t.aboutPillar1Title,
              text: t.aboutPillar1Text,
            },
            {
              icon: GitBranch,
              title: t.aboutPillar2Title,
              text: t.aboutPillar2Text,
            },
            {
              icon: KeyRound,
              title: t.aboutPillar3Title,
              text: t.aboutPillar3Text,
            },
            {
              icon: QrCode,
              title: t.aboutPillar4Title,
              text: t.aboutPillar4Text,
            },
          ].map((item) => (
            <div
              key={item.title}
              className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
            >
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-teal-50 text-teal-600">
                <item.icon className="h-5 w-5" />
              </div>
              <h3 className="mt-3 text-base font-bold text-[#0A2540]">{item.title}</h3>
              <p className="mt-1.5 text-sm text-slate-600">{item.text}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
