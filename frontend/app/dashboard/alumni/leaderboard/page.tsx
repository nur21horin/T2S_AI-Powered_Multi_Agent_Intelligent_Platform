"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import {
  apiRequest,
  type LeaderboardResponse,
} from "@/lib/api";

const PAGE_SIZE = 20;

export default function StudentLeaderboardPage() {
  const [ranking, setRanking] = useState<"academic" | "skills">("academic");
  const [department, setDepartment] = useState("");
  const [skill, setSkill] = useState("");
  const [minCgpa, setMinCgpa] = useState("");
  const [maxCgpa, setMaxCgpa] = useState("");
  const [graduationYear, setGraduationYear] = useState("");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [result, setResult] = useState<LeaderboardResponse | null>(null);
  const [loadedQuery, setLoadedQuery] = useState("");
  const [error, setError] = useState("");

  const params = new URLSearchParams({
    ranking,
    page: String(page),
    limit: String(PAGE_SIZE),
  });
  if (department.trim()) params.set("department", department.trim());
  if (skill.trim()) params.set("skill", skill.trim());
  if (minCgpa) params.set("min_cgpa", minCgpa);
  if (maxCgpa) params.set("max_cgpa", maxCgpa);
  if (graduationYear) params.set("graduation_year", graduationYear);
  if (search.trim()) params.set("search", search.trim());
  const query = params.toString();
  const loading = loadedQuery !== query;

  useEffect(() => {
    let active = true;
    apiRequest<LeaderboardResponse>(`/leaderboard?${query}`)
      .then((response) => {
        if (active) {
          setResult(response);
          setError("");
          setLoadedQuery(query);
        }
      })
      .catch((reason: unknown) => {
        if (active) {
          setError(reason instanceof Error ? reason.message : "Could not load student rankings.");
          setLoadedQuery(query);
        }
      })
      .finally(() => { active = false; });
    return () => { active = false; };
  }, [query]);

  function changeRanking(value: "academic" | "skills") {
    setRanking(value);
    setPage(1);
  }

  return (
    <div className="space-y-8">
      <section>
        <Link href="/dashboard/alumni" className="text-sm text-cyan-300 hover:text-cyan-200">← Alumni Workspace</Link>
        <p className="mt-5 text-sm font-medium text-cyan-300">ALUMNI STUDENT DISCOVERY</p>
        <h1 className="mt-2 text-3xl font-bold">Student Leaderboard</h1>
        <p className="mt-2 max-w-3xl text-sm leading-6 text-gray-400">
          Only students who opted into leaderboard visibility appear here. Filters retain each student’s overall rank.
        </p>
      </section>

      <section className="flex flex-wrap gap-3" aria-label="Ranking type">
        <button onClick={() => changeRanking("academic")} aria-pressed={ranking === "academic"} className={`rounded-xl px-4 py-3 text-sm ${ranking === "academic" ? "bg-violet-500 text-white" : "border border-white/10 text-gray-300"}`}>
          Academic Ranking
        </button>
        <button onClick={() => changeRanking("skills")} aria-pressed={ranking === "skills"} className={`rounded-xl px-4 py-3 text-sm ${ranking === "skills" ? "bg-violet-500 text-white" : "border border-white/10 text-gray-300"}`}>
          Skill &amp; Activity Ranking
        </button>
      </section>

      <section className="grid gap-4 rounded-2xl border border-white/10 bg-white/[0.04] p-5 sm:grid-cols-2 lg:grid-cols-3">
        <label className="text-sm text-gray-300">Search students
          <input value={search} onChange={(event) => { setSearch(event.target.value); setPage(1); }} placeholder="Name or department" className="mt-2 w-full rounded-xl border border-white/10 bg-[#0c1120] px-3 py-2" />
        </label>
        <label className="text-sm text-gray-300">Department
          <input value={department} onChange={(event) => { setDepartment(event.target.value); setPage(1); }} placeholder="Filter by department" className="mt-2 w-full rounded-xl border border-white/10 bg-[#0c1120] px-3 py-2" />
        </label>
        <label className="text-sm text-gray-300">Skill
          <input value={skill} onChange={(event) => { setSkill(event.target.value); setPage(1); }} placeholder="Exact skill name" className="mt-2 w-full rounded-xl border border-white/10 bg-[#0c1120] px-3 py-2" />
        </label>
        <label className="text-sm text-gray-300">Minimum CGPA
          <input type="number" min="0" max="4" step="0.01" value={minCgpa} onChange={(event) => { setMinCgpa(event.target.value); setPage(1); }} className="mt-2 w-full rounded-xl border border-white/10 bg-[#0c1120] px-3 py-2" />
        </label>
        <label className="text-sm text-gray-300">Maximum CGPA
          <input type="number" min="0" max="4" step="0.01" value={maxCgpa} onChange={(event) => { setMaxCgpa(event.target.value); setPage(1); }} className="mt-2 w-full rounded-xl border border-white/10 bg-[#0c1120] px-3 py-2" />
        </label>
        <label className="text-sm text-gray-300">Graduation year
          <input type="number" min="1900" max="2200" value={graduationYear} onChange={(event) => { setGraduationYear(event.target.value); setPage(1); }} className="mt-2 w-full rounded-xl border border-white/10 bg-[#0c1120] px-3 py-2" />
        </label>
      </section>

      {error && <p role="alert" className="text-sm text-rose-300">{error}</p>}

      {result?.top_three.length ? (
        <section>
          <h2 className="mb-4 text-xl font-semibold">Top 3 highlights</h2>
          <div className="grid gap-4 md:grid-cols-3">
            {result.top_three.map((student) => (
              <Link key={student.user_id} href={`/dashboard/alumni/students/${student.user_id}`} className="rounded-2xl border border-violet-400/20 bg-violet-400/[0.05] p-5 transition hover:border-violet-400/50">
                <p className="text-sm text-violet-300">Rank #{student.rank}</p>
                <h3 className="mt-2 text-lg font-semibold">{student.full_name}</h3>
                <p className="mt-1 text-sm text-gray-400">{student.department ?? "Department not provided"}</p>
                <p className="mt-3 text-sm text-gray-300">{ranking === "academic" ? `CGPA ${student.cgpa ?? "Not provided"}` : `${student.skill_activity_score} skill/activity points`}</p>
              </Link>
            ))}
          </div>
        </section>
      ) : null}

      <section className="overflow-hidden rounded-2xl border border-white/10 bg-white/[0.03]">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/10 p-5">
          <h2 className="text-xl font-semibold">{ranking === "academic" ? "Academic Ranking" : "Skill & Activity Ranking"}</h2>
          <p className="text-sm text-gray-400">{result?.total ?? 0} visible students</p>
        </div>
        {loading ? <p className="p-6 text-sm text-gray-400">Loading leaderboard…</p> : result?.entries.length ? (
          <div className="divide-y divide-white/10">
            {result.entries.map((student) => (
              <article key={student.user_id} className="flex flex-col justify-between gap-3 p-5 md:flex-row md:items-center">
                <div>
                  <Link href={`/dashboard/alumni/students/${student.user_id}`} className="font-semibold text-white hover:text-cyan-200">{student.full_name}</Link>
                  <p className="mt-1 text-sm text-gray-400">{student.department ?? "Department not provided"} · Graduation {student.graduation_year ?? "not provided"}</p>
                  <p className="mt-2 text-xs text-gray-500">{student.skills.join(" · ") || "No skills listed"}</p>
                </div>
                <div className="flex gap-5 text-sm">
                  <span><span className="text-gray-500">Rank</span> <strong>#{student.rank}</strong></span>
                  {ranking === "academic" ? <span><span className="text-gray-500">CGPA</span> <strong>{student.cgpa ?? "—"}</strong></span> : <span><span className="text-gray-500">Score</span> <strong>{student.skill_activity_score}</strong></span>}
                </div>
              </article>
            ))}
          </div>
        ) : !loading ? <p className="p-6 text-sm text-gray-400">No students match these filters.</p> : null}
      </section>

      <nav aria-label="Leaderboard pages" className="flex items-center justify-between">
        <button disabled={page <= 1 || loading} onClick={() => setPage((value) => value - 1)} className="rounded-xl border border-white/10 px-4 py-2 text-sm disabled:opacity-40">Previous</button>
        <span className="text-sm text-gray-400">Page {page}{result ? ` of ${Math.max(1, Math.ceil(result.total / PAGE_SIZE))}` : ""}</span>
        <button disabled={loading || !result || page * PAGE_SIZE >= result.total} onClick={() => setPage((value) => value + 1)} className="rounded-xl border border-white/10 px-4 py-2 text-sm disabled:opacity-40">Next</button>
      </nav>
    </div>
  );
}
