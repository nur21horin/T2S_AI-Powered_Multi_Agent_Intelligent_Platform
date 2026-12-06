"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";

import {
  apiRequest,
  type Mentor,
  type MentorshipRequest,
} from "@/lib/api";

function statusStyle(status: string) {
  if (status === "ACCEPTED") return "text-emerald-300";
  if (status === "REJECTED" || status === "CANCELLED") return "text-rose-300";
  return "text-amber-200";
}

export default function StudentMentorshipPage() {
  const [mentors, setMentors] = useState<Mentor[]>([]);
  const [requests, setRequests] = useState<MentorshipRequest[]>([]);
  const [search, setSearch] = useState("");
  const [department, setDepartment] = useState("");
  const [skill, setSkill] = useState("");
  const [error, setError] = useState("");
  const [loaded, setLoaded] = useState(false);
  const [refreshing, setRefreshing] = useState(false);

  const refreshRequests = useCallback(async () => {
    setRefreshing(true);
    try {
      const current = await apiRequest<MentorshipRequest[]>(
        "/alumni/mentorship-requests?limit=100",
      );
      setRequests(current);
      setError("");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not refresh mentorship requests.");
    } finally {
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    Promise.all([
      apiRequest<Mentor[]>("/alumni/mentors?limit=100"),
      apiRequest<MentorshipRequest[]>("/alumni/mentorship-requests?limit=100"),
    ])
      .then(([available, ownRequests]) => {
        if (active) {
          setMentors(available);
          setRequests(ownRequests);
          setError("");
        }
      })
      .catch((reason: unknown) => {
        if (active) {
          setError(reason instanceof Error ? reason.message : "Could not load the alumni directory.");
        }
      })
      .finally(() => {
        if (active) setLoaded(true);
      });
    const poll = window.setInterval(() => {
      void apiRequest<MentorshipRequest[]>("/alumni/mentorship-requests?limit=100")
        .then((ownRequests) => {
          if (active) {
            setRequests(ownRequests);
            setError("");
          }
        })
        .catch((reason: unknown) => {
          if (active) {
            setError(reason instanceof Error ? reason.message : "Could not refresh mentorship requests.");
          }
        });
    }, 10000);
    const refreshOnFocus = () => { void refreshRequests(); };
    window.addEventListener("focus", refreshOnFocus);
    return () => {
      active = false;
      window.clearInterval(poll);
      window.removeEventListener("focus", refreshOnFocus);
    };
  }, [refreshRequests]);

  const departments = useMemo(
    () => [...new Set(mentors.map((mentor) => mentor.department).filter((value): value is string => Boolean(value)))].sort(),
    [mentors],
  );
  const skills = useMemo(
    () => [...new Set(mentors.flatMap((mentor) => mentor.skills))].sort(),
    [mentors],
  );
  const visibleMentors = useMemo(() => {
    const query = search.trim().toLocaleLowerCase();
    return mentors.filter((mentor) => {
      if (department && mentor.department !== department) return false;
      if (skill && !mentor.skills.includes(skill)) return false;
      if (!query) return true;
      const searchable = [
        mentor.full_name,
        mentor.department,
        mentor.graduation_year?.toString(),
        mentor.company,
        mentor.job_title,
        mentor.current_professional_field,
        mentor.expertise,
        ...mentor.skills,
      ].filter(Boolean).join(" ").toLocaleLowerCase();
      return searchable.includes(query);
    });
  }, [department, mentors, search, skill]);

  async function cancelRequest(request: MentorshipRequest) {
    setError("");
    try {
      const updated = await apiRequest<MentorshipRequest>(
        `/alumni/mentorship-requests/${request.id}`,
        { method: "DELETE" },
      );
      setRequests((current) => current.map((item) => item.id === updated.id ? updated : item));
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not cancel this mentorship request.");
    }
  }

  return (
    <div className="space-y-8">
      <section>
        <p className="text-sm font-medium text-cyan-300">STUDENT SUPPORT</p>
        <h1 className="mt-2 text-3xl font-bold">Alumni Mentorship</h1>
        <p className="mt-2 max-w-3xl text-sm leading-6 text-gray-400">
          Find alumni who are available to mentor, learn about their experience, and track your requests.
        </p>
      </section>

      {error && <p role="alert" className="text-sm text-rose-300">{error}</p>}

      <section className="space-y-5">
        <div>
          <h2 className="text-xl font-semibold">Alumni directory</h2>
          <p className="mt-1 text-sm text-gray-400">Showing verified alumni who have opted in to mentorship.</p>
        </div>
        <div className="grid gap-4 rounded-2xl border border-white/10 bg-white/[0.04] p-5 md:grid-cols-3">
          <label className="text-sm text-gray-300">Search alumni
            <input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Name, company, expertise, or skill" className="mt-2 w-full rounded-xl border border-white/10 bg-[#0c1120] px-3 py-2" />
          </label>
          <label className="text-sm text-gray-300">Department / program
            <select value={department} onChange={(event) => setDepartment(event.target.value)} className="mt-2 w-full rounded-xl border border-white/10 bg-[#0c1120] px-3 py-2">
              <option value="">All departments</option>
              {departments.map((item) => <option key={item} value={item}>{item}</option>)}
            </select>
          </label>
          <label className="text-sm text-gray-300">Skill
            <select value={skill} onChange={(event) => setSkill(event.target.value)} className="mt-2 w-full rounded-xl border border-white/10 bg-[#0c1120] px-3 py-2">
              <option value="">All skills</option>
              {skills.map((item) => <option key={item} value={item}>{item}</option>)}
            </select>
          </label>
        </div>

        {!loaded && <p role="status" className="text-sm text-gray-400">Loading available alumni…</p>}
        {loaded && (
          <div className="grid gap-4 lg:grid-cols-2">
            {visibleMentors.map((mentor) => (
              <article key={mentor.user_id} className="rounded-2xl border border-white/10 bg-white/[0.035] p-5">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <h3 className="text-lg font-semibold">{mentor.full_name}</h3>
                    <p className="mt-1 text-sm text-gray-400">
                      {[mentor.job_title, mentor.company].filter(Boolean).join(" · ") || "Professional details not provided"}
                    </p>
                  </div>
                  <span className="rounded-full bg-emerald-400/10 px-3 py-1 text-xs text-emerald-300">Available to mentor</span>
                </div>
                <p className="mt-3 text-sm text-gray-400">
                  {mentor.department ?? mentor.graduation_program ?? "Department not provided"}
                  {mentor.graduation_year ? ` · Class of ${mentor.graduation_year}` : ""}
                  {mentor.current_professional_field ? ` · ${mentor.current_professional_field}` : ""}
                </p>
                {mentor.expertise && <p className="mt-3 whitespace-pre-wrap text-sm text-gray-300">{mentor.expertise}</p>}
                <div className="mt-3 flex flex-wrap gap-2">
                  {mentor.skills.map((item) => <span key={item} className="rounded-full border border-cyan-400/20 bg-cyan-400/5 px-3 py-1 text-xs text-cyan-200">{item}</span>)}
                  {!mentor.skills.length && <span className="text-xs text-gray-500">No skills listed</span>}
                </div>
                <Link href={`/dashboard/mentorship/${mentor.user_id}`} className="mt-5 inline-flex rounded-xl bg-violet-500 px-4 py-2.5 text-sm font-medium hover:bg-violet-600">
                  View profile and request mentorship
                </Link>
              </article>
            ))}
            {!visibleMentors.length && <p className="text-sm text-gray-500">No available alumni match those filters.</p>}
          </div>
        )}
      </section>

      <section className="rounded-2xl border border-white/10 bg-white/[0.04] p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-xl font-semibold">Your mentorship requests</h2>
            <p className="mt-1 text-sm text-gray-400">Statuses refresh automatically; you can also refresh manually.</p>
          </div>
          <button type="button" onClick={() => void refreshRequests()} disabled={refreshing} className="rounded-xl border border-white/10 px-4 py-2 text-sm disabled:opacity-50">
            {refreshing ? "Refreshing…" : "Refresh"}
          </button>
        </div>
        <div className="mt-4 space-y-3">
          {requests.map((request) => (
            <article key={request.id} className="flex flex-wrap items-start justify-between gap-3 rounded-xl border border-white/5 bg-[#0c1120] p-4">
              <div className="min-w-0 flex-1">
                <Link href={`/dashboard/mentorship/${request.alumni_id}`} className="font-medium hover:text-cyan-200">{request.alumni_name}</Link>
                <p className="mt-2 whitespace-pre-wrap text-sm text-gray-400">{request.message}</p>
                {request.response && <p className="mt-2 text-sm text-gray-300">Alumni response: {request.response}</p>}
              </div>
              <div className="flex items-center gap-3">
                <span className={`text-xs font-medium ${statusStyle(request.status)}`}>{request.status}</span>
                {request.status === "PENDING" && (
                  <button type="button" onClick={() => void cancelRequest(request)} className="rounded-lg border border-rose-400/30 px-3 py-1.5 text-xs text-rose-200 hover:bg-rose-400/10">
                    Cancel
                  </button>
                )}
              </div>
            </article>
          ))}
          {loaded && requests.length === 0 && <p className="text-sm text-gray-500">You have not sent a mentorship request yet.</p>}
        </div>
      </section>
    </div>
  );
}
