"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";

import {
  apiRequest,
  type Mentor,
  type MentorshipRequest,
} from "@/lib/api";

export default function AlumniMentorProfilePage() {
  const params = useParams<{ alumniId: string }>();
  const alumniId = params.alumniId;
  const [mentor, setMentor] = useState<Mentor | null>(null);
  const [requests, setRequests] = useState<MentorshipRequest[]>([]);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [loaded, setLoaded] = useState(false);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let active = true;
    Promise.all([
      apiRequest<Mentor>(`/alumni/mentors/${encodeURIComponent(alumniId)}`),
      apiRequest<MentorshipRequest[]>("/alumni/mentorship-requests?limit=100"),
    ])
      .then(([profile, ownRequests]) => {
        if (active) {
          setMentor(profile);
          setRequests(ownRequests);
        }
      })
      .catch((reason: unknown) => {
        if (active) setError(reason instanceof Error ? reason.message : "Could not load this alumni profile.");
      })
      .finally(() => {
        if (active) setLoaded(true);
      });
    const poll = window.setInterval(() => {
      void apiRequest<MentorshipRequest[]>("/alumni/mentorship-requests?limit=100")
        .then((ownRequests) => {
          if (active) setRequests(ownRequests);
        })
        .catch((reason: unknown) => {
          if (active) setError(reason instanceof Error ? reason.message : "Could not refresh mentorship status.");
        });
    }, 10000);
    const refreshOnFocus = () => {
      void apiRequest<MentorshipRequest[]>("/alumni/mentorship-requests?limit=100")
        .then((ownRequests) => {
          if (active) setRequests(ownRequests);
        })
        .catch((reason: unknown) => {
          if (active) setError(reason instanceof Error ? reason.message : "Could not refresh mentorship status.");
        });
    };
    window.addEventListener("focus", refreshOnFocus);
    return () => {
      active = false;
      window.clearInterval(poll);
      window.removeEventListener("focus", refreshOnFocus);
    };
  }, [alumniId]);

  const activeRequest = requests.find(
    (request) => request.alumni_id === alumniId && ["PENDING", "ACCEPTED"].includes(request.status),
  );

  async function submitRequest(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!mentor || !message.trim()) {
      setError("Add a message explaining what mentorship you are looking for.");
      return;
    }
    setSaving(true);
    setError("");
    setNotice("");
    try {
      const created = await apiRequest<MentorshipRequest>("/alumni/mentorship-requests", {
        method: "POST",
        body: JSON.stringify({ alumni_id: mentor.user_id, message: message.trim() }),
      });
      setRequests((current) => [created, ...current]);
      setMessage("");
      setNotice("Mentorship request sent. Its status will update here when the alumni responds.");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not send this mentorship request.");
    } finally {
      setSaving(false);
    }
  }

  async function cancelRequest(request: MentorshipRequest) {
    setError("");
    try {
      const updated = await apiRequest<MentorshipRequest>(
        `/alumni/mentorship-requests/${request.id}`,
        { method: "DELETE" },
      );
      setRequests((current) => current.map((item) => item.id === updated.id ? updated : item));
      setNotice("Mentorship request cancelled.");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not cancel this mentorship request.");
    }
  }

  if (!loaded) {
    return <p role="status" className="text-sm text-gray-400">Loading alumni profile…</p>;
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <Link href="/dashboard/mentorship" className="text-sm text-cyan-300 hover:text-cyan-200">← Alumni directory</Link>
      {error && <p role="alert" className="text-sm text-rose-300">{error}</p>}
      {notice && <p role="status" className="text-sm text-emerald-300">{notice}</p>}
      {!mentor ? (
        <section className="rounded-2xl border border-white/10 p-6">
          <h1 className="text-xl font-semibold">Alumni profile unavailable</h1>
          <p className="mt-2 text-sm text-gray-400">This alumni member is not currently listed as available for mentorship.</p>
        </section>
      ) : (
        <>
          <section className="rounded-2xl border border-white/10 bg-white/[0.04] p-6">
            <p className="text-sm font-medium text-cyan-300">ALUMNI MENTOR PROFILE</p>
            <h1 className="mt-2 text-3xl font-bold">{mentor.full_name}</h1>
            <p className="mt-2 text-gray-300">
              {[mentor.job_title, mentor.company].filter(Boolean).join(" · ") || "Professional details not provided"}
            </p>
            <div className="mt-5 grid gap-4 sm:grid-cols-2">
              <div className="rounded-xl border border-white/10 p-4">
                <p className="text-xs text-gray-500">Department / program</p>
                <p className="mt-2 text-sm">{mentor.department ?? mentor.graduation_program ?? "Not provided"}</p>
              </div>
              <div className="rounded-xl border border-white/10 p-4">
                <p className="text-xs text-gray-500">Graduation year</p>
                <p className="mt-2 text-sm">{mentor.graduation_year ?? "Not provided"}</p>
              </div>
              <div className="rounded-xl border border-white/10 p-4">
                <p className="text-xs text-gray-500">Current field</p>
                <p className="mt-2 text-sm">{mentor.current_professional_field ?? "Not provided"}</p>
              </div>
              <div className="rounded-xl border border-white/10 p-4">
                <p className="text-xs text-gray-500">Company and designation</p>
                <p className="mt-2 text-sm">{[mentor.company, mentor.job_title].filter(Boolean).join(" · ") || "Not provided"}</p>
              </div>
            </div>
            {mentor.expertise && (
              <div className="mt-5">
                <h2 className="font-semibold">Expertise and experience</h2>
                <p className="mt-2 whitespace-pre-wrap text-sm leading-6 text-gray-300">{mentor.expertise}</p>
              </div>
            )}
            {mentor.bio && <p className="mt-5 whitespace-pre-wrap text-sm leading-6 text-gray-400">{mentor.bio}</p>}
            <div className="mt-5">
              <h2 className="font-semibold">Skills</h2>
              <div className="mt-3 flex flex-wrap gap-2">
                {mentor.skills.map((skill) => <span key={skill} className="rounded-full border border-cyan-400/20 bg-cyan-400/5 px-3 py-1.5 text-sm text-cyan-200">{skill}</span>)}
                {!mentor.skills.length && <p className="text-sm text-gray-500">No skills listed.</p>}
              </div>
            </div>
          </section>

          <section className="rounded-2xl border border-white/10 bg-white/[0.04] p-6">
            <h2 className="text-xl font-semibold">Request mentorship</h2>
            {activeRequest ? (
              <div className="mt-4 rounded-xl border border-white/10 bg-[#0c1120] p-4">
                <div className="flex flex-wrap justify-between gap-3">
                  <p className="text-sm text-gray-300">Your request status</p>
                  <span className={`text-xs font-medium ${activeRequest.status === "ACCEPTED" ? "text-emerald-300" : "text-amber-200"}`}>{activeRequest.status}</span>
                </div>
                <p className="mt-3 whitespace-pre-wrap text-sm text-gray-400">{activeRequest.message}</p>
                {activeRequest.status === "PENDING" && (
                  <button type="button" onClick={() => void cancelRequest(activeRequest)} className="mt-4 rounded-lg border border-rose-400/30 px-3 py-2 text-xs text-rose-200">
                    Cancel request
                  </button>
                )}
              </div>
            ) : (
              <form className="mt-4 space-y-4" onSubmit={(event) => void submitRequest(event)}>
                <label className="block text-sm text-gray-300">Why are you seeking mentorship?
                  <textarea required value={message} onChange={(event) => setMessage(event.target.value)} maxLength={3000} minLength={1} rows={5} placeholder="Share your goals, questions, and what you hope to learn from this alumni mentor." className="mt-2 w-full rounded-xl border border-white/10 bg-[#0c1120] px-4 py-3" />
                </label>
                <button type="submit" disabled={saving || !message.trim()} className="rounded-xl bg-violet-500 px-5 py-3 text-sm font-medium disabled:opacity-50">
                  {saving ? "Sending…" : "Send mentorship request"}
                </button>
              </form>
            )}
          </section>
        </>
      )}
    </div>
  );
}
