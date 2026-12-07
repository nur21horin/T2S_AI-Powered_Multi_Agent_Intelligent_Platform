"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { type FormEvent, useCallback, useEffect, useState } from "react";

import {
  apiRequest,
  ApiError,
  type AlumniDashboardStats,
  type CareerGuidance,
  type MentorshipRequest,
  type NamedItem,
  type Opportunity,
  type Profile,
} from "@/lib/api";

type GuidanceTopic =
  | "CAREER_ADVICE"
  | "INTERVIEW_PREPARATION"
  | "CV_GUIDANCE"
  | "PORTFOLIO_GUIDANCE";

type OpportunityDraft = {
  id?: string;
  title: string;
  description: string;
  opportunity_type: string;
  organization: string;
  location: string;
  application_url: string;
  deadline: string;
};

type GuidanceDraft = {
  id?: string;
  title: string;
  content: string;
  topic: GuidanceTopic;
};

type AlumniWorkspaceData = {
  profile: Profile | null;
  stats: AlumniDashboardStats;
  opportunities: Opportunity[];
  requests: MentorshipRequest[];
  guidance: CareerGuidance[];
  skills: NamedItem[];
};

const EMPTY_OPPORTUNITY: OpportunityDraft = {
  title: "",
  description: "",
  opportunity_type: "INTERNSHIP",
  organization: "",
  location: "",
  application_url: "",
  deadline: "",
};

const EMPTY_GUIDANCE: GuidanceDraft = {
  title: "",
  content: "",
  topic: "CAREER_ADVICE",
};

const AI_PROMPTS = [
  "Draft a job description for the role below. Use placeholders for missing company, pay, dates, eligibility, and application details; this must remain an unapproved draft.",
  "Draft an internship announcement using only the facts I provide. Mark missing details with clear placeholders and do not imply this is published.",
  "Give practical career guidance for students entering my field.",
  "Help me prepare a CV using only the experience and skills I provide. Mark suggested wording and ask for missing facts.",
  "Create an interview-preparation plan for an entry-level role in my field.",
];

