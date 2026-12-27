"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { Globe, Menu, ShieldCheck, X } from "lucide-react";
import { api } from "@/lib/api";
import { useLanguage } from "@/lib/i18n";
import { useAuth } from "@/lib/auth";

export function Navbar() {
  const pathname = usePathname();
  const { lang, setLang, t } = useLanguage();
  const { user, logout } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [apiStatus, setApiStatus] = useState<"checking" | "online" | "offline">("checking");

  const navLinks = [
    { href: "/", label: t.navHome },
    { href: "/department", label: t.navDepartment },
    { href: "/verify", label: t.navVerify },
    { href: "/auditor", label: t.navAuditor },
    { href: "/history", label: t.navHistory },
    { href: "/about", label: t.navAbout },
  ];

  useEffect(() => {
    let active = true;
    api
      .health()
      .then((res) => {
        if (active) setApiStatus(res.status === "healthy" ? "online" : "offline");
      })
      .catch(() => {
        if (active) setApiStatus("offline");
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <header className="sticky top-0 z-50 border-b border-slate-200/80 bg-[#0A2540] text-white shadow-sm">
      <div className="bg-[#06182C] border-b border-white/10 px-4 py-1.5 text-center text-[11px] font-medium text-amber-200">
        {t.prototypeBanner}
      </div>

      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6 lg:px-8">
        <Link href="/" className="flex items-center gap-3 group">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-teal-500/15 ring-1 ring-teal-400/40 transition group-hover:bg-teal-500/25">
            <ShieldCheck className="h-6 w-6 text-teal-400" />
          </div>
          <div>
            <div className="text-sm font-bold tracking-wider text-white sm:text-base">
              BHARAT TRUST LOG
            </div>
            <div className="text-[11px] font-medium tracking-wide text-teal-300/90">
              {t.brandSub}
            </div>
          </div>
        </Link>

        <nav className="hidden items-center gap-1 lg:flex">
          {navLinks.map((item) => {
            const isActive = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`rounded-lg px-3 py-2 text-sm font-medium transition-all ${
                  isActive
                    ? "bg-teal-500/20 text-teal-300 ring-1 ring-teal-400/40"
                    : "text-slate-200 hover:bg-white/10 hover:text-white"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="flex items-center gap-2.5">
          {/* Language Switcher */}
          <div
            role="group"
            aria-label="Language selector"
            className="inline-flex items-center rounded-lg border border-white/20 bg-white/5 p-0.5 text-xs font-semibold"
          >
            <Globe className="ml-1.5 mr-1 h-3.5 w-3.5 text-teal-300" />
            <button
              type="button"
              aria-pressed={lang === "en"}
              aria-label="Switch to English"
              onClick={() => setLang("en")}
              className={`rounded-md px-2 py-1 transition ${
                lang === "en" ? "bg-teal-500 text-white" : "text-slate-300 hover:text-white"
              }`}
            >
              EN
            </button>
            <button
              type="button"
              onClick={() => setLang("hi")}
              className={`rounded-md px-2 py-1 transition ${
                lang === "hi" ? "bg-teal-500 text-white" : "text-slate-300 hover:text-white"
              }`}
            >
              हिन्दी
            </button>
          </div>

          {user ? (
            <div className="hidden sm:flex items-center gap-2 rounded-lg border border-white/20 bg-white/10 px-2.5 py-1 text-xs">
              <span className="font-mono text-teal-300">{user.username}</span>
              <button
                type="button"
                onClick={logout}
                className="text-slate-200 hover:text-white underline"
              >
                Sign Out
              </button>
            </div>
          ) : (
            <Link
              href="/login"
              className="hidden sm:inline-flex items-center rounded-lg border border-teal-400/40 bg-teal-500/20 px-3 py-1.5 text-xs font-semibold text-teal-200 hover:bg-teal-500/30 transition"
            >
              {t.loginBtn}
            </Link>
          )}

          <div className="hidden items-center gap-2 rounded-full bg-white/10 px-3 py-1 text-xs font-medium sm:flex">
            <span
              className={`h-2 w-2 rounded-full ${
                apiStatus === "online"
                  ? "bg-teal-400"
                  : apiStatus === "offline"
                  ? "bg-rose-400"
                  : "bg-amber-300"
              }`}
            />
            <span className="text-slate-200">
              {apiStatus === "online"
                ? t.nodeOnline
                : apiStatus === "offline"
                ? t.nodeOffline
                : t.nodeConnecting}
            </span>
          </div>

          <button
            type="button"
            onClick={() => setMobileOpen((prev) => !prev)}
            className="rounded-lg p-2 text-slate-200 hover:bg-white/10 lg:hidden"
            aria-label="Toggle navigation menu"
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </div>

      {mobileOpen && (
        <div className="border-t border-white/10 bg-[#06182C] px-4 py-3 lg:hidden">
          <div className="flex flex-col gap-1">
            {navLinks.map((item) => {
              const isActive = pathname === item.href;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={() => setMobileOpen(false)}
                  className={`rounded-lg px-3 py-2 text-sm font-medium ${
                    isActive
                      ? "bg-teal-500/20 text-teal-300"
                      : "text-slate-200 hover:bg-white/10"
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
          </div>
        </div>
      )}
    </header>
  );
}
