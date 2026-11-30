
"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { apiRequest, type Opportunity, type Profile } from "@/lib/api";

type Application = { id: string; opportunity_id: string };

export default function AlumniDashboard() {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [opportunityCount, setOpportunityCount] = useState(0);
  const [applicationCount, setApplicationCount] = useState(0);
  const [error, setError] = useState("");
  useEffect(() => {
    Promise.all([apiRequest<Profile>("/profiles/me"), apiRequest<Opportunity[]>("/opportunities?limit=100"), apiRequest<Application[]>("/opportunities/applications/me?limit=100")])
      .then(([currentProfile, opportunities, applications]) => {
        setProfile(currentProfile); setOpportunityCount(opportunities.length); setApplicationCount(applications.length);
      }).catch((reason: unknown) => setError(reason instanceof Error ? reason.message : "Could not load alumni workspace."));
  }, []);
  const stats = [
    { label: "Mentorship availability", value: profile?.mentorship_available ? "Available" : profile ? "Not available" : "—" },
    { label: "Published opportunities", value: opportunityCount },
    { label: "Your applications", value: applicationCount },
  ];

  return (
    <div className="space-y-8">
      <section>
        <p className="text-sm font-medium text-cyan-300">
          ALUMNI WORKSPACE
        </p>
        <h1 className="mt-2 text-3xl font-bold">Welcome to your alumni hub</h1>
        <p className="mt-2 text-gray-400">
          Share your experience, mentor students, and connect them with career
          opportunities.
        </p>
      </section>
      {error && <p role="alert" className="text-sm text-rose-300">{error}</p>}

      <section className="grid gap-4 sm:grid-cols-3">
        {stats.map((stat) => (
          <div
            key={stat.label}
            className="rounded-2xl border border-white/10 bg-white/[0.04] p-5"
          >
            <p className="text-sm text-gray-400">{stat.label}</p>
            <p className="mt-3 text-3xl font-bold">{stat.value}</p>
          </div>
        ))}
      </section>

      <section className="rounded-2xl border border-white/10 bg-white/[0.04] p-6">
        <h2 className="text-xl font-semibold">Ways to get involved</h2>

        <div className="mt-5 grid gap-4 sm:grid-cols-2">
          <div className="rounded-xl border border-white/5 bg-[#0c1120] p-5">
            <h3 className="font-semibold">Mentor students</h3>
            <p className="mt-2 text-sm text-gray-400">
              {profile?.mentorship_available ? "Your alumni profile is marked available for mentorship." : "Set mentorship availability in your profile to show that you can mentor."}
            </p>
          </div>

          <div className="rounded-xl border border-white/5 bg-[#0c1120] p-5">
            <h3 className="font-semibold">Share opportunities</h3>
            <p className="mt-2 text-sm text-gray-400">
              Published opportunities are managed through the platform career service.
            </p>
          </div>
        </div>
      </section>

      <Link
        href="/dashboard/career"
        className="block rounded-2xl border border-white/10 p-5 transition hover:border-cyan-400/50"
      >
        <h2 className="font-semibold">Career Hub →</h2>
        <p className="mt-2 text-sm text-gray-400">
          Explore career resources and opportunities.
        </p>
      </Link>
    </div>
  );
}
