"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ApiError, verifyEmail } from "@/lib/api";

export default function VerifyEmailPage() {
  const [state, setState] = useState<{ message: string; failed: boolean } | null>(null);

  useEffect(() => {
    let active = true;
    const token = new URLSearchParams(window.location.search).get("token");
    if (!token) {
      Promise.resolve().then(() => {
        if (active) setState({ message: "The verification link is missing its token.", failed: true });
      });
      return () => { active = false; };
    }
    verifyEmail(token)
      .then(() => { if (active) setState({ message: "Your email is verified. You can now sign in.", failed: false }); })
      .catch((error: unknown) => {
        if (active) setState({ message: error instanceof ApiError ? error.message : "Email verification failed. Please request a new link.", failed: true });
      });
    return () => { active = false; };
  }, []);

  return (
    <main className="flex min-h-screen items-center justify-center bg-[#080b14] px-5 py-12 text-white">
      <section className="w-full max-w-md rounded-2xl border border-white/10 bg-white/[0.04] p-8">
        <h1 className="text-3xl font-bold">Verify your email</h1>
        <p role={state?.failed ? "alert" : "status"} className={`mt-4 text-sm ${state?.failed ? "text-rose-300" : "text-gray-300"}`}>
          {state?.message ?? "Verifying your email…"}
        </p>
        {state && !state.failed && <Link href="/login" className="mt-6 inline-block text-violet-300">Continue to sign in</Link>}
        {state?.failed && <Link href="/register" className="mt-6 inline-block text-violet-300">Return to registration</Link>}
      </section>
    </main>
  );
}
