"use client";

import Link from "next/link";
<<<<<<< HEAD
import { useState, type FormEvent } from "react";
import { ApiError, registerAccount } from "@/lib/api";

type FieldError = { field: string; message: string };

function registrationFieldErrors(error: unknown): Record<string, string> {
  if (!(error instanceof ApiError) || error.status !== 422 || !Array.isArray(error.details)) return {};
  return Object.fromEntries(
    (error.details as FieldError[])
      .filter((item) => item && typeof item.field === "string" && typeof item.message === "string")
      .map((item) => [item.field.split(".").at(-1) ?? item.field, item.message]),
  );
}

export default function RegisterPage() {
  const [email, setEmail] = useState("");
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    setBusy(true);
    setError("");
    setMessage("");
    setFieldErrors({});
    try {
      await registerAccount(email, name, password);
      setMessage("Account created. Verify your email using the link sent by T2S, then sign in.");
    } catch (reason) {
      const fields = registrationFieldErrors(reason);
      setFieldErrors(fields);
      if (reason instanceof ApiError && reason.status === 409) {
        setError("An account with this email already exists. Try signing in instead.");
      } else if (!Object.keys(fields).length) {
        setError(reason instanceof Error ? reason.message : "Registration failed. Please try again.");
      }
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-[#080b14] px-5 py-12 text-white">
      <section className="w-full max-w-md rounded-2xl border border-white/10 bg-white/[0.04] p-8">
        <Link href="/" className="font-bold text-violet-300">T2S Platform</Link>
        <h1 className="mt-6 text-3xl font-bold">Create account</h1>
        <p className="mt-2 text-sm text-gray-400">Register with the T2S authentication service.</p>
        <form onSubmit={submit} className="mt-6 space-y-4" noValidate>
          <label className="block text-sm">Full name
            <input required maxLength={120} value={name} onChange={(event) => setName(event.target.value)} aria-invalid={Boolean(fieldErrors.full_name)} aria-describedby={fieldErrors.full_name ? "register-name-error" : undefined} className="mt-2 w-full rounded-xl bg-[#0c1120] p-3" />
            {fieldErrors.full_name && <span id="register-name-error" className="mt-1 block text-rose-300">{fieldErrors.full_name}</span>}
          </label>
          <label className="block text-sm">Email
            <input required type="email" value={email} onChange={(event) => setEmail(event.target.value)} aria-invalid={Boolean(fieldErrors.email)} aria-describedby={fieldErrors.email ? "register-email-error" : undefined} className="mt-2 w-full rounded-xl bg-[#0c1120] p-3" />
            {fieldErrors.email && <span id="register-email-error" className="mt-1 block text-rose-300">{fieldErrors.email}</span>}
          </label>
          <label className="block text-sm">Password (12–128 characters)
            <input required minLength={12} maxLength={128} type="password" value={password} onChange={(event) => setPassword(event.target.value)} aria-invalid={Boolean(fieldErrors.password)} aria-describedby={fieldErrors.password ? "register-password-error" : undefined} className="mt-2 w-full rounded-xl bg-[#0c1120] p-3" />
            {fieldErrors.password && <span id="register-password-error" className="mt-1 block text-rose-300">{fieldErrors.password}</span>}
          </label>
          <button disabled={busy} className="w-full rounded-xl bg-violet-500 px-4 py-3 font-semibold disabled:opacity-50">{busy ? "Creating…" : "Create account"}</button>
        </form>
        {error && <p role="alert" className="mt-4 text-sm text-rose-300">{error}</p>}
        {message && <p role="status" className="mt-4 text-sm text-emerald-300">{message}</p>}
        <p className="mt-6 text-sm text-gray-400">Already registered? <Link href="/login" className="text-violet-300">Sign in</Link></p>
      </section>
    </main>
  );
=======
import { useState } from "react";
import { ThemeToggle } from "../../components/ThemeProvider";
import FeatureScene from "../../components/FeatureScene";

export default function RegisterPage() {
  const [message, setMessage] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (password !== confirmPassword) {
      setMessage("Your passwords do not match. Please check them and try again.");
      return;
    }
    setMessage("Your profile is ready to get started. Account creation will be available when authentication is connected.");
  }

  return <main className="page-enter flex min-h-screen items-center justify-center bg-[#052f2c] px-5 py-12 text-white"><div className="w-full max-w-md">
    <div className="flex items-center justify-between"><Link href="/" className="text-xl font-bold"><span className="text-emerald-400">T2S</span> Platform</Link><ThemeToggle /></div>
    <div className="mt-8 rounded-2xl border border-white/10 bg-white/[0.04] p-8 shadow-2xl">
      <p className="text-sm font-medium text-emerald-300">START YOUR JOURNEY</p><h1 className="mt-2 text-3xl font-bold">Create an account</h1><p className="mt-3 text-sm text-gray-400">Build skills and discover your next opportunity.</p><FeatureScene scene="profile" className="auth-feature-scene mt-6" />
      <form onSubmit={handleSubmit} className="mt-8 space-y-5">
        <label className="block text-sm text-gray-300">Full name<input required autoComplete="name" className="mt-2 w-full rounded-xl border border-white/10 bg-[#073b36] px-4 py-3 outline-none focus:border-emerald-400" placeholder="Your name" /></label>
        <label className="block text-sm text-gray-300">Email address<input required type="email" autoComplete="email" className="mt-2 w-full rounded-xl border border-white/10 bg-[#073b36] px-4 py-3 outline-none focus:border-emerald-400" placeholder="you@university.edu" /></label>
        <label className="block text-sm text-gray-300">I am a<select className="mt-2 w-full rounded-xl border border-white/10 bg-[#073b36] px-4 py-3 outline-none focus:border-emerald-400"><option>Student</option><option>Teacher</option><option>Alumni</option></select></label>
        <label className="block text-sm text-gray-300">Password<input required minLength={8} type="password" autoComplete="new-password" value={password} onChange={(event) => setPassword(event.target.value)} className="mt-2 w-full rounded-xl border border-white/10 bg-[#073b36] px-4 py-3 outline-none focus:border-emerald-400" placeholder="At least 8 characters" /></label>
        <label className="block text-sm text-gray-300">Confirm password<input required minLength={8} type="password" autoComplete="new-password" value={confirmPassword} onChange={(event) => setConfirmPassword(event.target.value)} className="mt-2 w-full rounded-xl border border-white/10 bg-[#073b36] px-4 py-3 outline-none focus:border-emerald-400" placeholder="Enter your password again" /></label>
        <button className="w-full rounded-xl bg-emerald-500 px-4 py-3 font-semibold text-[#052f2c] transition hover:bg-emerald-400">Create account</button>
        {message && <p role="status" className="text-sm text-teal-300">{message}</p>}
      </form>
      <p className="mt-6 text-center text-sm text-gray-400">Already have an account? <Link href="/login" className="font-semibold text-emerald-300 hover:text-emerald-200">Log in</Link></p>
    </div>
  </div></main>;
>>>>>>> origin/main
}
