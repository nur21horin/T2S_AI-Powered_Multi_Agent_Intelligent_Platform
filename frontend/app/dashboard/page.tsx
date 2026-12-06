
"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { apiRequest, type Progress, type Profile, type Project, type Opportunity, type User } from "@/lib/api";

export default function DashboardPage() {
  const [user, setUser] = useState<User | null>(null);
  const [profile, setProfile] = useState<Profile | null>(null);
  const [progress, setProgress] = useState<Progress | null>(null);
  const [projectCount, setProjectCount] = useState(0);
  const [opportunityCount, setOpportunityCount] = useState(0);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([
      apiRequest<User>("/auth/me"), apiRequest<Profile>("/profiles/me"), apiRequest<Progress>("/progress/me"),
      apiRequest<Project[]>("/projects?limit=100"), apiRequest<Opportunity[]>("/opportunities?limit=100"),
    ]).then(([currentUser, currentProfile, currentProgress, projects, opportunities]) => {
      setUser(currentUser); setProfile(currentProfile); setProgress(currentProgress);
      setProjectCount(projects.length); setOpportunityCount(opportunities.length);
    }).catch((reason: unknown) => setError(reason instanceof Error ? reason.message : "Could not load dashboard data."));
  }, []);

  const stats = [
    { label: "Tasks Completed", value: progress?.completed_tasks ?? "—", note: "From your progress service" },
    { label: "Task Progress", value: progress ? `${progress.completion_percentage}%` : "—", note: `${progress?.total_tasks ?? 0} tasks tracked` },
    { label: "Visible Projects", value: projectCount, note: "Available to your account" },
    { label: "Published Opportunities", value: opportunityCount, note: "From the opportunity service" },
  ];

  const activities = [
    { title: "Complete your profile", category: "PROFILE", status: profile?.bio || profile?.introduction ? "Profile has an introduction" : "Add your introduction", href: "/dashboard/profile" },
    { title: "Explore a technical room", category: "COLLABORATION", status: "Browse rooms available to your account", href: "/dashboard/rooms" },
    { title: "Review learning resources", category: "KNOWLEDGE HUB", status: "Resource catalog unavailable", href: "/dashboard/knowledge" },
  ];

  return (
    <div className="space-y-8">
      <section>
        <p className="text-sm font-medium text-emerald-300">
          YOUR T2S WORKSPACE
        </p>
        <h1 className="mt-2 text-3xl font-bold tracking-tight md:text-4xl">
          {user ? `Welcome, ${user.full_name}.` : "Welcome to your dashboard."}
        </h1>
        <p className="mt-3 max-w-2xl text-sm leading-6 text-gray-400 md:text-base">
          Your space to develop skills, collaborate on projects, explore
          research, and prepare for your career.
        </p>
      </section>
      {error && <p role="alert" className="text-sm text-rose-300">{error}</p>}

      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {stats.map((stat) => (
          <div
            key={stat.label}
            className="rounded-2xl border border-white/10 bg-white/[0.035] p-5"
          >
            <p className="text-sm text-gray-400">{stat.label}</p>
            <p className="mt-4 text-3xl font-bold">{stat.value}</p>
            <p className="mt-2 text-xs text-emerald-300">{stat.note}</p>
          </div>
        ))}
      </section>

      <section className="grid gap-5 xl:grid-cols-[1.4fr_1fr]">
        <div className="rounded-2xl border border-white/10 bg-white/[0.035] p-6">
          <div className="flex items-center justify-between gap-3">
            <div>
              <h2 className="text-lg font-semibold">Your next steps</h2>
              <p className="mt-1 text-sm text-gray-400">
                Start exploring the T2S platform.
              </p>
            </div>
            <span className="rounded-full bg-emerald-400/10 px-3 py-1 text-xs text-emerald-300">
              Getting started
            </span>
          </div>

          <div className="mt-6 space-y-3">
            {activities.map((activity, index) => (
              <Link href={activity.href}
                key={activity.title}
                className="flex items-center gap-4 rounded-xl border border-white/5 bg-[#073b36] p-4"
              >
                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-emerald-400/10 text-sm font-semibold text-emerald-300">
                  0{index + 1}
                </div>
                <div className="min-w-0 flex-1">
                  <p className="font-medium">{activity.title}</p>
                  <p className="mt-1 text-xs tracking-wide text-gray-500">
                    {activity.category}
                  </p>
                </div>
                <span className="hidden text-xs text-gray-400 sm:block">
                  {activity.status}
                </span>
              </Link>
            ))}
          </div>
        </div>

        <div className="rounded-2xl border border-emerald-400/20 bg-gradient-to-br from-emerald-500/15 to-teal-500/5 p-6">
          <p className="text-sm font-medium text-emerald-300">
            TALENT TO SKILL
          </p>
          <h2 className="mt-3 text-2xl font-bold">
            Make your next move count.
          </h2>
          <p className="mt-3 text-sm leading-6 text-gray-400">
            Use learning resources, practical tasks, research collaboration,
            and career tools to develop your capabilities.
          </p>
          <div className="mt-6 rounded-xl border border-white/10 bg-black/10 p-4">
            <p className="text-sm font-medium">Platform preview</p>
            <p className="mt-2 text-xs leading-5 text-gray-400">
              Metrics above are loaded from your authenticated profile, progress, project, and opportunity APIs. Skill lists and course analytics are not exposed by the backend.
            </p>
          </div>
        </div>
      </section>
    </div>
  );
}
