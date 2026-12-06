"use client";

import Link from "next/link";
<<<<<<< HEAD
import { usePathname, useRouter } from "next/navigation";
import { Suspense, useEffect, useMemo, useState } from "react";
import { apiRequest, ApiError, logout, type User } from "@/lib/api";
import { ThemeToggle } from "@/components/ThemeProvider";

const navigation = [
  { label: "Overview", href: "/dashboard", icon: "▦" },
  { label: "AI Assistant", href: "/dashboard/ai", icon: "✳" },
  { label: "My Profile", href: "/dashboard/profile", icon: "◎" },
=======
import { usePathname } from "next/navigation";
import { ThemeToggle } from "../../components/ThemeProvider";
import FeatureScene from "../../components/FeatureScene";

const navigation = [
  { label: "Overview", href: "/dashboard", icon: "▦" },
  { label: "My Profile", href: "/dashboard/profile", icon: "◉" },
>>>>>>> origin/main
  { label: "Technical Rooms", href: "/dashboard/rooms", icon: "⌘" },
  { label: "Teams", href: "/dashboard/teams", icon: "◉" },
  { label: "Projects", href: "/dashboard/projects", icon: "◇" },
  { label: "Tasks", href: "/dashboard/tasks", icon: "✓" },
  { label: "My Progress", href: "/dashboard/progress", icon: "↗" },
  { label: "Knowledge Hub", href: "/dashboard/knowledge", icon: "▤" },
  { label: "Research Hub", href: "/dashboard/research", icon: "⌕" },
  { label: "Career Hub", href: "/dashboard/career", icon: "◇" },
  { label: "Alumni View", href: "/dashboard/alumni", icon: "♧" },
  { label: "Teacher view", href: "/dashboard/teacher", icon: "▣" },
  { label: "Student view", href: "/dashboard/student", icon: "◎" },
];

export default function DashboardLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  const pathname = usePathname();
  const scene = pathname.includes("/profile") ? "profile"
    : pathname.includes("/rooms") ? "rooms"
    : pathname.includes("/tasks") ? "tasks"
    : pathname.includes("/progress") ? "progress"
    : pathname.includes("/knowledge") ? "knowledge"
    : pathname.includes("/research") ? "research"
    : pathname.includes("/career") ? "career"
    : pathname.includes("/teacher") ? "teacher"
    : pathname.includes("/student") ? "student"
    : pathname.includes("/alumni") ? "alumni" : "overview";
  return (
<<<<<<< HEAD
    <Suspense
      fallback={<div className="min-h-screen bg-[#080b14]" aria-busy="true" />}
    >
      <DashboardLayoutContent>{children}</DashboardLayoutContent>
    </Suspense>
  );
}

