
"use client";

import Link from "next/link";
import { useState } from "react";
<<<<<<< HEAD
import { useRouter } from "next/navigation";

import { login, loginWithDemoAccount, type DemoRole } from "@/lib/api";

const roleDashboard: Record<DemoRole, string> = {
  student: "/dashboard/student",
  teacher: "/dashboard/teacher",
  alumni: "/dashboard/alumni",
};
=======
import { ThemeToggle } from "../../components/ThemeProvider";
import FeatureScene from "../../components/FeatureScene";
>>>>>>> origin/main

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");
  const [loadingAction, setLoadingAction] = useState<"credentials" | DemoRole | null>(null);

  async function handleSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setMessage("");
    setLoadingAction("credentials");
    try {
      await login(email, password);
      router.replace("/dashboard/ai");
    } catch (error) {
      setMessage(
        error instanceof Error
          ? error.message
          : "Unable to sign in. Please try again.",
      );
    } finally {
      setLoadingAction(null);
    }
  }

  async function handleDemoLogin(role: DemoRole) {
    setMessage("");
    setLoadingAction(role);
    try {
      await loginWithDemoAccount(role);
      router.replace(roleDashboard[role]);
    } catch (error) {
      setMessage(error instanceof Error ? error.message : `Unable to sign in as ${role}.`);
    } finally {
      setLoadingAction(null);
    }
  }

  return (
    <main className="page-enter flex min-h-screen items-center justify-center bg-[#052f2c] px-5 py-12 text-white">
      <div className="w-full max-w-md">
        <div className="flex items-center justify-between"><Link href="/" className="text-xl font-bold">
          <span className="text-emerald-400">T2S</span> Platform
        </Link><ThemeToggle /></div>

        <div className="mt-8 rounded-2xl border border-white/10 bg-white/[0.04] p-8 shadow-2xl">
          <p className="text-sm font-medium text-emerald-300">WELCOME BACK</p>
          <h1 className="mt-2 text-3xl font-bold">Log in to T2S</h1>
          <p className="mt-3 text-sm text-gray-400">
            Continue your journey from talent to skill.
          </p>
          <FeatureScene scene="student" className="auth-feature-scene mt-6" />

          <form onSubmit={handleSubmit} className="mt-8 space-y-5">
            <div>
              <label htmlFor="email" className="mb-2 block text-sm text-gray-300">
                Email address
              </label>
              <input
                id="email"
                type="email"
                autoComplete="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@university.edu"
                className="w-full rounded-xl border border-white/10 bg-[#073b36] px-4 py-3 outline-none focus:border-emerald-400"
              />
            </div>

            <div>
              <label htmlFor="password" className="mb-2 block text-sm text-gray-300">
                Password
              </label>
              <input
                id="password"
                type="password"
                autoComplete="current-password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter your password"
                className="w-full rounded-xl border border-white/10 bg-[#073b36] px-4 py-3 outline-none focus:border-emerald-400"
              />
            </div>

            <button
              type="submit"
<<<<<<< HEAD
              disabled={loadingAction !== null}
              className="w-full rounded-xl bg-violet-500 px-4 py-3 font-semibold transition hover:bg-violet-400 disabled:cursor-not-allowed disabled:opacity-50"
=======
              className="w-full rounded-xl bg-emerald-500 px-4 py-3 font-semibold transition hover:bg-emerald-400"
>>>>>>> origin/main
            >
              {loadingAction === "credentials" ? "Signing in..." : "Log in"}
            </button>

            {message && (
<<<<<<< HEAD
              <p role="alert" className="text-sm text-rose-300">
=======
              <p role="status" className="text-sm text-teal-300">
>>>>>>> origin/main
                {message}
              </p>
            )}
          </form>

          {process.env.NODE_ENV === "development" && (
            <section aria-labelledby="demo-login-heading" className="mt-6 border-t border-white/10 pt-5">
              <h2 id="demo-login-heading" className="text-sm font-semibold text-gray-300">Development demo accounts</h2>
              <p className="mt-1 text-xs leading-5 text-gray-500">Demo passwords stay on the server and are never included in the production frontend.</p>
              <div className="mt-4 grid gap-2 sm:grid-cols-3">
                {([
                  ["student", "Login as Student"],
                  ["teacher", "Login as Teacher"],
                  ["alumni", "Login as Alumni"],
                ] as const).map(([role, label]) => (
                  <button
                    key={role}
                    type="button"
                    disabled={loadingAction !== null}
                    onClick={() => void handleDemoLogin(role)}
                    className="rounded-xl border border-white/10 bg-[#0c1120] px-3 py-3 text-xs font-medium text-gray-200 transition hover:border-violet-400/50 hover:text-white disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    {loadingAction === role ? "Signing in…" : label}
                  </button>
                ))}
              </div>
            </section>
          )}

          <p className="mt-6 text-center text-sm text-gray-400">
            New to T2S?{" "}
            <Link
              href="/register"
              className="font-semibold text-emerald-300 hover:text-emerald-200"
            >
              Create an account
            </Link>
          </p>
        </div>

        <p className="mt-6 text-center text-xs text-gray-500">
          AI-powered learning, built around you.
        </p>
      </div>
    </main>
  );
}
