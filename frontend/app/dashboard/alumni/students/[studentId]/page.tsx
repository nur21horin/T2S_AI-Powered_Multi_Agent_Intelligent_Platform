"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";

import {
  apiRequest,
  type StudentLeaderboardProfile,
} from "@/lib/api";

export default function StudentLeaderboardProfilePage() {
  const params = useParams<{ studentId: string }>();
  const studentId = params.studentId;
  const [profile, setProfile] = useState<StudentLeaderboardProfile | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    apiRequest<StudentLeaderboardProfile>(`/leaderboard/students/${encodeURIComponent(studentId)}`)
      .then((value) => { if (active) setProfile(value); })
      .catch((reason: unknown) => {
        if (active) setError(reason instanceof Error ? reason.message : "Could not load this student profile.");
      });
    return () => { active = false; };
  }, [studentId]);

  if (error) {
    return (
      <section className="space-y-4">
        <Link href="/dashboard/alumni/leaderboard" className="text-sm text-cyan-300">← Student Leaderboard</Link>
        <p role="alert" className="rounded-xl border border-rose-400/20 p-5 text-sm text-rose-200">{error}</p>
      </section>
    );
  }
  if (!profile) return <p role="status" className="text-sm text-gray-400">Loading student profile…</p>;

  const sections = [
    { title: "Achievements", items: profile.achievements },
    { title: "Courses", items: profile.courses },
    { title: "Learning activities", items: profile.activities },
  ];

  return (
    <div className="space-y-8">
      <Link href="/dashboard/alumni/leaderboard" className="text-sm text-cyan-300 hover:text-cyan-200">← Student Leaderboard</Link>
      <section className="rounded-2xl border border-white/10 bg-white/[0.04] p-6">
        <p className="text-sm font-medium text-cyan-300">OPT-IN STUDENT PROFILE</p>
        <h1 className="mt-2 text-3xl font-bold">{profile.full_name}</h1>
        <p className="mt-2 text-gray-400">{profile.department ?? "Department not provided"} · Graduation {profile.graduation_year ?? "not provided"}</p>
        {profile.bio && <p className="mt-4 max-w-3xl whitespace-pre-wrap text-sm leading-6 text-gray-300">{profile.bio}</p>}
        <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-xl border border-white/10 p-4"><p className="text-xs text-gray-500">CGPA</p><p className="mt-2 text-xl font-semibold">{profile.cgpa ?? "Not provided"}</p></div>
          <div className="rounded-xl border border-white/10 p-4"><p className="text-xs text-gray-500">Academic rank</p><p className="mt-2 text-xl font-semibold">{profile.academic_rank ? `#${profile.academic_rank}` : "Not ranked"}</p></div>
          <div className="rounded-xl border border-white/10 p-4"><p className="text-xs text-gray-500">Skill &amp; activity rank</p><p className="mt-2 text-xl font-semibold">{profile.skill_activity_rank ? `#${profile.skill_activity_rank}` : "Not ranked"}</p></div>
          <div className="rounded-xl border border-white/10 p-4"><p className="text-xs text-gray-500">Skill/activity score</p><p className="mt-2 text-xl font-semibold">{profile.skill_activity_score}</p></div>
        </div>
        <p className="mt-4 text-sm text-gray-500">{profile.academic_year ? `Academic year ${profile.academic_year}` : ""}{profile.semester ? ` · ${profile.semester}` : ""}</p>
      </section>

      <section className="rounded-2xl border border-white/10 bg-white/[0.04] p-6">
        <h2 className="text-xl font-semibold">Skills</h2>
        <div className="mt-4 flex flex-wrap gap-2">
          {profile.skills.map((skill) => <span key={skill} className="rounded-full border border-cyan-400/20 bg-cyan-400/5 px-3 py-2 text-sm text-cyan-100">{skill}</span>)}
          {!profile.skills.length && <p className="text-sm text-gray-500">No visible skills listed.</p>}
        </div>
      </section>

      <section className="rounded-2xl border border-white/10 bg-white/[0.04] p-6">
        <h2 className="text-xl font-semibold">Projects</h2>
        <div className="mt-4 grid gap-4 md:grid-cols-2">
          {profile.projects.map((project) => (
            <article key={project.id} className="rounded-xl border border-white/10 bg-[#0c1120] p-4">
              <h3 className="font-semibold">{project.title}</h3>
              <p className="mt-1 text-xs text-cyan-300">{project.project_type ?? "Project"} · {project.status}</p>
              {project.description && <p className="mt-3 whitespace-pre-wrap text-sm text-gray-400">{project.description}</p>}
            </article>
          ))}
          {!profile.projects.length && <p className="text-sm text-gray-500">No public projects listed.</p>}
        </div>
      </section>

      {sections.map((section) => (
        <section key={section.title} className="rounded-2xl border border-white/10 bg-white/[0.04] p-6">
          <h2 className="text-xl font-semibold">{section.title}</h2>
          <div className="mt-4 grid gap-3 md:grid-cols-2">
            {section.items.map((item) => (
              <article key={item.id} className="rounded-xl border border-white/10 bg-[#0c1120] p-4">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <h3 className="font-medium">{item.title}</h3>
                  {item.status && <span className="text-xs text-cyan-300">{item.status}</span>}
                </div>
                {item.description && <p className="mt-2 whitespace-pre-wrap text-sm text-gray-400">{item.description}</p>}
                {(item.source || item.occurred_at) && <p className="mt-3 text-xs text-gray-500">{item.source ?? ""}{item.source && item.occurred_at ? " · " : ""}{item.occurred_at ? new Date(item.occurred_at).toLocaleDateString() : ""}</p>}
              </article>
            ))}
            {!section.items.length && <p className="text-sm text-gray-500">No {section.title.toLowerCase()} listed.</p>}
          </div>
        </section>
      ))}
    </div>
  );
}