export default function AlumniDashboard() {
  const router = useRouter();
  const [profile, setProfile] = useState<Profile | null>(null);
  const [stats, setStats] = useState<AlumniDashboardStats | null>(null);
  const [opportunities, setOpportunities] = useState<Opportunity[]>([]);
  const [requests, setRequests] = useState<MentorshipRequest[]>([]);
  const [guidance, setGuidance] = useState<CareerGuidance[]>([]);
  const [skills, setSkills] = useState<NamedItem[]>([]);
  const [newSkill, setNewSkill] = useState("");
  const [profileDraft, setProfileDraft] = useState({
    graduation_program: "",
    graduation_year: "",
    company: "",
    job_title: "",
    current_professional_field: "",
    professional_background: "",
    experience_years: "",
    bio: "",
    linkedin_url: "",
    github_url: "",
    mentorship_available: false,
  });
  const [opportunityDraft, setOpportunityDraft] = useState<OpportunityDraft>(EMPTY_OPPORTUNITY);
  const [guidanceDraft, setGuidanceDraft] = useState<GuidanceDraft>(EMPTY_GUIDANCE);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const loadWorkspace = useCallback(async (): Promise<AlumniWorkspaceData> => {
    const profileRequest = apiRequest<Profile>("/profiles/me").catch((reason: unknown) => {
      if (reason instanceof ApiError && reason.status === 404) return null;
      throw reason;
    });
    const [profile, stats, opportunities, requests, guidance, skills] =
      await Promise.all([
        profileRequest,
        apiRequest<AlumniDashboardStats>("/alumni/dashboard"),
        apiRequest<Opportunity[]>("/opportunities/owned?limit=100"),
        apiRequest<MentorshipRequest[]>("/alumni/mentorship-requests?limit=100"),
        apiRequest<CareerGuidance[]>("/alumni/guidance?limit=100"),
        apiRequest<NamedItem[]>("/profiles/me/skills"),
      ]);
    return { profile, stats, opportunities, requests, guidance, skills };
  }, []);

  const applyWorkspace = useCallback((workspace: AlumniWorkspaceData) => {
    setProfile(workspace.profile);
    setStats(workspace.stats);
    setOpportunities(workspace.opportunities);
    setRequests(workspace.requests);
    setGuidance(workspace.guidance);
    setSkills(workspace.skills);
    if (workspace.profile) {
      setProfileDraft({
        graduation_program: workspace.profile.graduation_program ?? "",
        graduation_year: workspace.profile.graduation_year?.toString() ?? "",
        company: workspace.profile.company ?? "",
        job_title: workspace.profile.job_title ?? "",
        current_professional_field: workspace.profile.current_professional_field ?? "",
        professional_background: workspace.profile.professional_background ?? "",
        experience_years: workspace.profile.experience_years?.toString() ?? "",
        bio: workspace.profile.bio ?? "",
        linkedin_url: workspace.profile.linkedin_url ?? "",
        github_url: workspace.profile.github_url ?? "",
        mentorship_available: workspace.profile.mentorship_available ?? false,
      });
    }
  }, []);

  const refresh = useCallback(async () => {
    applyWorkspace(await loadWorkspace());
  }, [applyWorkspace, loadWorkspace]);

  useEffect(() => {
    let active = true;
    loadWorkspace()
      .then((workspace) => {
        if (active) applyWorkspace(workspace);
      })
      .catch((reason: unknown) =>
        active && setError(reason instanceof Error ? reason.message : "Could not load the alumni workspace."),
      )
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => { active = false; };
  }, [applyWorkspace, loadWorkspace]);

  async function saveProfile(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setError("");
    setNotice("");
    const numberOrNull = (value: string) => value.trim() ? Number(value) : null;
    try {
      const updated = await apiRequest<Profile>("/profiles/me", {
        method: "PUT",
        body: JSON.stringify({
          graduation_program: profileDraft.graduation_program || null,
          graduation_year: numberOrNull(profileDraft.graduation_year),
          company: profileDraft.company || null,
          job_title: profileDraft.job_title || null,
          current_professional_field: profileDraft.current_professional_field || null,
          professional_background: profileDraft.professional_background || null,
          experience_years: numberOrNull(profileDraft.experience_years),
          bio: profileDraft.bio || null,
          linkedin_url: profileDraft.linkedin_url || null,
          github_url: profileDraft.github_url || null,
          mentorship_available: profileDraft.mentorship_available,
        }),
      });
      setProfile(updated);
      setNotice("Alumni profile saved.");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not save your profile.");
    } finally {
      setSaving(false);
    }
  }

  async function addSkill() {
    const name = newSkill.trim();
    if (!name) return;
    setError("");
    setNotice("");
    try {
      await apiRequest<NamedItem[]>("/profiles/me/skills", {
        method: "PUT",
        body: JSON.stringify({ names: [name] }),
      });
      setSkills(await apiRequest<NamedItem[]>("/profiles/me/skills"));
      setNewSkill("");
      setNotice("Skill added to your profile.");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not add the skill.");
    }
  }

  async function removeSkill(skill: NamedItem) {
    setError("");
    setNotice("");
    try {
      await apiRequest(`/profiles/me/skills/${skill.id}`, { method: "DELETE" });
      setSkills((current) => current.filter((item) => item.id !== skill.id));
      setNotice("Skill removed from your profile.");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not remove the skill.");
    }
  }

  async function saveOpportunity(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setError("");
    setNotice("");
    const payload = {
      title: opportunityDraft.title,
      description: opportunityDraft.description,
      opportunity_type: opportunityDraft.opportunity_type,
      organization: opportunityDraft.organization,
      location: opportunityDraft.location || null,
      application_url: opportunityDraft.application_url || null,
      deadline: opportunityDraft.deadline
        ? new Date(opportunityDraft.deadline).toISOString()
        : null,
    };
    try {
      await apiRequest(
        opportunityDraft.id
          ? `/opportunities/${opportunityDraft.id}`
          : "/opportunities",
        {
          method: opportunityDraft.id ? "PATCH" : "POST",
          body: JSON.stringify(payload),
        },
      );
      setOpportunityDraft(EMPTY_OPPORTUNITY);
      await refresh();
      setNotice(opportunityDraft.id ? "Opportunity updated." : "Opportunity created as a draft.");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not save the opportunity.");
    } finally {
      setSaving(false);
    }
  }

  async function opportunityAction(item: Opportunity, action: "publish" | "close" | "archive") {
    if (action === "archive" && !window.confirm(
      "Remove this opportunity from student listings? It will be archived so application history is preserved.",
    )) return;
    setError("");
    setNotice("");
    try {
      await apiRequest(`/opportunities/${item.id}/${action}`, { method: "POST" });
      await refresh();
      setNotice(action === "archive" ? "Opportunity removed from student listings." : `Opportunity ${action}ed.`);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not update the opportunity.");
    }
  }

  async function saveGuidance(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setError("");
    setNotice("");
    try {
      await apiRequest(
        guidanceDraft.id ? `/alumni/guidance/${guidanceDraft.id}` : "/alumni/guidance",
        {
          method: guidanceDraft.id ? "PATCH" : "POST",
          body: JSON.stringify({
            title: guidanceDraft.title,
            content: guidanceDraft.content,
            topic: guidanceDraft.topic,
          }),
        },
      );
      setGuidanceDraft(EMPTY_GUIDANCE);
      await refresh();
      setNotice(guidanceDraft.id ? "Career guidance updated as a draft." : "Career guidance saved as a draft.");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not save career guidance.");
    } finally {
      setSaving(false);
    }
  }

  async function guidanceAction(item: CareerGuidance, action: "publish" | "delete") {
    if (action === "delete" && !window.confirm("Delete this career guidance post?")) return;
    setError("");
    setNotice("");
    try {
      await apiRequest(`/alumni/guidance/${item.id}${action === "publish" ? "/publish" : ""}`, {
        method: action === "publish" ? "POST" : "DELETE",
      });
      await refresh();
      setNotice(action === "publish" ? "Career guidance published." : "Career guidance deleted.");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not update career guidance.");
    }
  }

  async function decideRequest(request: MentorshipRequest, decision: "accept" | "reject") {
    setError("");
    setNotice("");
    try {
      await apiRequest(`/alumni/mentorship-requests/${request.id}/${decision}`, { method: "POST" });
      await refresh();
      setNotice(`Mentorship request ${decision}ed.`);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not update the mentorship request.");
    }
  }

  function openAssistant(prompt: string) {
    window.sessionStorage.setItem("t2s_ai_initial_prompt", prompt);
    router.push("/dashboard/ai");
  }

  const statsCards = [
    { label: "Total opportunities", value: stats?.total_opportunities ?? "—" },
    { label: "Active opportunities", value: stats?.active_opportunities ?? "—" },
    { label: "Mentorship requests", value: stats?.mentorship_requests ?? "—" },
    { label: "Pending requests", value: stats?.pending_requests ?? "—" },
    { label: "Published guidance", value: stats?.published_guidance ?? "—" },
  ];

  return (
    <div className="space-y-8">
      <section>
<<<<<<< HEAD
        <p className="text-sm font-medium text-cyan-300">ALUMNI WORKSPACE</p>
=======
        <p className="text-sm font-medium text-teal-300">
          ALUMNI WORKSPACE
        </p>
>>>>>>> origin/main
        <h1 className="mt-2 text-3xl font-bold">Welcome to your alumni hub</h1>
        <p className="mt-2 max-w-3xl text-gray-400">
          Update your professional profile, manage opportunities, share career guidance, and mentor students.
        </p>
      </section>

      {error && <p role="alert" className="text-sm text-rose-300">{error}</p>}
      {notice && <p role="status" className="text-sm text-emerald-300">{notice}</p>}
      {loading && <p role="status" className="text-sm text-gray-400">Loading alumni workspace…</p>}

      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
        {statsCards.map((item) => (
          <div key={item.label} className="rounded-2xl border border-white/10 bg-white/[0.04] p-5">
            <p className="text-sm text-gray-400">{item.label}</p>
            <p className="mt-3 text-3xl font-bold">{item.value}</p>
          </div>
        ))}
      </section>

<<<<<<< HEAD
      <div className="grid gap-8 xl:grid-cols-2">
        <section id="alumni-profile" className="rounded-2xl border border-white/10 bg-white/[0.04] p-6">
          <h2 className="text-xl font-semibold">Alumni profile</h2>
          <p className="mt-1 text-sm text-gray-400">Education, current role, experience, skills, and professional links.</p>
          <form className="mt-5 grid gap-4 sm:grid-cols-2" onSubmit={(event) => void saveProfile(event)}>
            <label className="text-sm text-gray-300">Education / program
              <input value={profileDraft.graduation_program} onChange={(event) => setProfileDraft({ ...profileDraft, graduation_program: event.target.value })} maxLength={120} className="mt-2 w-full rounded-xl border border-white/10 bg-[#0c1120] px-3 py-2" />
            </label>
            <label className="text-sm text-gray-300">Graduation year
              <input type="number" min="1900" max="2200" value={profileDraft.graduation_year} onChange={(event) => setProfileDraft({ ...profileDraft, graduation_year: event.target.value })} className="mt-2 w-full rounded-xl border border-white/10 bg-[#0c1120] px-3 py-2" />
            </label>
            <label className="text-sm text-gray-300">Company
              <input value={profileDraft.company} onChange={(event) => setProfileDraft({ ...profileDraft, company: event.target.value })} maxLength={160} className="mt-2 w-full rounded-xl border border-white/10 bg-[#0c1120] px-3 py-2" />
            </label>
            <label className="text-sm text-gray-300">Designation
              <input value={profileDraft.job_title} onChange={(event) => setProfileDraft({ ...profileDraft, job_title: event.target.value })} maxLength={120} className="mt-2 w-full rounded-xl border border-white/10 bg-[#0c1120] px-3 py-2" />
            </label>
            <label className="text-sm text-gray-300">Professional field
              <input value={profileDraft.current_professional_field} onChange={(event) => setProfileDraft({ ...profileDraft, current_professional_field: event.target.value })} maxLength={120} className="mt-2 w-full rounded-xl border border-white/10 bg-[#0c1120] px-3 py-2" />
            </label>
            <label className="text-sm text-gray-300">Experience (years)
              <input type="number" min="0" max="80" value={profileDraft.experience_years} onChange={(event) => setProfileDraft({ ...profileDraft, experience_years: event.target.value })} className="mt-2 w-full rounded-xl border border-white/10 bg-[#0c1120] px-3 py-2" />
            </label>
            <label className="text-sm text-gray-300">LinkedIn URL
              <input type="url" value={profileDraft.linkedin_url} onChange={(event) => setProfileDraft({ ...profileDraft, linkedin_url: event.target.value })} maxLength={2048} className="mt-2 w-full rounded-xl border border-white/10 bg-[#0c1120] px-3 py-2" />
            </label>
            <label className="text-sm text-gray-300">GitHub URL
              <input type="url" value={profileDraft.github_url} onChange={(event) => setProfileDraft({ ...profileDraft, github_url: event.target.value })} maxLength={2048} className="mt-2 w-full rounded-xl border border-white/10 bg-[#0c1120] px-3 py-2" />
            </label>
            <label className="text-sm text-gray-300 sm:col-span-2">Experience and professional background
              <textarea value={profileDraft.professional_background} onChange={(event) => setProfileDraft({ ...profileDraft, professional_background: event.target.value })} maxLength={5000} rows={3} className="mt-2 w-full rounded-xl border border-white/10 bg-[#0c1120] px-3 py-2" />
            </label>
            <label className="text-sm text-gray-300 sm:col-span-2">Bio
              <textarea value={profileDraft.bio} onChange={(event) => setProfileDraft({ ...profileDraft, bio: event.target.value })} maxLength={5000} rows={3} className="mt-2 w-full rounded-xl border border-white/10 bg-[#0c1120] px-3 py-2" />
            </label>
            <label className="flex items-center gap-3 text-sm text-gray-300 sm:col-span-2">
              <input type="checkbox" checked={profileDraft.mentorship_available} onChange={(event) => setProfileDraft({ ...profileDraft, mentorship_available: event.target.checked })} />
              Show me as available for student mentorship requests
            </label>
            <button disabled={saving} className="rounded-xl bg-violet-500 px-4 py-3 text-sm font-medium disabled:opacity-50 sm:col-span-2">
              {saving ? "Saving…" : "Save alumni profile"}
            </button>
          </form>
          <div className="mt-6 border-t border-white/10 pt-5">
            <h3 className="font-medium">Skills</h3>
            <form
              className="mt-3 flex flex-col gap-3 sm:flex-row"
              onSubmit={(event) => {
                event.preventDefault();
                void addSkill();
              }}
            >
              <input
                value={newSkill}
                onChange={(event) => setNewSkill(event.target.value)}
                maxLength={80}
                placeholder="Add a professional skill"
                aria-label="Add a professional skill"
                className="min-w-0 flex-1 rounded-xl border border-white/10 bg-[#0c1120] px-3 py-2 text-sm"
              />
              <button type="submit" className="rounded-xl border border-cyan-400/30 px-4 py-2 text-sm text-cyan-200">
                Add skill
              </button>
            </form>
            <div className="mt-3 flex flex-wrap gap-2">
              {skills.map((skill) => (
                <span key={skill.id} className="flex items-center gap-2 rounded-lg border border-cyan-400/20 bg-cyan-400/10 px-3 py-1.5 text-sm text-cyan-200">
                  {skill.name}
                  <button type="button" onClick={() => void removeSkill(skill)} aria-label={`Remove ${skill.name}`} className="text-gray-400 hover:text-rose-300">
                    ×
                  </button>
                </span>
              ))}
              {skills.length === 0 && <p className="text-sm text-gray-500">No skills added yet.</p>}
            </div>
=======
      <section className="rounded-2xl border border-white/10 bg-white/[0.04] p-6">
        <h2 className="text-xl font-semibold">Ways to get involved</h2>

        <div className="mt-5 grid gap-4 sm:grid-cols-2">
          <div className="rounded-xl border border-white/5 bg-[#073b36] p-5">
            <h3 className="font-semibold">Mentor students</h3>
            <p className="mt-2 text-sm text-gray-400">
              Share practical advice and help students develop their skills.
            </p>
>>>>>>> origin/main
          </div>
          {profile?.linkedin_url && <a className="mt-4 mr-4 inline-block text-sm text-cyan-300" href={profile.linkedin_url} target="_blank" rel="noreferrer">LinkedIn ↗</a>}
          {profile?.github_url && <a className="mt-4 inline-block text-sm text-cyan-300" href={profile.github_url} target="_blank" rel="noreferrer">GitHub ↗</a>}
        </section>

<<<<<<< HEAD
        <section id="opportunities" className="rounded-2xl border border-white/10 bg-white/[0.04] p-6">
          <h2 className="text-xl font-semibold">Job and internship management</h2>
          <p className="mt-1 text-sm text-gray-400">Draft, publish, edit, close, or archive opportunities. Archived listings preserve application history.</p>
          <form className="mt-5 grid gap-4 sm:grid-cols-2" onSubmit={(event) => void saveOpportunity(event)}>
            <label className="text-sm text-gray-300">Title
              <input required value={opportunityDraft.title} onChange={(event) => setOpportunityDraft({ ...opportunityDraft, title: event.target.value })} maxLength={160} className="mt-2 w-full rounded-xl border border-white/10 bg-[#0c1120] px-3 py-2" />
            </label>
            <label className="text-sm text-gray-300">Type
              <select value={opportunityDraft.opportunity_type} onChange={(event) => setOpportunityDraft({ ...opportunityDraft, opportunity_type: event.target.value })} className="mt-2 w-full rounded-xl border border-white/10 bg-[#0c1120] px-3 py-2">
                {["JOB", "INTERNSHIP", "RESEARCH", "MENTORSHIP"].map((item) => <option key={item}>{item}</option>)}
              </select>
            </label>
            <label className="text-sm text-gray-300">Organization
              <input required value={opportunityDraft.organization} onChange={(event) => setOpportunityDraft({ ...opportunityDraft, organization: event.target.value })} maxLength={160} className="mt-2 w-full rounded-xl border border-white/10 bg-[#0c1120] px-3 py-2" />
            </label>
            <label className="text-sm text-gray-300">Location
              <input value={opportunityDraft.location} onChange={(event) => setOpportunityDraft({ ...opportunityDraft, location: event.target.value })} maxLength={160} className="mt-2 w-full rounded-xl border border-white/10 bg-[#0c1120] px-3 py-2" />
            </label>
            <label className="text-sm text-gray-300">Application URL (optional)
              <input type="url" value={opportunityDraft.application_url} onChange={(event) => setOpportunityDraft({ ...opportunityDraft, application_url: event.target.value })} className="mt-2 w-full rounded-xl border border-white/10 bg-[#0c1120] px-3 py-2" />
            </label>
            <label className="text-sm text-gray-300">Deadline (optional)
              <input type="datetime-local" value={opportunityDraft.deadline} onChange={(event) => setOpportunityDraft({ ...opportunityDraft, deadline: event.target.value })} className="mt-2 w-full rounded-xl border border-white/10 bg-[#0c1120] px-3 py-2" />
            </label>
            <label className="text-sm text-gray-300 sm:col-span-2">Description, eligibility, and required skills
              <textarea required value={opportunityDraft.description} onChange={(event) => setOpportunityDraft({ ...opportunityDraft, description: event.target.value })} maxLength={10000} rows={4} className="mt-2 w-full rounded-xl border border-white/10 bg-[#0c1120] px-3 py-2" />
            </label>
            <div className="flex gap-3 sm:col-span-2">
              <button disabled={saving} className="rounded-xl bg-violet-500 px-4 py-3 text-sm font-medium disabled:opacity-50">{opportunityDraft.id ? "Save changes" : "Create draft"}</button>
              {opportunityDraft.id && <button type="button" onClick={() => setOpportunityDraft(EMPTY_OPPORTUNITY)} className="rounded-xl border border-white/10 px-4 py-3 text-sm">Cancel edit</button>}
            </div>
          </form>
          <div className="mt-6 space-y-3">
            {opportunities.map((item) => (
              <article key={item.id} className="rounded-xl border border-white/10 bg-[#0c1120] p-4">
                <div className="flex flex-wrap justify-between gap-2">
                  <h3 className="font-semibold">{item.title}</h3>
                  <span className="text-xs text-cyan-300">{item.status}</span>
                </div>
                <p className="mt-1 text-sm text-gray-400">{item.organization} · {item.opportunity_type}</p>
                <p className="mt-3 whitespace-pre-wrap text-sm text-gray-400">{item.description}</p>
                <div className="mt-3 flex flex-wrap gap-2">
                  {item.status !== "CLOSED" && item.status !== "ARCHIVED" && <button onClick={() => setOpportunityDraft({ ...item, location: item.location ?? "", application_url: item.application_url ?? "", deadline: item.deadline ? new Date(item.deadline).toISOString().slice(0, 16) : "" })} className="rounded-lg border border-white/10 px-3 py-2 text-xs">Edit</button>}
                  {item.status === "DRAFT" && <button onClick={() => void opportunityAction(item, "publish")} className="rounded-lg border border-emerald-400/30 px-3 py-2 text-xs text-emerald-300">Publish</button>}
                  {item.status === "PUBLISHED" && <button onClick={() => void opportunityAction(item, "close")} className="rounded-lg border border-amber-400/30 px-3 py-2 text-xs text-amber-200">Close</button>}
                  {item.status !== "ARCHIVED" && <button onClick={() => void opportunityAction(item, "archive")} className="rounded-lg border border-rose-400/30 px-3 py-2 text-xs text-rose-200">Delete (archive)</button>}
                </div>
              </article>
            ))}
            {opportunities.length === 0 && <p className="text-sm text-gray-500">No opportunities yet.</p>}
=======
          <div className="rounded-xl border border-white/5 bg-[#073b36] p-5">
            <h3 className="font-semibold">Share opportunities</h3>
            <p className="mt-2 text-sm text-gray-400">
              Help students discover internships, projects, and career paths.
            </p>
>>>>>>> origin/main
          </div>
        </section>
      </div>

      <div className="grid gap-8 xl:grid-cols-2">
        <section id="mentorship" className="rounded-2xl border border-white/10 bg-white/[0.04] p-6">
          <h2 className="text-xl font-semibold">Mentorship requests</h2>
          <p className="mt-1 text-sm text-gray-400">Requests are visible only to the student and the addressed alumni.</p>
          <div className="mt-5 space-y-3">
            {requests.map((item) => (
              <article key={item.id} className="rounded-xl border border-white/10 bg-[#0c1120] p-4">
                <div className="flex flex-wrap justify-between gap-2">
                  <h3 className="font-medium">{item.student_name}</h3>
                  <span className="text-xs text-cyan-300">{item.status}</span>
                </div>
                <p className="mt-3 text-sm text-gray-300">{item.message}</p>
                {item.status === "PENDING" && <div className="mt-3 flex gap-2">
                  <button onClick={() => void decideRequest(item, "accept")} className="rounded-lg bg-emerald-600/80 px-3 py-2 text-xs">Accept</button>
                  <button onClick={() => void decideRequest(item, "reject")} className="rounded-lg border border-rose-400/30 px-3 py-2 text-xs text-rose-200">Reject</button>
                </div>}
              </article>
            ))}
            {requests.length === 0 && <p className="text-sm text-gray-500">No mentorship requests yet.</p>}
          </div>
        </section>

        <section id="guidance" className="rounded-2xl border border-white/10 bg-white/[0.04] p-6">
          <h2 className="text-xl font-semibold">Career guidance</h2>
          <p className="mt-1 text-sm text-gray-400">Publish career advice, interview preparation, CV guidance, or portfolio guidance for students.</p>
          <form className="mt-5 space-y-4" onSubmit={(event) => void saveGuidance(event)}>
            <input required placeholder="Guidance title" value={guidanceDraft.title} onChange={(event) => setGuidanceDraft({ ...guidanceDraft, title: event.target.value })} maxLength={160} className="w-full rounded-xl border border-white/10 bg-[#0c1120] px-3 py-2 text-sm" />
            <select value={guidanceDraft.topic} onChange={(event) => setGuidanceDraft({ ...guidanceDraft, topic: event.target.value as GuidanceTopic })} className="w-full rounded-xl border border-white/10 bg-[#0c1120] px-3 py-2 text-sm">
              <option value="CAREER_ADVICE">Career advice</option>
              <option value="INTERVIEW_PREPARATION">Interview preparation</option>
              <option value="CV_GUIDANCE">CV guidance</option>
              <option value="PORTFOLIO_GUIDANCE">Portfolio guidance</option>
            </select>
            <textarea required placeholder="Write guidance for students…" value={guidanceDraft.content} onChange={(event) => setGuidanceDraft({ ...guidanceDraft, content: event.target.value })} maxLength={10000} rows={4} className="w-full rounded-xl border border-white/10 bg-[#0c1120] px-3 py-2 text-sm" />
            <div className="flex gap-3">
              <button disabled={saving} className="rounded-xl bg-violet-500 px-4 py-3 text-sm">{guidanceDraft.id ? "Save as draft" : "Save guidance draft"}</button>
              {guidanceDraft.id && <button type="button" onClick={() => setGuidanceDraft(EMPTY_GUIDANCE)} className="rounded-xl border border-white/10 px-4 py-3 text-sm">Cancel edit</button>}
            </div>
          </form>
          <div className="mt-6 space-y-3">
            {guidance.map((item) => (
              <article key={item.id} className="rounded-xl border border-white/10 bg-[#0c1120] p-4">
                <div className="flex flex-wrap justify-between gap-2">
                  <h3 className="font-medium">{item.title}</h3>
                  <span className="text-xs text-cyan-300">{item.status}</span>
                </div>
                <p className="mt-1 text-xs text-gray-500">{item.topic.replaceAll("_", " ")}</p>
                <p className="mt-3 whitespace-pre-wrap text-sm text-gray-400">{item.content}</p>
                <div className="mt-3 flex gap-2">
                  <button onClick={() => setGuidanceDraft({ id: item.id, title: item.title, content: item.content, topic: item.topic as GuidanceTopic })} className="rounded-lg border border-white/10 px-3 py-2 text-xs">Edit</button>
                  {item.status === "DRAFT" && <button onClick={() => void guidanceAction(item, "publish")} className="rounded-lg border border-emerald-400/30 px-3 py-2 text-xs text-emerald-300">Publish</button>}
                  <button onClick={() => void guidanceAction(item, "delete")} className="rounded-lg border border-rose-400/30 px-3 py-2 text-xs text-rose-200">Delete</button>
                </div>
              </article>
            ))}
            {guidance.length === 0 && <p className="text-sm text-gray-500">No guidance posts yet.</p>}
          </div>
        </section>
      </div>

      <section className="rounded-2xl border border-violet-400/20 bg-violet-400/[0.04] p-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="text-xl font-semibold">Alumni AI Assistant</h2>
            <p className="mt-1 text-sm text-gray-400">Drafting uses the existing CareerAgent. Drafts are not published or saved automatically.</p>
          </div>
          <Link href="/dashboard/ai" className="rounded-xl border border-violet-300/30 px-4 py-3 text-sm text-violet-200">Open AI Assistant →</Link>
        </div>
        <div className="mt-5 flex flex-wrap gap-2">
          {AI_PROMPTS.map((prompt, index) => (
            <button key={prompt} onClick={() => openAssistant(prompt)} className="rounded-full border border-white/10 px-3 py-2 text-left text-xs text-gray-300 hover:border-violet-400/40">
              {["Draft a job description", "Draft an internship announcement", "Career guidance", "CV preparation", "Interview preparation"][index]}
            </button>
          ))}
        </div>
      </section>

<<<<<<< HEAD
      <Link href="/dashboard/alumni/leaderboard" className="block rounded-2xl border border-white/10 p-6 transition hover:border-cyan-400/50">
        <h2 className="text-xl font-semibold">Student Leaderboard →</h2>
        <p className="mt-2 text-sm text-gray-400">Explore opt-in student rankings, filters, and detailed student portfolios.</p>
=======
      <Link
        href="/dashboard/career"
        className="block rounded-2xl border border-white/10 p-5 transition hover:border-teal-400/50"
      >
        <h2 className="font-semibold">Career Hub →</h2>
        <p className="mt-2 text-sm text-gray-400">
          Explore career resources and opportunities.
        </p>
>>>>>>> origin/main
      </Link>
    </div>
  );
}
