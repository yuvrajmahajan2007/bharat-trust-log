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
    <header className="sticky top-0 z-50 border-b border-white/10 bg-[#071B30]/95 text-white backdrop-blur-md shadow-sm">
      <div className="border-b border-amber-300/15 bg-[#04111F] px-3 py-1 text-center text-[10px] font-medium leading-tight tracking-wide text-amber-200/95 sm:text-[11px]">
        <span className="line-clamp-2 sm:line-clamp-1">{t.prototypeBanner}</span>
      </div>

      <div className="mx-auto flex max-w-7xl items-center justify-between gap-2 px-4 py-2.5 sm:px-6 lg:px-8">
        <Link href="/" className="flex min-w-0 shrink items-center gap-2.5 group">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-teal-500/15 ring-1 ring-teal-400/40 transition group-hover:bg-teal-500/25">
            <ShieldCheck className="h-5 w-5 text-teal-400" />
          </div>
          <div className="min-w-0">
            <div className="truncate text-sm font-bold tracking-wider text-white sm:text-[15px]">
              BHARAT TRUST LOG
            </div>
            <div className="hidden truncate text-[10px] font-medium tracking-wide text-teal-300/90 sm:block">
              {t.brandSub}
            </div>
          </div>
        </Link>

        <nav
          aria-label="Primary navigation"
          className="hidden items-center gap-0.5 rounded-full border border-white/10 bg-white/[0.06] p-1 lg:flex"
        >
          {navLinks.map((item) => {
            const isActive = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`whitespace-nowrap rounded-full px-3.5 py-1.5 text-xs font-semibold transition-all ${
                  isActive
                    ? "bg-teal-500 text-white shadow-sm shadow-teal-500/30"
                    : "text-slate-200 hover:bg-white/10 hover:text-white"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="flex shrink-0 items-center gap-2">
          {/* Language Switcher */}
          <div
            role="group"
            aria-label="Language selector"
            className="inline-flex items-center rounded-full border border-white/15 bg-white/5 p-0.5 text-[11px] font-semibold"
          >
            <Globe className="ml-1.5 mr-0.5 hidden h-3.5 w-3.5 text-teal-300 sm:block" />
            <button
              type="button"
              aria-pressed={lang === "en"}
              aria-label="Switch to English"
              onClick={() => setLang("en")}
              className={`rounded-full px-2 py-1 transition ${
                lang === "en" ? "bg-teal-500 text-white" : "text-slate-300 hover:text-white"
              }`}
            >
              EN
            </button>
            <button
              type="button"
              aria-pressed={lang === "hi"}
              aria-label="Switch to Hindi"
              onClick={() => setLang("hi")}
              className={`rounded-full px-2 py-1 transition ${
                lang === "hi" ? "bg-teal-500 text-white" : "text-slate-300 hover:text-white"
              }`}
            >
              हिन्दी
            </button>
          </div>

          {user ? (
            <div className="hidden items-center gap-2 rounded-full border border-white/15 bg-white/10 px-3 py-1 text-xs sm:flex">
              <span className="font-mono text-teal-300">{user.username}</span>
              <button
                type="button"
                onClick={logout}
                className="text-slate-200 underline hover:text-white"
              >
                Sign Out
              </button>
            </div>
          ) : (
            <Link
              href="/login"
              className="hidden whitespace-nowrap items-center rounded-full border border-teal-400/40 bg-teal-500/15 px-3 py-1.5 text-xs font-semibold text-teal-200 transition hover:bg-teal-500/25 sm:inline-flex"
            >
              {t.loginBtn}
            </Link>
          )}

          <div
            title={
              apiStatus === "online"
                ? t.nodeOnline
                : apiStatus === "offline"
                ? t.nodeOffline
                : t.nodeConnecting
            }
            className="hidden items-center gap-1.5 rounded-full border border-white/10 bg-white/[0.06] px-2.5 py-1 text-[11px] font-medium xl:flex"
          >
            <span
              className={`h-2 w-2 rounded-full ${
                apiStatus === "online"
                  ? "bg-teal-400 shadow-[0_0_6px_rgba(45,212,191,0.75)]"
                  : apiStatus === "offline"
                  ? "bg-rose-400"
                  : "bg-amber-300"
              }`}
            />
            <span className="whitespace-nowrap text-slate-200">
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
            aria-expanded={mobileOpen}
            className="rounded-lg p-1.5 text-slate-200 hover:bg-white/10 lg:hidden"
            aria-label="Toggle navigation menu"
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </div>

      {mobileOpen && (
        <div className="border-t border-white/10 bg-[#051525] px-4 py-3 lg:hidden">
          <div className="flex flex-col gap-1">
            {navLinks.map((item) => {
              const isActive = pathname === item.href;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={() => setMobileOpen(false)}
                  className={`rounded-xl px-3.5 py-2.5 text-sm font-medium transition ${
                    isActive
                      ? "bg-teal-500/20 text-teal-300 ring-1 ring-teal-400/30"
                      : "text-slate-200 hover:bg-white/10"
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
            <div className="mt-2 flex items-center justify-between border-t border-white/10 pt-3">
              <div className="flex items-center gap-2 text-xs text-slate-300">
                <span
                  className={`h-2 w-2 rounded-full ${
                    apiStatus === "online"
                      ? "bg-teal-400"
                      : apiStatus === "offline"
                      ? "bg-rose-400"
                      : "bg-amber-300"
                  }`}
                />
                {apiStatus === "online"
                  ? t.nodeOnline
                  : apiStatus === "offline"
                  ? t.nodeOffline
                  : t.nodeConnecting}
              </div>
              {user ? (
                <button
                  type="button"
                  onClick={() => {
                    logout();
                    setMobileOpen(false);
                  }}
                  className="text-xs font-semibold text-teal-300 underline"
                >
                  Sign Out ({user.username})
                </button>
              ) : (
                <Link
                  href="/login"
                  onClick={() => setMobileOpen(false)}
                  className="rounded-lg border border-teal-400/40 bg-teal-500/15 px-3 py-1.5 text-xs font-semibold text-teal-200"
                >
                  {t.loginBtn}
                </Link>
              )}
            </div>
          </div>
        </div>
      )}
    </header>
  );
}
