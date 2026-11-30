"use client";

import Link from "next/link";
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
}
