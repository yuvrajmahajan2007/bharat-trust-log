"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Eye, EyeOff, KeyRound, Loader2, ShieldCheck } from "lucide-react";
import { useAuth } from "@/lib/auth";
import { useLanguage } from "@/lib/i18n";

export default function LoginPage() {
  const router = useRouter();
  const { t } = useLanguage();
  const { user, login, logout } = useAuth();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const u = await login(username, password);
      if (u.role === "ISSUING_OFFICER") router.push("/department");
      else router.push("/auditor");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mx-auto max-w-lg px-4 py-12 sm:px-6 sm:py-16">
      <div className="sovereign-card rounded-2xl p-7 sm:p-8 space-y-6">
        <div className="flex items-start gap-3.5 border-b border-slate-100 pb-5">
          <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-teal-50 text-teal-700 ring-1 ring-teal-600/15">
            <KeyRound className="h-5 w-5" />
          </div>
          <div className="min-w-0">
            <div className="font-mono text-[10px] font-semibold uppercase tracking-widest text-teal-700">
              ROLE-BASED ACCESS
            </div>
            <h1 className="mt-0.5 text-xl font-bold tracking-tight text-[#0A2540]">
              {t.loginTitle}
            </h1>
            <p className="mt-1 text-xs leading-relaxed text-slate-500">
              {t.loginSub}
            </p>
          </div>
        </div>

        {user ? (
          <div className="space-y-4 text-sm">
            <div className="rounded-xl border border-teal-200 bg-teal-50/80 p-4 text-teal-950">
              <div className="flex items-center gap-2 font-bold">
                <ShieldCheck className="h-4 w-4 text-teal-700" />
                {t.signedInAsLabel} {user.username}
              </div>
              <div className="mt-1 text-xs text-teal-900">
                {t.roleLabel} <span className="font-mono font-semibold">{user.role}</span> •{" "}
                {t.departmentLabel} {user.department}
              </div>
            </div>
            <button
              type="button"
              onClick={logout}
              className="w-full rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-[#0A2540] transition hover:bg-slate-50"
            >
              {t.logoutBtn}
            </button>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-4">
            {error && (
              <div
                role="alert"
                className="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs font-medium text-rose-800"
              >
                {error}
              </div>
            )}

            <div>
              <label
                htmlFor="login-username"
                className="block text-[11px] font-semibold uppercase tracking-wider text-slate-600"
              >
                {t.usernameLabel}
              </label>
              <input
                id="login-username"
                type="text"
                autoComplete="username"
                required
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder={t.usernamePlaceholder}
                className="mt-1.5 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-[#0A2540] focus:border-teal-500 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
              />
            </div>

            <div>
              <label
                htmlFor="login-password"
                className="block text-[11px] font-semibold uppercase tracking-wider text-slate-600"
              >
                {t.passwordLabel}
              </label>
              <div className="relative mt-1.5">
                <input
                  id="login-password"
                  type={showPassword ? "text" : "password"}
                  autoComplete="current-password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 bg-white py-2.5 pl-3.5 pr-10 text-sm text-[#0A2540] focus:border-teal-500 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((prev) => !prev)}
                  aria-label={showPassword ? "Hide password" : "Show password"}
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded-md p-1 text-slate-400 transition hover:bg-slate-100 hover:text-slate-700"
                >
                  {showPassword ? (
                    <EyeOff className="h-4 w-4" />
                  ) : (
                    <Eye className="h-4 w-4" />
                  )}
                </button>
              </div>
            </div>

            <button
              type="submit"
              disabled={loading || !username.trim() || !password}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-[#0A2540] px-4 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-[#103559] disabled:cursor-not-allowed disabled:bg-slate-400"
            >
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : t.signInBtn}
            </button>

            <div className="sovereign-well rounded-xl p-3.5 text-xs text-slate-600 space-y-1.5">
              <div className="font-mono text-[10px] font-semibold uppercase tracking-wider text-slate-500">
                Synthetic Prototype Roles
              </div>
              <div className="flex flex-wrap justify-between gap-1 font-mono text-[11px]">
                <span>
                  Officer: <strong className="text-[#0A2540]">officer.revenue</strong>
                </span>
                <span>
                  Auditor: <strong className="text-[#0A2540]">auditor.demo</strong>
                </span>
              </div>
              <p className="text-[11px] text-slate-500">
                Use the synthetic demo password listed in the repository README.
              </p>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}