function DashboardLayoutContent({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  const pathname = usePathname();
  const router = useRouter();
  const [menuOpen, setMenuOpen] = useState(false);
  const [user, setUser] = useState<User | null>(null);
  const [authChecked, setAuthChecked] = useState(false);
  const [authRejected, setAuthRejected] = useState(false);
  const [workspaceError, setWorkspaceError] = useState("");
  const sessionReady = authChecked && !authRejected;
  const roleHref = useMemo(() => {
    const roleRoutes: Record<string, string> = {
      student: "/dashboard/student",
      teacher: "/dashboard/teacher",
      alumni: "/dashboard/alumni",
    };
    return user ? roleRoutes[user.role.toLowerCase()] : undefined;
  }, [user]);

  useEffect(() => {
    let active = true;
    apiRequest<User>("/auth/me")
      .then((currentUser) => {
        if (active) setUser(currentUser);
      })
      .catch((error: unknown) => {
        if (error instanceof ApiError && error.status === 401) {
          if (active) setAuthRejected(true);
          router.replace("/login");
        } else if (active) {
          setWorkspaceError(
            error instanceof Error
              ? error.message
              : "Could not verify your session.",
          );
        }
      })
      .finally(() => {
        if (active) setAuthChecked(true);
      });
    return () => {
      active = false;
    };
  }, [router]);

  const links = roleHref
    ? [
        ...navigation,
        ...(user?.role.toLowerCase() === "student"
          ? [{ label: "Mentorship", href: "/dashboard/mentorship", icon: "◎" }]
          : []),
        { label: `${user?.role ?? ""} Workspace`, href: roleHref, icon: "◉" },
      ]
    : navigation;

  async function signOut() {
    try {
      await logout();
    } catch {
      /* Local credentials are cleared even if the API is unavailable. */
    }
    router.replace("/login");
  }

  return (
    <>
      <div
        aria-hidden={!sessionReady}
        className={`min-h-screen bg-[#080b14] text-white md:flex ${sessionReady ? "" : "invisible"}`}
      >
        <aside
          className={`${menuOpen ? "block" : "hidden"} fixed inset-x-0 top-16 z-30 max-h-[calc(100vh-4rem)] overflow-y-auto border-b border-white/10 bg-[#0c1120] p-5 md:inset-y-0 md:left-0 md:right-auto md:top-0 md:block md:w-64 md:max-h-none md:border-b-0 md:border-r`}
        >
          <Link href="/" className="text-2xl font-bold">
            <span className="text-violet-400">T2S</span>
            <span className="ml-2 text-sm font-medium text-gray-400">
              Workspace
            </span>
          </Link>

          <p className="mb-3 mt-9 text-xs font-semibold uppercase tracking-widest text-gray-500">
            Workspace
          </p>

          <nav
            aria-label="Dashboard navigation"
            className="grid grid-cols-2 gap-2 md:grid-cols-1"
          >
            {links.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                aria-current={pathname === item.href ? "page" : undefined}
                onClick={() => setMenuOpen(false)}
                className={`flex items-center gap-3 rounded-xl px-3 py-3 text-sm transition hover:bg-violet-500/10 hover:text-white ${pathname === item.href ? "bg-violet-500/10 text-white" : "text-gray-300"}`}
              >
                <span className="text-lg text-violet-300">{item.icon}</span>
                {item.label}
              </Link>
            ))}
          </nav>

          <div className="mt-8 rounded-xl border border-violet-400/20 bg-violet-400/5 p-4">
            <p className="text-sm font-semibold">Keep growing</p>
            <p className="mt-2 text-xs leading-5 text-gray-400">
              Build skills, collaborate, and track your progress.
            </p>
          </div>

          <Link
            href="/"
            className="mt-6 block text-sm text-gray-400 hover:text-white"
          >
            ← Back to homepage
          </Link>
        </aside>

        <div className="min-w-0 flex-1 md:ml-64">
          <header
            data-theme-navbar
            className="sticky top-0 z-20 flex items-center justify-between gap-4 border-b border-white/10 bg-[#080b14]/90 px-5 py-4 backdrop-blur md:px-8"
          >
            <div className="flex items-center gap-3">
              <button
                type="button"
                aria-label={
                  menuOpen ? "Close navigation menu" : "Open navigation menu"
                }
                aria-expanded={menuOpen}
                onClick={() => setMenuOpen((open) => !open)}
                className="rounded-lg border border-white/10 px-3 py-2 text-sm md:hidden"
              >
                {menuOpen ? "Close" : "Menu"}
              </button>
              <div>
                <p className="text-xs text-gray-500">T2S PLATFORM</p>
                <p className="mt-1 text-sm font-medium">
                  {navigation.find((item) => item.href === pathname)?.label ??
                    "Your workspace"}
                </p>
              </div>
            </div>
            <nav
              aria-label="Quick navigation"
              className="hidden items-center gap-4 lg:flex"
            >
              <Link
                className="text-sm text-gray-400 hover:text-white"
                href="/dashboard"
              >
                Overview
              </Link>
              <Link
                className="text-sm text-gray-400 hover:text-white"
                href="/dashboard/ai"
              >
                AI Assistant
              </Link>
              <Link
                className="text-sm text-gray-400 hover:text-white"
                href="/dashboard/profile"
              >
                Profile
              </Link>
            </nav>
            <div className="flex items-center gap-3">
              <ThemeToggle />
              <span className="hidden text-sm text-gray-400 sm:block">
                {user?.full_name ?? "Personal workspace"}
              </span>
              <div className="flex h-9 w-9 items-center justify-center rounded-full bg-violet-500/20 font-semibold text-violet-200">
                {user?.full_name.trim().charAt(0).toUpperCase() || "T"}
              </div>
              <button
                type="button"
                onClick={() => void signOut()}
                className="rounded-lg border border-white/10 px-3 py-2 text-xs text-gray-300 hover:border-rose-400/40 hover:text-white"
              >
                Sign out
              </button>
            </div>
          </header>

          <main className="mx-auto w-full max-w-7xl p-5 md:p-8">
            {workspaceError && (
              <p
                role="alert"
                className="mb-5 rounded-xl border border-rose-400/20 bg-rose-400/5 p-4 text-sm text-rose-200"
              >
                {workspaceError}
              </p>
            )}
            {children}
          </main>
        </div>
      </div>
      {!sessionReady && (
        <div
          className="fixed inset-0 z-[100] flex min-h-screen items-center justify-center bg-[#080b14] text-sm text-gray-400"
          role="status"
        >
          Loading your workspace…
        </div>
      )}
    </>
  );
}
=======
    <div className="min-h-screen bg-[#052f2c] text-white md:flex">
      <aside className="border-b border-white/10 bg-[#073b36] p-5 md:fixed md:inset-y-0 md:left-0 md:w-64 md:overflow-y-auto md:border-b-0 md:border-r">
        <Link href="/" className="text-2xl font-bold"><span className="text-emerald-400">T2S</span><span className="ml-2 text-sm font-medium text-gray-400">Workspace</span></Link>
        <p className="mb-3 mt-9 text-xs font-semibold uppercase tracking-widest text-gray-500">Workspace</p>
        <nav aria-label="Dashboard navigation" className="grid grid-cols-2 gap-2 md:grid-cols-1">
          {navigation.map((item) => {
            const active = pathname === item.href;
            return <Link key={item.href} aria-current={active ? "page" : undefined} href={item.href} className={`flex items-center gap-3 rounded-xl px-3 py-3 text-sm transition ${active ? "bg-emerald-400/15 font-semibold text-emerald-300" : "text-gray-300 hover:bg-emerald-500/10 hover:text-white"}`}>
              <span className="text-lg text-emerald-300">{item.icon}</span>{item.label}
            </Link>;
          })}
        </nav>
        <div className="mt-8 rounded-xl border border-emerald-400/20 bg-emerald-400/5 p-4"><p className="text-sm font-semibold">Keep growing</p><p className="mt-2 text-xs leading-5 text-gray-400">Build skills, collaborate, and track your progress.</p></div>
        <Link href="/" className="mt-6 block text-sm text-gray-400 hover:text-white">← Back to homepage</Link>
      </aside>
      <div className="min-w-0 flex-1 md:ml-64">
        <header className="sticky top-0 z-10 flex items-center justify-between border-b border-white/10 bg-[#052f2c]/90 px-5 py-4 backdrop-blur md:px-8">
          <div><p className="text-xs text-gray-500">T2S PLATFORM</p><p className="mt-1 text-sm font-medium">Your workspace</p></div>
          <div className="flex items-center gap-3"><span className="hidden text-sm text-gray-400 sm:block">Demo account</span><ThemeToggle /><div className="flex h-9 w-9 items-center justify-center rounded-full bg-emerald-500/20 font-semibold text-emerald-200">T</div></div>
        </header>
        <main className="page-enter dashboard-main mx-auto w-full max-w-7xl p-5 md:p-8">
          <div className="dashboard-trail mb-8">
            <div className="dashboard-trail-copy"><span>YOUR LEARNING LANDSCAPE</span><h2>Every skill opens a new trail.</h2><p>Explore at your pace. Progress grows with every step.</p></div>
            <FeatureScene scene={scene} className="dashboard-trail-art" />
          </div>
          {children}
        </main>
      </div>
    </div>
  );
}
>>>>>>> origin/main
