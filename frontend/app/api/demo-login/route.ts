import { NextResponse } from "next/server";

// These fixed local-only credentials match scripts/seed_demo_accounts.py.
// Keep them in this server route; never import or return them to the client.
const demoCredentials = {
  student: { email: "student.demo@example.com", password: "T2SDemo-Student-2026!" },
  teacher: { email: "teacher.demo@example.com", password: "T2SDemo-Teacher-2026!" },
  alumni: { email: "alumni.demo@example.com", password: "T2SDemo-Alumni-2026!" },
} as const;

const backendApiUrl = (
  process.env.T2S_BACKEND_API_URL ??
  process.env.NEXT_PUBLIC_API_BASE_URL ??
  "http://localhost:8000/api/v1"
).replace(/\/$/, "");

export async function POST(request: Request) {
  if (process.env.NODE_ENV !== "development") {
    return NextResponse.json({ detail: "Demo login is available only in development." }, { status: 404 });
  }

  let role: keyof typeof demoCredentials;
  try {
    const body: unknown = await request.json();
    if (typeof body !== "object" || body === null || !("role" in body)) {
      return NextResponse.json({ detail: "Choose a demo role." }, { status: 400 });
    }
    const value = body.role;
    if (value !== "student" && value !== "teacher" && value !== "alumni") {
      return NextResponse.json({ detail: "Unknown demo role." }, { status: 400 });
    }
    role = value;
  } catch {
    return NextResponse.json({ detail: "Invalid demo login request." }, { status: 400 });
  }

  const { email, password } = demoCredentials[role];
  let backendResponse: Response;
  try {
    backendResponse = await fetch(`${backendApiUrl}/auth/login`, {
      method: "POST",
      cache: "no-store",
      headers: {
        "Content-Type": "application/json",
        Origin: process.env.T2S_FRONTEND_ORIGIN ?? "http://localhost:3000",
      },
      body: JSON.stringify({ email, password }),
    });
  } catch {
    return NextResponse.json({ detail: "The T2S authentication service is unavailable." }, { status: 503 });
  }

  if (!backendResponse.ok) {
    const body = await backendResponse.json().catch(() => ({})) as { detail?: string; message?: string; error?: { message?: string } };
    return NextResponse.json({ detail: body.error?.message ?? body.detail ?? body.message ?? "Demo account authentication failed." }, { status: backendResponse.status });
  }

  const auth = await backendResponse.json() as {
    access_token: string;
    csrf_token: string;
    user?: { role?: string };
  };
  if (auth.user?.role?.toLowerCase() !== role) {
    return NextResponse.json({ detail: `The configured demo account is not a ${role} account.` }, { status: 403 });
  }
  const response = NextResponse.json({ access_token: auth.access_token, csrf_token: auth.csrf_token });
  const cookies = backendResponse.headers.getSetCookie?.() ?? [];
  for (const cookie of cookies) response.headers.append("Set-Cookie", cookie);
  return response;
}
