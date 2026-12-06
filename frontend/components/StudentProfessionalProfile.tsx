"use client";

import Link from "next/link";
import { type FormEvent, useEffect, useState } from "react";

import {
  apiRequest,
  type NamedItem,
  type Profile,
  type ProfileExperience,
  type ProfilePortfolioRecord,
  type ProfilePublication,
  type ProfileSkill,
  type Project,
  type User,
} from "@/lib/api";

type ExperienceForm = {
  experience_type: ProfileExperience["experience_type"];
  organization: string;
  position: string;
  employment_type: ProfileExperience["employment_type"];
  start_date: string;
  end_date: string;
  description: string;
};

type PublicationForm = {
  title: string;
  research_project: string;
  doi: string;
  venue: string;
  published_at: string;
  url: string;
};

type RecordForm = {
  record_type: ProfilePortfolioRecord["record_type"];
  title: string;
  issuing_organization: string;
  credential_url: string;
  occurred_at: string;
  description: string;
};

type ProjectForm = {
  title: string;
  description: string;
  project_type: string;
  technologies: string;
  github_url: string;
  live_demo_url: string;
  image_url: string;
  contributors: string;
  visibility: "PUBLIC" | "PRIVATE";
  status: "DRAFT" | "ACTIVE" | "COMPLETED";
};

const emptyExperience: ExperienceForm = {
  experience_type: "internship",
  organization: "",
  position: "",
  employment_type: "internship",
  start_date: "",
  end_date: "",
  description: "",
};

const emptyPublication: PublicationForm = {
  title: "",
  research_project: "",
  doi: "",
  venue: "",
  published_at: "",
  url: "",
};

const emptyRecord: RecordForm = {
  record_type: "CERTIFICATION",
  title: "",
  issuing_organization: "",
  credential_url: "",
  occurred_at: "",
  description: "",
};

const emptyProject: ProjectForm = {
  title: "",
  description: "",
  project_type: "software",
  technologies: "",
  github_url: "",
  live_demo_url: "",
  image_url: "",
  contributors: "",
  visibility: "PRIVATE",
  status: "DRAFT",
};

const inputClass =
  "w-full rounded-xl border border-white/10 bg-[#0c1120] px-3 py-2.5 text-sm text-white outline-none focus:border-cyan-400";
const sectionClass =
  "scroll-mt-24 rounded-2xl border border-white/10 bg-white/[0.04] p-5 sm:p-6";
const buttonClass =
  "rounded-xl border border-white/10 px-3 py-2 text-sm text-gray-300 transition hover:border-cyan-400/40 hover:text-white";

function parseList(value: string): string[] {
  return [
    ...new Set(
      value
        .split(",")
        .map((item) => item.trim())
        .filter(Boolean),
    ),
  ];
}

function formatDate(value: string | null | undefined): string {
  if (!value) return "Date not provided";
  const parsed = new Date(value);
  return Number.isNaN(parsed.getTime())
    ? value
    : parsed.toLocaleDateString(undefined, {
        year: "numeric",
        month: "short",
        day: "numeric",
      });
}

function TextField({
  label,
  value,
  onChange,
  type = "text",
  placeholder,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  type?: string;
  placeholder?: string;
}) {
  return (
    <label className="block text-sm text-gray-300">
      {label}
      <input
        className={`${inputClass} mt-2`}
        type={type}
        value={value}
        placeholder={placeholder}
        onChange={(event) => onChange(event.target.value)}
      />
    </label>
  );
}

function TextAreaField({
  label,
  value,
  onChange,
  rows = 4,
  placeholder,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  rows?: number;
  placeholder?: string;
}) {
  return (
    <label className="block text-sm text-gray-300">
      {label}
      <textarea
        className={`${inputClass} mt-2 resize-y`}
        rows={rows}
        value={value}
        placeholder={placeholder}
        onChange={(event) => onChange(event.target.value)}
      />
    </label>
  );
}

function SectionTitle({ title, detail }: { title: string; detail?: string }) {
  return (
    <div className="mb-5">
      <h2 className="text-lg font-semibold text-white">{title}</h2>
      {detail && (
        <p className="mt-1 text-sm leading-6 text-gray-400">{detail}</p>
      )}
    </div>
  );
}

export default function StudentProfessionalProfile({
  user,
  initialProfile,
}: {
  user: User;
  initialProfile: Profile;
}) {
  const [profile, setProfile] = useState(initialProfile);
  const [draft, setDraft] = useState(initialProfile);
  const [editingProfile, setEditingProfile] = useState(false);
  const [skills, setSkills] = useState<ProfileSkill[]>([]);
  const [interests, setInterests] = useState<NamedItem[]>([]);
  const [experiences, setExperiences] = useState<ProfileExperience[]>([]);
  const [publications, setPublications] = useState<ProfilePublication[]>([]);
  const [records, setRecords] = useState<ProfilePortfolioRecord[]>([]);
  const [projects, setProjects] = useState<Project[]>([]);
  const [newSkill, setNewSkill] = useState("");
  const [skillCategory, setSkillCategory] = useState("Technical");
  const [skillProficiency, setSkillProficiency] =
    useState<ProfileSkill["proficiency"]>("beginner");
  const [newInterest, setNewInterest] = useState("");
  const [experienceDraft, setExperienceDraft] = useState(emptyExperience);
  const [editingExperienceId, setEditingExperienceId] = useState<string | null>(
    null,
  );
  const [publicationDraft, setPublicationDraft] = useState(emptyPublication);
  const [editingPublicationId, setEditingPublicationId] = useState<
    string | null
  >(null);
  const [recordDraft, setRecordDraft] = useState(emptyRecord);
  const [editingRecordId, setEditingRecordId] = useState<string | null>(null);
  const [projectDraft, setProjectDraft] = useState(emptyProject);
  const [editingProjectId, setEditingProjectId] = useState<string | null>(null);
  const [loadingSections, setLoadingSections] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    Promise.all([
      apiRequest<ProfileSkill[]>("/profiles/me/skills/details"),
      apiRequest<NamedItem[]>("/profiles/me/interests"),
      apiRequest<ProfileExperience[]>("/profiles/me/experiences"),
      apiRequest<ProfilePublication[]>("/profiles/me/publications"),
      apiRequest<ProfilePortfolioRecord[]>("/profiles/me/records"),
      apiRequest<Project[]>("/projects/owned?page=1&limit=100"),
    ])
      .then(
        ([
          savedSkills,
          savedInterests,
          savedExperiences,
          savedPublications,
          savedRecords,
          savedProjects,
        ]) => {
          if (!active) return;
          setSkills(savedSkills);
          setInterests(savedInterests);
          setExperiences(savedExperiences);
          setPublications(savedPublications);
          setRecords(savedRecords);
          setProjects(savedProjects);
        },
      )
      .catch((reason: unknown) => {
        if (active)
          setError(
            reason instanceof Error
              ? reason.message
              : "Could not load profile sections.",
          );
      })
      .finally(() => {
        if (active) setLoadingSections(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const completion = Math.round(
    ([
      Boolean(profile.headline && profile.university),
      Boolean(profile.bio || profile.career_goals),
      Boolean(profile.degree && profile.major && profile.graduation_year),
      skills.length > 0,
      experiences.length > 0,
      projects.length > 0,
      publications.length > 0 || interests.length > 0,
      records.length > 0,
    ].filter(Boolean).length /
      8) *
      100,
  );
  const researchProjects = projects.filter((project) =>
    /research/i.test(project.project_type ?? ""),
  );

  function setTextField(field: keyof Profile, value: string) {
    setDraft((current) => ({ ...current, [field]: value }));
  }

  async function saveProfile(event?: FormEvent<HTMLFormElement>) {
    event?.preventDefault();
    setSaving(true);
    try {
      const payload = {
        headline: draft.headline || null,
        university: draft.university || null,
        department: draft.department || null,
        location: draft.location || null,
        profile_picture_url: draft.profile_picture_url || null,
        cover_image_url: draft.cover_image_url || null,
        bio: draft.bio || null,
        career_goals: draft.career_goals || null,
        degree: draft.degree || null,
        major: draft.major || null,
        start_year: draft.start_year ?? null,
        graduation_year: draft.graduation_year ?? null,
        cgpa: draft.cgpa ?? null,
        orcid_url: draft.orcid_url || null,
        google_scholar_url: draft.google_scholar_url || null,
        profile_public: draft.profile_public ?? false,
        education_public: draft.education_public ?? false,
        cgpa_public: draft.cgpa_public ?? false,
        skills_public: draft.skills_public ?? false,
        experience_public: draft.experience_public ?? false,
        projects_public: draft.projects_public ?? false,
        publications_public: draft.publications_public ?? false,
        records_public: draft.records_public ?? false,
      };
      const updated = await apiRequest<Profile>("/profiles/me", {
        method: "PUT",
        body: JSON.stringify(payload),
      });
      setProfile(updated);
      setDraft(updated);
      setEditingProfile(false);
      setMessage("Profile saved.");
      setError("");
    } catch (reason) {
      setError(
        reason instanceof Error
          ? reason.message
          : "Could not save your profile.",
      );
    } finally {
      setSaving(false);
    }
  }

  async function saveVisibility(field: keyof Profile, value: boolean) {
    const previous = profile;
    setProfile((current) => ({ ...current, [field]: value }));
    setDraft((current) => ({ ...current, [field]: value }));
    try {
      const updated = await apiRequest<Profile>("/profiles/me", {
        method: "PUT",
        body: JSON.stringify({ [field]: value }),
      });
      setProfile(updated);
      setDraft(updated);
      setError("");
    } catch (reason) {
      setProfile(previous);
      setDraft(previous);
      setError(
        reason instanceof Error
          ? reason.message
          : "Could not update profile visibility.",
      );
    }
  }

  async function addSkill(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const name = newSkill.trim();
    if (
      !name ||
      skills.some(
        (skill) => skill.name.toLocaleLowerCase() === name.toLocaleLowerCase(),
      )
    )
      return;
    try {
      const saved = await apiRequest<NamedItem[]>("/profiles/me/skills", {
        method: "PUT",
        body: JSON.stringify({ names: [name] }),
      });
      const item = saved.find(
        (skill) => skill.name.toLocaleLowerCase() === name.toLocaleLowerCase(),
      );
      if (!item) return;
      const detail = await apiRequest<ProfileSkill>(
        `/profiles/me/skills/${item.id}/details`,
        {
          method: "PATCH",
          body: JSON.stringify({
            category: skillCategory || null,
            proficiency: skillProficiency,
          }),
        },
      );
      setSkills((current) => [
        ...current.filter((skill) => skill.skill_id !== detail.skill_id),
        detail,
      ]);
      setNewSkill("");
      setMessage("Skill saved.");
      setError("");
    } catch (reason) {
      setError(
        reason instanceof Error ? reason.message : "Could not save skill.",
      );
    }
  }

  async function removeSkill(skill: ProfileSkill) {
    try {
      await apiRequest(`/profiles/me/skills/${skill.skill_id}`, {
        method: "DELETE",
      });
      setSkills((current) =>
        current.filter((item) => item.skill_id !== skill.skill_id),
      );
    } catch (reason) {
      setError(
        reason instanceof Error ? reason.message : "Could not remove skill.",
      );
    }
  }

  async function addInterest(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const name = newInterest.trim();
    if (
      !name ||
      interests.some(
        (interest) =>
          interest.name.toLocaleLowerCase() === name.toLocaleLowerCase(),
      )
    )
      return;
    try {
      const saved = await apiRequest<NamedItem[]>("/profiles/me/interests", {
        method: "PUT",
        body: JSON.stringify({ names: [name] }),
      });
      setInterests((current) => [
        ...current.filter((item) => !saved.some((row) => row.id === item.id)),
        ...saved,
      ]);
      setNewInterest("");
      setError("");
    } catch (reason) {
      setError(
        reason instanceof Error ? reason.message : "Could not save interest.",
      );
    }
  }

  async function removeInterest(interest: NamedItem) {
    try {
      await apiRequest(`/profiles/me/interests/${interest.id}`, {
        method: "DELETE",
      });
      setInterests((current) =>
        current.filter((item) => item.id !== interest.id),
      );
    } catch (reason) {
      setError(
        reason instanceof Error ? reason.message : "Could not remove interest.",
      );
    }
  }

  async function submitExperience(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const payload = {
      ...experienceDraft,
      end_date: experienceDraft.end_date || null,
    };
    try {
      const saved = await apiRequest<ProfileExperience>(
        editingExperienceId
          ? `/profiles/me/experiences/${editingExperienceId}`
          : "/profiles/me/experiences",
        {
          method: editingExperienceId ? "PATCH" : "POST",
          body: JSON.stringify(payload),
        },
      );
      setExperiences((current) =>
        [saved, ...current.filter((item) => item.id !== saved.id)].sort(
          (left, right) => right.start_date.localeCompare(left.start_date),
        ),
      );
      setExperienceDraft(emptyExperience);
      setEditingExperienceId(null);
      setMessage("Experience saved.");
      setError("");
    } catch (reason) {
      setError(
        reason instanceof Error ? reason.message : "Could not save experience.",
      );
    }
  }

  async function deleteExperience(id: string) {
    try {
      await apiRequest(`/profiles/me/experiences/${id}`, { method: "DELETE" });
      setExperiences((current) => current.filter((item) => item.id !== id));
    } catch (reason) {
      setError(
        reason instanceof Error
          ? reason.message
          : "Could not remove experience.",
      );
    }
  }

  async function submitPublication(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const payload = {
      ...publicationDraft,
      research_project: publicationDraft.research_project || null,
      doi: publicationDraft.doi || null,
      venue: publicationDraft.venue || null,
      published_at: publicationDraft.published_at || null,
      url: publicationDraft.url || null,
    };
    try {
      const saved = await apiRequest<ProfilePublication>(
        editingPublicationId
          ? `/profiles/me/publications/${editingPublicationId}`
          : "/profiles/me/publications",
        {
          method: editingPublicationId ? "PATCH" : "POST",
          body: JSON.stringify(payload),
        },
      );
      setPublications((current) => [
        saved,
        ...current.filter((item) => item.id !== saved.id),
      ]);
      setPublicationDraft(emptyPublication);
      setEditingPublicationId(null);
      setMessage("Publication saved.");
      setError("");
    } catch (reason) {
      setError(
        reason instanceof Error
          ? reason.message
          : "Could not save publication.",
      );
    }
  }

  async function deletePublication(id: string) {
    try {
      await apiRequest(`/profiles/me/publications/${id}`, { method: "DELETE" });
      setPublications((current) => current.filter((item) => item.id !== id));
    } catch (reason) {
      setError(
        reason instanceof Error
          ? reason.message
          : "Could not remove publication.",
      );
    }
  }

  async function submitRecord(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const payload = {
      ...recordDraft,
      issuing_organization: recordDraft.issuing_organization || null,
      credential_url: recordDraft.credential_url || null,
      occurred_at: recordDraft.occurred_at || null,
      description: recordDraft.description || null,
    };
    try {
      const saved = await apiRequest<ProfilePortfolioRecord>(
        editingRecordId
          ? `/profiles/me/records/${editingRecordId}`
          : "/profiles/me/records",
        {
          method: editingRecordId ? "PATCH" : "POST",
          body: JSON.stringify(payload),
        },
      );
      setRecords((current) => [
        saved,
        ...current.filter((item) => item.id !== saved.id),
      ]);
      setRecordDraft(emptyRecord);
      setEditingRecordId(null);
      setMessage("Record saved.");
      setError("");
    } catch (reason) {
      setError(
        reason instanceof Error ? reason.message : "Could not save record.",
      );
    }
  }

  async function deleteRecord(id: string) {
    try {
      await apiRequest(`/profiles/me/records/${id}`, { method: "DELETE" });
      setRecords((current) => current.filter((item) => item.id !== id));
    } catch (reason) {
      setError(
        reason instanceof Error ? reason.message : "Could not remove record.",
      );
    }
  }

  async function submitProject(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const payload = {
      title: projectDraft.title,
      description: projectDraft.description || null,
      project_type: projectDraft.project_type || null,
      technologies: parseList(projectDraft.technologies),
      github_url: projectDraft.github_url || null,
      live_demo_url: projectDraft.live_demo_url || null,
      image_url: projectDraft.image_url || null,
      contributors: parseList(projectDraft.contributors),
      visibility: projectDraft.visibility,
      status: projectDraft.status,
    };
    try {
      const saved = await apiRequest<Project>(
        editingProjectId ? `/projects/${editingProjectId}` : "/projects",
        {
          method: editingProjectId ? "PATCH" : "POST",
          body: JSON.stringify(payload),
        },
      );
      setProjects((current) => [
        saved,
        ...current.filter((item) => item.id !== saved.id),
      ]);
      setProjectDraft(emptyProject);
      setEditingProjectId(null);
      setMessage("Project saved.");
      setError("");
    } catch (reason) {
      setError(
        reason instanceof Error ? reason.message : "Could not save project.",
      );
    }
  }

  async function archiveProject(id: string) {
    try {
      await apiRequest(`/projects/${id}/archive`, { method: "POST" });
      setProjects((current) => current.filter((item) => item.id !== id));
    } catch (reason) {
      setError(
        reason instanceof Error ? reason.message : "Could not archive project.",
      );
    }
  }

  async function copyShareLink() {
    if (!profile.profile_public) return;
    try {
      await navigator.clipboard.writeText(
        `${window.location.origin}/profile/${user.id}`,
      );
      setMessage("Public profile link copied.");
    } catch {
      setError("Could not copy the profile link. Select the URL to copy it.");
    }
  }

  const sharePath = `/profile/${user.id}`;

  return (
    <div className="space-y-6">
      <section className="overflow-hidden rounded-2xl border border-white/10 bg-[#0c1120]">
        <div
          className="h-36 bg-gradient-to-r from-cyan-950 via-[#12233a] to-violet-950 sm:h-48"
          style={
            profile.cover_image_url
              ? {
                  backgroundImage: `linear-gradient(90deg, rgba(8,11,20,.62), rgba(8,11,20,.08)), url("${profile.cover_image_url}")`,
                  backgroundSize: "cover",
                  backgroundPosition: "center",
                }
              : undefined
          }
        />
        <div className="flex flex-col gap-5 px-5 pb-5 sm:flex-row sm:items-end sm:px-7">
          <div className="-mt-12 flex h-24 w-24 shrink-0 items-center justify-center rounded-2xl border-4 border-[#0c1120] bg-violet-500/20 text-3xl font-bold text-violet-200 sm:-mt-14 sm:h-28 sm:w-28">
            {profile.profile_picture_url ? (
              <span
                className="h-full w-full rounded-xl bg-cover bg-center"
                style={{
                  backgroundImage: `url("${profile.profile_picture_url}")`,
                }}
                aria-label={`${user.full_name} profile photo`}
              />
            ) : (
              user.full_name.trim().charAt(0).toUpperCase()
            )}
          </div>
          <div className="min-w-0 flex-1 pb-1">
            <p className="text-xs font-semibold uppercase tracking-widest text-cyan-300">
              Student profile
            </p>
            <h1 className="mt-1 text-2xl font-bold text-white sm:text-3xl">
              {user.full_name}
            </h1>
            <p className="mt-1 text-sm text-gray-300">
              {profile.headline || "Add a professional headline"}
            </p>
            <p className="mt-2 text-sm text-gray-500">
              {[profile.university, profile.department, profile.location]
                .filter(Boolean)
                .join(" · ") || "Add your university and department"}
            </p>
          </div>
          <div className="flex gap-2 pb-1">
            <button
              type="button"
              className={buttonClass}
              onClick={() => setEditingProfile((value) => !value)}
            >
              {editingProfile ? "Close editor" : "Edit profile"}
            </button>
            <Link href="#visibility" className={buttonClass}>
              Share
            </Link>
          </div>
        </div>
        <div className="grid gap-3 border-t border-white/10 px-5 py-4 sm:grid-cols-[1fr_auto] sm:items-center sm:px-7">
          <div>
            <div className="flex items-center justify-between text-xs">
              <span className="font-semibold uppercase tracking-widest text-gray-500">
                Profile completion
              </span>
              <span className="font-semibold text-cyan-300">{completion}%</span>
            </div>
            <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-white/10">
              <div
                className="h-full rounded-full bg-cyan-400 transition-all"
                style={{ width: `${completion}%` }}
              />
            </div>
          </div>
          <nav
            aria-label="Profile sections"
            className="flex gap-3 overflow-x-auto text-xs text-gray-400 sm:justify-end"
          >
            {[
              ["about", "About"],
              ["experience", "Experience"],
              ["skills", "Skills"],
              ["projects", "Projects"],
              ["research", "Research"],
              ["credentials", "Credentials"],
            ].map(([href, label]) => (
              <a
                key={href}
                href={`#${href}`}
                className="whitespace-nowrap hover:text-white"
              >
                {label}
              </a>
            ))}
          </nav>
        </div>
      </section>

      {error && (
        <p
          role="alert"
          className="rounded-xl border border-rose-400/20 bg-rose-400/5 p-3 text-sm text-rose-200"
        >
          {error}
        </p>
      )}
      {message && (
        <p
          role="status"
          className="rounded-xl border border-cyan-400/20 bg-cyan-400/5 p-3 text-sm text-cyan-200"
        >
          {message}
        </p>
      )}

      {editingProfile && (
        <form
          onSubmit={(event) => void saveProfile(event)}
          className={sectionClass}
        >
          <SectionTitle
            title="Edit profile"
            detail="These details are saved to your existing student profile."
          />
          <div className="grid gap-4 sm:grid-cols-2">
            <TextField
              label="Professional headline"
              value={draft.headline ?? ""}
              onChange={(value) => setTextField("headline", value)}
            />
            <TextField
              label="University"
              value={draft.university ?? ""}
              onChange={(value) => setTextField("university", value)}
            />
            <TextField
              label="Department"
              value={draft.department ?? ""}
              onChange={(value) => setTextField("department", value)}
            />
            <TextField
              label="Location"
              value={draft.location ?? ""}
              onChange={(value) => setTextField("location", value)}
            />
            <TextField
              label="Profile image URL"
              value={draft.profile_picture_url ?? ""}
              onChange={(value) => setTextField("profile_picture_url", value)}
              type="url"
            />
            <TextField
              label="Cover image URL"
              value={draft.cover_image_url ?? ""}
              onChange={(value) => setTextField("cover_image_url", value)}
              type="url"
            />
            <TextField
              label="Degree"
              value={draft.degree ?? ""}
              onChange={(value) => setTextField("degree", value)}
            />
            <TextField
              label="Major"
              value={draft.major ?? ""}
              onChange={(value) => setTextField("major", value)}
            />
            <TextField
              label="Start year"
              value={draft.start_year?.toString() ?? ""}
              onChange={(value) =>
                setDraft((current) => ({
                  ...current,
                  start_year: value ? Number(value) : null,
                }))
              }
              type="number"
            />
            <TextField
              label="Graduation year"
              value={draft.graduation_year?.toString() ?? ""}
              onChange={(value) =>
                setDraft((current) => ({
                  ...current,
                  graduation_year: value ? Number(value) : null,
                }))
              }
              type="number"
            />
            <TextField
              label="CGPA (private by default)"
              value={draft.cgpa?.toString() ?? ""}
              onChange={(value) =>
                setDraft((current) => ({
                  ...current,
                  cgpa: value ? Number(value) : null,
                }))
              }
              type="number"
            />
            <TextField
              label="ORCID profile URL"
              value={draft.orcid_url ?? ""}
              onChange={(value) => setTextField("orcid_url", value)}
              type="url"
            />
            <TextField
              label="Google Scholar URL"
              value={draft.google_scholar_url ?? ""}
              onChange={(value) => setTextField("google_scholar_url", value)}
              type="url"
            />
          </div>
          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            <TextAreaField
              label="Professional biography"
              value={draft.bio ?? ""}
              onChange={(value) => setTextField("bio", value)}
            />
            <TextAreaField
              label="Career goals"
              value={draft.career_goals ?? ""}
              onChange={(value) => setTextField("career_goals", value)}
            />
          </div>
          <div className="mt-5 flex gap-2">
            <button
              className="rounded-xl bg-cyan-500 px-4 py-2.5 text-sm font-semibold text-white hover:bg-cyan-400 disabled:opacity-50"
              disabled={saving}
            >
              {saving ? "Saving…" : "Save profile"}
            </button>
            <button
              type="button"
              className={buttonClass}
              onClick={() => {
                setDraft(profile);
                setEditingProfile(false);
              }}
            >
              Cancel
            </button>
          </div>
        </form>
      )}

      <section id="about" className={sectionClass}>
        <SectionTitle
          title="About"
          detail="A concise introduction to your work, interests, and direction."
        />
        <div className="grid gap-5 md:grid-cols-2">
          <div>
            <h3 className="text-sm font-semibold text-gray-200">Biography</h3>
            <p className="mt-2 whitespace-pre-wrap text-sm leading-6 text-gray-400">
              {profile.bio || "No biography added yet."}
            </p>
          </div>
          <div>
            <h3 className="text-sm font-semibold text-gray-200">
              Career goals
            </h3>
            <p className="mt-2 whitespace-pre-wrap text-sm leading-6 text-gray-400">
              {profile.career_goals || "No career goals added yet."}
            </p>
          </div>
        </div>
        <div className="mt-5 border-t border-white/10 pt-4">
          <h3 className="text-sm font-semibold text-gray-200">
            Academic interests
          </h3>
          <div className="mt-3 flex flex-wrap gap-2">
            {interests.map((interest) => (
              <span
                key={interest.id}
                className="inline-flex items-center gap-2 rounded-full border border-violet-400/20 bg-violet-400/10 px-3 py-1.5 text-xs text-violet-200"
              >
                {interest.name}
                <button
                  type="button"
                  onClick={() => void removeInterest(interest)}
                  aria-label={`Remove ${interest.name}`}
                  className="text-gray-400 hover:text-white"
                >
                  ×
                </button>
              </span>
            ))}
            {!interests.length && (
              <span className="text-sm text-gray-500">
                No interests added yet.
              </span>
            )}
          </div>
          <form
            onSubmit={(event) => void addInterest(event)}
            className="mt-4 flex flex-wrap gap-2"
          >
            <input
              className={`${inputClass} min-w-48 flex-1`}
              value={newInterest}
              onChange={(event) => setNewInterest(event.target.value)}
              placeholder="Add an academic or career interest"
            />
            <button className={buttonClass} disabled={!newInterest.trim()}>
              Add interest
            </button>
          </form>
        </div>
      </section>

      <section id="education" className={sectionClass}>
        <SectionTitle title="Education" />
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {[
            ["University", profile.university],
            ["Degree", profile.degree],
            ["Department", profile.department],
            ["Major", profile.major],
            ["Start year", profile.start_year],
            ["Graduation year", profile.graduation_year],
          ].map(([label, value]) => (
            <div
              key={String(label)}
              className="border-l-2 border-cyan-400/40 pl-3"
            >
              <p className="text-xs uppercase tracking-wider text-gray-500">
                {label}
              </p>
              <p className="mt-1 text-sm text-gray-200">
                {value || "Not provided"}
              </p>
            </div>
          ))}
          <div className="border-l-2 border-violet-400/40 pl-3">
            <p className="text-xs uppercase tracking-wider text-gray-500">
              CGPA
            </p>
            <p className="mt-1 text-sm text-gray-200">
              {profile.cgpa ?? "Not provided"}
            </p>
            <p className="mt-1 text-xs text-gray-500">
              {profile.cgpa_public ? "Public" : "Private"}
            </p>
          </div>
        </div>
        <button
          type="button"
          className={`${buttonClass} mt-5`}
          onClick={() => setEditingProfile(true)}
        >
          Edit education
        </button>
      </section>

      <section id="experience" className={sectionClass}>
        <SectionTitle
          title="Experience"
          detail="Employment, internships, research fellowships, and teaching."
        />
        <div className="space-y-3">
          {experiences.map((item) => (
            <article
              key={item.id}
              className="border-l-2 border-cyan-400/40 pl-4"
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h3 className="font-semibold text-white">{item.position}</h3>
                  <p className="mt-1 text-sm text-gray-300">
                    {item.organization} ·{" "}
                    {item.experience_type.replaceAll("_", " ")}
                  </p>
                  <p className="mt-1 text-xs text-gray-500">
                    {formatDate(item.start_date)} –{" "}
                    {item.end_date ? formatDate(item.end_date) : "Present"} ·{" "}
                    {item.employment_type.replaceAll("_", " ")}
                  </p>
                  {item.description && (
                    <p className="mt-3 whitespace-pre-wrap text-sm leading-6 text-gray-400">
                      {item.description}
                    </p>
                  )}
                </div>
                <div className="flex gap-2">
                  <button
                    type="button"
                    className={buttonClass}
                    onClick={() => {
                      setExperienceDraft({
                        ...item,
                        end_date: item.end_date ?? "",
                        description: item.description ?? "",
                      });
                      setEditingExperienceId(item.id);
                    }}
                  >
                    Edit
                  </button>
                  <button
                    type="button"
                    className={buttonClass}
                    onClick={() => void deleteExperience(item.id)}
                  >
                    Remove
                  </button>
                </div>
              </div>
            </article>
          ))}
          {!experiences.length && (
            <p className="text-sm text-gray-500">No experience added yet.</p>
          )}
        </div>
        <form
          onSubmit={(event) => void submitExperience(event)}
          className="mt-6 border-t border-white/10 pt-5"
        >
          <h3 className="mb-4 text-sm font-semibold text-gray-200">
            {editingExperienceId ? "Edit experience" : "Add experience"}
          </h3>
          <div className="grid gap-3 sm:grid-cols-2">
            <label className="text-sm text-gray-300">
              Experience type
              <select
                className={`${inputClass} mt-2`}
                value={experienceDraft.experience_type}
                onChange={(event) =>
                  setExperienceDraft((current) => ({
                    ...current,
                    experience_type: event.target
                      .value as ExperienceForm["experience_type"],
                  }))
                }
              >
                <option value="job">Job</option>
                <option value="internship">Internship</option>
                <option value="research_fellowship">Research fellowship</option>
                <option value="teaching">Teaching</option>
                <option value="other">Other</option>
              </select>
            </label>
            <TextField
              label="Organization"
              value={experienceDraft.organization}
              onChange={(value) =>
                setExperienceDraft((current) => ({
                  ...current,
                  organization: value,
                }))
              }
            />
            <TextField
              label="Position"
              value={experienceDraft.position}
              onChange={(value) =>
                setExperienceDraft((current) => ({
                  ...current,
                  position: value,
                }))
              }
            />
            <label className="text-sm text-gray-300">
              Employment type
              <select
                className={`${inputClass} mt-2`}
                value={experienceDraft.employment_type}
                onChange={(event) =>
                  setExperienceDraft((current) => ({
                    ...current,
                    employment_type: event.target
                      .value as ExperienceForm["employment_type"],
                  }))
                }
              >
                <option value="full_time">Full time</option>
                <option value="part_time">Part time</option>
                <option value="contract">Contract</option>
                <option value="internship">Internship</option>
                <option value="volunteer">Volunteer</option>
                <option value="other">Other</option>
              </select>
            </label>
            <TextField
              label="Start date"
              type="date"
              value={experienceDraft.start_date}
              onChange={(value) =>
                setExperienceDraft((current) => ({
                  ...current,
                  start_date: value,
                }))
              }
            />
            <TextField
              label="End date (blank if current)"
              type="date"
              value={experienceDraft.end_date}
              onChange={(value) =>
                setExperienceDraft((current) => ({
                  ...current,
                  end_date: value,
                }))
              }
            />
          </div>
          <div className="mt-3">
            <TextAreaField
              label="Description"
              value={experienceDraft.description}
              onChange={(value) =>
                setExperienceDraft((current) => ({
                  ...current,
                  description: value,
                }))
              }
              rows={3}
            />
          </div>
          <div className="mt-4 flex gap-2">
            <button className="rounded-xl bg-cyan-500 px-4 py-2.5 text-sm font-semibold text-white">
              {editingExperienceId ? "Save experience" : "Add experience"}
            </button>
            {editingExperienceId && (
              <button
                type="button"
                className={buttonClass}
                onClick={() => {
                  setExperienceDraft(emptyExperience);
                  setEditingExperienceId(null);
                }}
              >
                Cancel
              </button>
            )}
          </div>
        </form>
      </section>

      <section id="skills" className={sectionClass}>
        <SectionTitle
          title="Skills"
          detail="Skills are stored on your account, with category and proficiency metadata. Endorsements are reserved for a future release."
        />
        <div className="flex flex-wrap gap-2">
          {skills.map((skill) => (
            <span
              key={skill.skill_id}
              className="inline-flex items-center gap-2 rounded-xl border border-cyan-400/20 bg-cyan-400/10 px-3 py-2 text-sm text-cyan-100"
            >
              <span>
                {skill.name}
                <small className="ml-2 text-cyan-200/60">
                  {skill.category || "Other"} · {skill.proficiency}
                </small>
              </span>
              <button
                type="button"
                onClick={() => void removeSkill(skill)}
                aria-label={`Remove ${skill.name}`}
                className="text-gray-400 hover:text-white"
              >
                ×
              </button>
            </span>
          ))}
          {!skills.length && (
            <p className="text-sm text-gray-500">No skills added yet.</p>
          )}
        </div>
        <form
          onSubmit={(event) => void addSkill(event)}
          className="mt-5 grid gap-3 sm:grid-cols-[1fr_180px_170px_auto]"
        >
          <input
            className={inputClass}
            value={newSkill}
            onChange={(event) => setNewSkill(event.target.value)}
            placeholder="Add a skill"
          />
          <input
            className={inputClass}
            value={skillCategory}
            onChange={(event) => setSkillCategory(event.target.value)}
            placeholder="Category"
          />
          <select
            className={inputClass}
            value={skillProficiency}
            onChange={(event) =>
              setSkillProficiency(
                event.target.value as ProfileSkill["proficiency"],
              )
            }
          >
            <option value="beginner">Beginner</option>
            <option value="intermediate">Intermediate</option>
            <option value="advanced">Advanced</option>
            <option value="expert">Expert</option>
          </select>
          <button className={buttonClass} disabled={!newSkill.trim()}>
            Add skill
          </button>
        </form>
      </section>

      <section id="projects" className={sectionClass}>
        <SectionTitle
          title="Projects"
          detail="Projects use the existing T2S project records and ownership rules."
        />
        <div className="grid gap-3 lg:grid-cols-2">
          {projects.map((project) => (
            <article
              key={project.id}
              className="overflow-hidden rounded-xl border border-white/10 bg-[#0c1120]"
            >
              {project.image_url && (
                <div
                  className="h-28 bg-cover bg-center"
                  style={{ backgroundImage: `url("${project.image_url}")` }}
                />
              )}
              <div className="p-4">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <h3 className="font-semibold text-white">
                      {project.title}
                    </h3>
                    <p className="mt-1 text-xs uppercase text-gray-500">
                      {project.status} · {project.visibility}
                    </p>
                  </div>
                  <div className="flex gap-2">
                    <button
                      type="button"
                      className={buttonClass}
                      onClick={() => {
                        setProjectDraft({
                          title: project.title,
                          description: project.description ?? "",
                          project_type: project.project_type ?? "",
                          technologies: project.technologies.join(", "),
                          github_url: project.github_url ?? "",
                          live_demo_url: project.live_demo_url ?? "",
                          image_url: project.image_url ?? "",
                          contributors: project.contributors.join(", "),
                          visibility:
                            project.visibility as ProjectForm["visibility"],
                          status: project.status as ProjectForm["status"],
                        });
                        setEditingProjectId(project.id);
                      }}
                    >
                      Edit
                    </button>
                    <button
                      type="button"
                      className={buttonClass}
                      onClick={() => void archiveProject(project.id)}
                    >
                      Archive
                    </button>
                  </div>
                </div>
                {project.description && (
                  <p className="mt-3 whitespace-pre-wrap text-sm leading-6 text-gray-400">
                    {project.description}
                  </p>
                )}
                <div className="mt-3 flex flex-wrap gap-2">
                  {project.technologies.map((technology) => (
                    <span
                      key={technology}
                      className="rounded-full bg-white/5 px-2.5 py-1 text-xs text-gray-300"
                    >
                      {technology}
                    </span>
                  ))}
                </div>
                <div className="mt-3 flex flex-wrap gap-3 text-sm text-cyan-300">
                  {project.github_url && (
                    <a
                      href={project.github_url}
                      target="_blank"
                      rel="noreferrer"
                    >
                      GitHub
                    </a>
                  )}
                  {project.live_demo_url && (
                    <a
                      href={project.live_demo_url}
                      target="_blank"
                      rel="noreferrer"
                    >
                      Live demo
                    </a>
                  )}
                </div>
                {project.contributors.length > 0 && (
                  <p className="mt-2 text-xs text-gray-500">
                    Contributors: {project.contributors.join(", ")}
                  </p>
                )}
              </div>
            </article>
          ))}
          {!projects.length && (
            <p className="text-sm text-gray-500">No projects added yet.</p>
          )}
        </div>
        <form
          onSubmit={(event) => void submitProject(event)}
          className="mt-6 border-t border-white/10 pt-5"
        >
          <h3 className="mb-4 text-sm font-semibold text-gray-200">
            {editingProjectId ? "Edit project" : "Add project"}
          </h3>
          <div className="grid gap-3 sm:grid-cols-2">
            <TextField
              label="Project title"
              value={projectDraft.title}
              onChange={(value) =>
                setProjectDraft((current) => ({ ...current, title: value }))
              }
            />
            <TextField
              label="Project type"
              value={projectDraft.project_type}
              onChange={(value) =>
                setProjectDraft((current) => ({
                  ...current,
                  project_type: value,
                }))
              }
            />
            <TextField
              label="Technologies (comma separated)"
              value={projectDraft.technologies}
              onChange={(value) =>
                setProjectDraft((current) => ({
                  ...current,
                  technologies: value,
                }))
              }
            />
            <TextField
              label="Contributors (comma separated)"
              value={projectDraft.contributors}
              onChange={(value) =>
                setProjectDraft((current) => ({
                  ...current,
                  contributors: value,
                }))
              }
            />
            <TextField
              label="GitHub URL"
              type="url"
              value={projectDraft.github_url}
              onChange={(value) =>
                setProjectDraft((current) => ({
                  ...current,
                  github_url: value,
                }))
              }
            />
            <TextField
              label="Live demo URL"
              type="url"
              value={projectDraft.live_demo_url}
              onChange={(value) =>
                setProjectDraft((current) => ({
                  ...current,
                  live_demo_url: value,
                }))
              }
            />
            <TextField
              label="Project image URL"
              type="url"
              value={projectDraft.image_url}
              onChange={(value) =>
                setProjectDraft((current) => ({ ...current, image_url: value }))
              }
            />
            <label className="text-sm text-gray-300">
              Visibility
              <select
                className={`${inputClass} mt-2`}
                value={projectDraft.visibility}
                onChange={(event) =>
                  setProjectDraft((current) => ({
                    ...current,
                    visibility: event.target.value as ProjectForm["visibility"],
                  }))
                }
              >
                <option value="PRIVATE">Private</option>
                <option value="PUBLIC">Public</option>
              </select>
            </label>
            <label className="text-sm text-gray-300">
              Status
              <select
                className={`${inputClass} mt-2`}
                value={projectDraft.status}
                onChange={(event) =>
                  setProjectDraft((current) => ({
                    ...current,
                    status: event.target.value as ProjectForm["status"],
                  }))
                }
              >
                <option value="DRAFT">Draft</option>
                <option value="ACTIVE">Active</option>
                <option value="COMPLETED">Completed</option>
              </select>
            </label>
          </div>
          <div className="mt-3">
            <TextAreaField
              label="Description"
              rows={3}
              value={projectDraft.description}
              onChange={(value) =>
                setProjectDraft((current) => ({
                  ...current,
                  description: value,
                }))
              }
            />
          </div>
          <div className="mt-4 flex gap-2">
            <button className="rounded-xl bg-cyan-500 px-4 py-2.5 text-sm font-semibold text-white">
              {editingProjectId ? "Save project" : "Add project"}
            </button>
            {editingProjectId && (
              <button
                type="button"
                className={buttonClass}
                onClick={() => {
                  setEditingProjectId(null);
                  setProjectDraft(emptyProject);
                }}
              >
                Cancel
              </button>
            )}
          </div>
        </form>
      </section>

      <section id="research" className={sectionClass}>
        <SectionTitle
          title="Research & publications"
          detail="Your research interests are shared with existing T2S AI agents for relevant recommendations."
        />
        <h3 className="text-sm font-semibold text-gray-200">
          Research interests
        </h3>
        <div className="mt-3 flex flex-wrap gap-2">
          {interests.map((interest) => (
            <span
              key={interest.id}
              className="rounded-full border border-violet-400/20 bg-violet-400/10 px-3 py-1.5 text-xs text-violet-200"
            >
              {interest.name}
            </span>
          ))}
          {!interests.length && (
            <span className="text-sm text-gray-500">
              Add research interests in About.
            </span>
          )}
        </div>
        <h3 className="mt-5 text-sm font-semibold text-gray-200">
          Research projects
        </h3>
        {researchProjects.length > 0 ? (
          <div className="mt-3 grid gap-3 sm:grid-cols-2">
            {researchProjects.map((project) => (
              <article
                key={project.id}
                className="rounded-xl border border-white/10 bg-[#0c1120] p-4"
              >
                <h4 className="font-medium text-white">{project.title}</h4>
                {project.description && (
                  <p className="mt-2 text-sm leading-6 text-gray-400">
                    {project.description}
                  </p>
                )}
                <p className="mt-2 text-xs text-gray-500">
                  {project.technologies.join(" · ")}
                </p>
              </article>
            ))}
          </div>
        ) : (
          <p className="mt-2 text-sm text-gray-500">
            No research projects added yet. Set a project type to research to
            list it here.
          </p>
        )}
        <div className="space-y-3">
          {publications.map((publication) => (
            <article
              key={publication.id}
              className="rounded-xl border border-white/10 bg-[#0c1120] p-4"
            >
              <div className="flex flex-wrap justify-between gap-3">
                <div>
                  <h3 className="font-semibold text-white">
                    {publication.title}
                  </h3>
                  <p className="mt-1 text-sm text-gray-400">
                    {publication.venue || "Venue not provided"} ·{" "}
                    {formatDate(publication.published_at)}
                  </p>
                  {publication.research_project && (
                    <p className="mt-2 text-sm text-gray-400">
                      Project: {publication.research_project}
                    </p>
                  )}
                  {publication.doi && (
                    <p className="mt-1 text-xs text-gray-500">
                      DOI: {publication.doi}
                    </p>
                  )}
                </div>
                <div className="flex gap-2">
                  <button
                    type="button"
                    className={buttonClass}
                    onClick={() => {
                      setPublicationDraft({
                        title: publication.title,
                        research_project: publication.research_project ?? "",
                        doi: publication.doi ?? "",
                        venue: publication.venue ?? "",
                        published_at: publication.published_at ?? "",
                        url: publication.url ?? "",
                      });
                      setEditingPublicationId(publication.id);
                    }}
                  >
                    Edit
                  </button>
                  <button
                    type="button"
                    className={buttonClass}
                    onClick={() => void deletePublication(publication.id)}
                  >
                    Remove
                  </button>
                </div>
              </div>
              {publication.url && (
                <a
                  className="mt-2 inline-block text-sm text-cyan-300 hover:text-cyan-200"
                  href={publication.url}
                  target="_blank"
                  rel="noreferrer"
                >
                  Open publication
                </a>
              )}
            </article>
          ))}
          {!publications.length && (
            <p className="text-sm text-gray-500">No publications added yet.</p>
          )}
        </div>
        <form
          onSubmit={(event) => void submitPublication(event)}
          className="mt-6 border-t border-white/10 pt-5"
        >
          <h3 className="mb-4 text-sm font-semibold text-gray-200">
            {editingPublicationId ? "Edit publication" : "Add publication"}
          </h3>
          <div className="grid gap-3 sm:grid-cols-2">
            <TextField
              label="Title"
              value={publicationDraft.title}
              onChange={(value) =>
                setPublicationDraft((current) => ({ ...current, title: value }))
              }
            />
            <TextField
              label="Research project"
              value={publicationDraft.research_project}
              onChange={(value) =>
                setPublicationDraft((current) => ({
                  ...current,
                  research_project: value,
                }))
              }
            />
            <TextField
              label="DOI"
              value={publicationDraft.doi}
              onChange={(value) =>
                setPublicationDraft((current) => ({ ...current, doi: value }))
              }
            />
            <TextField
              label="Conference or journal"
              value={publicationDraft.venue}
              onChange={(value) =>
                setPublicationDraft((current) => ({ ...current, venue: value }))
              }
            />
            <TextField
              label="Publication date"
              type="date"
              value={publicationDraft.published_at}
              onChange={(value) =>
                setPublicationDraft((current) => ({
                  ...current,
                  published_at: value,
                }))
              }
            />
            <TextField
              label="Publication URL"
              type="url"
              value={publicationDraft.url}
              onChange={(value) =>
                setPublicationDraft((current) => ({ ...current, url: value }))
              }
            />
          </div>
          <div className="mt-4 flex gap-2">
            <button className="rounded-xl bg-cyan-500 px-4 py-2.5 text-sm font-semibold text-white">
              {editingPublicationId ? "Save publication" : "Add publication"}
            </button>
            {editingPublicationId && (
              <button
                type="button"
                className={buttonClass}
                onClick={() => {
                  setPublicationDraft(emptyPublication);
                  setEditingPublicationId(null);
                }}
              >
                Cancel
              </button>
            )}
          </div>
        </form>
      </section>

      <section id="credentials" className={sectionClass}>
        <SectionTitle title="Certifications & achievements" />
        <div className="grid gap-3 sm:grid-cols-2">
          {records.map((record) => (
            <article
              key={record.id}
              className="rounded-xl border border-white/10 bg-[#0c1120] p-4"
            >
              <p className="text-xs font-semibold uppercase tracking-widest text-violet-300">
                {record.record_type.toLocaleLowerCase()}
              </p>
              <h3 className="mt-2 font-semibold text-white">{record.title}</h3>
              <p className="mt-1 text-sm text-gray-400">
                {record.issuing_organization || "Organization not provided"} ·{" "}
                {formatDate(record.occurred_at)}
              </p>
              {record.description && (
                <p className="mt-3 whitespace-pre-wrap text-sm leading-6 text-gray-400">
                  {record.description}
                </p>
              )}
              <div className="mt-3 flex gap-3 text-sm">
                <button
                  type="button"
                  className="text-gray-400 hover:text-white"
                  onClick={() => {
                    setRecordDraft({
                      record_type: record.record_type,
                      title: record.title,
                      issuing_organization: record.issuing_organization ?? "",
                      credential_url: record.credential_url ?? "",
                      occurred_at: record.occurred_at?.slice(0, 10) ?? "",
                      description: record.description ?? "",
                    });
                    setEditingRecordId(record.id);
                  }}
                >
                  Edit
                </button>
                <button
                  type="button"
                  className="text-gray-400 hover:text-rose-300"
                  onClick={() => void deleteRecord(record.id)}
                >
                  Remove
                </button>
                {record.credential_url && (
                  <a
                    className="text-cyan-300"
                    href={record.credential_url}
                    target="_blank"
                    rel="noreferrer"
                  >
                    Credential
                  </a>
                )}
              </div>
            </article>
          ))}
          {!records.length && (
            <p className="text-sm text-gray-500">
              No certificates or achievements added yet.
            </p>
          )}
        </div>
        <form
          onSubmit={(event) => void submitRecord(event)}
          className="mt-6 border-t border-white/10 pt-5"
        >
          <h3 className="mb-4 text-sm font-semibold text-gray-200">
            {editingRecordId ? "Edit record" : "Add record"}
          </h3>
          <div className="grid gap-3 sm:grid-cols-2">
            <label className="text-sm text-gray-300">
              Record type
              <select
                className={`${inputClass} mt-2`}
                value={recordDraft.record_type}
                onChange={(event) =>
                  setRecordDraft((current) => ({
                    ...current,
                    record_type: event.target
                      .value as RecordForm["record_type"],
                  }))
                }
              >
                <option value="CERTIFICATION">Certification</option>
                <option value="ACHIEVEMENT">Achievement</option>
              </select>
            </label>
            <TextField
              label="Title"
              value={recordDraft.title}
              onChange={(value) =>
                setRecordDraft((current) => ({ ...current, title: value }))
              }
            />
            <TextField
              label="Issuing organization"
              value={recordDraft.issuing_organization}
              onChange={(value) =>
                setRecordDraft((current) => ({
                  ...current,
                  issuing_organization: value,
                }))
              }
            />
            <TextField
              label="Issue or achievement date"
              type="date"
              value={recordDraft.occurred_at}
              onChange={(value) =>
                setRecordDraft((current) => ({
                  ...current,
                  occurred_at: value,
                }))
              }
            />
            <TextField
              label="Credential URL"
              type="url"
              value={recordDraft.credential_url}
              onChange={(value) =>
                setRecordDraft((current) => ({
                  ...current,
                  credential_url: value,
                }))
              }
            />
          </div>
          <div className="mt-3">
            <TextAreaField
              label="Description"
              rows={3}
              value={recordDraft.description}
              onChange={(value) =>
                setRecordDraft((current) => ({
                  ...current,
                  description: value,
                }))
              }
            />
          </div>
          <div className="mt-4 flex gap-2">
            <button className="rounded-xl bg-cyan-500 px-4 py-2.5 text-sm font-semibold text-white">
              {editingRecordId ? "Save record" : "Add record"}
            </button>
            {editingRecordId && (
              <button
                type="button"
                className={buttonClass}
                onClick={() => {
                  setRecordDraft(emptyRecord);
                  setEditingRecordId(null);
                }}
              >
                Cancel
              </button>
            )}
          </div>
        </form>
      </section>

      <section id="visibility" className={sectionClass}>
        <SectionTitle
          title="Profile visibility"
          detail="Public profiles are private by default. CGPA remains private unless you explicitly enable it."
        />
        <div className="divide-y divide-white/10">
          {(
            [
              [
                "profile_public",
                "Public profile",
                "Allow the share link to display selected profile sections.",
              ],
              [
                "leaderboard_visible",
                "Alumni leaderboard",
                "Preserve your existing opt-in leaderboard visibility.",
              ],
              [
                "skills_discoverable",
                "Teammate discovery",
                "Allow your skills to be considered by team matching.",
              ],
              [
                "education_public",
                "Education details",
                "Show university, degree, department, and study dates.",
              ],
              [
                "cgpa_public",
                "CGPA",
                "Separately control whether your CGPA appears publicly.",
              ],
              [
                "skills_public",
                "Skills",
                "Show your skills and proficiency levels.",
              ],
              [
                "experience_public",
                "Experience",
                "Show your jobs, internships, research, and teaching.",
              ],
              [
                "projects_public",
                "Projects",
                "Show only projects marked public and active or completed.",
              ],
              [
                "publications_public",
                "Research & publications",
                "Show publications, ORCID, and Scholar links.",
              ],
              [
                "records_public",
                "Certifications & achievements",
                "Show your saved credentials and achievements.",
              ],
            ] as const
          ).map(([field, label, detail]) => (
            <label
              key={field}
              className="flex items-center justify-between gap-4 py-3"
            >
              <span>
                <span className="block text-sm font-medium text-gray-200">
                  {label}
                </span>
                <span className="mt-1 block text-xs text-gray-500">
                  {detail}
                </span>
              </span>
              <input
                type="checkbox"
                checked={Boolean(profile[field])}
                onChange={(event) =>
                  void saveVisibility(field, event.target.checked)
                }
                aria-label={label}
                className="h-4 w-4 accent-cyan-400"
              />
            </label>
          ))}
        </div>
        <div className="mt-5 flex flex-wrap items-center gap-3 border-t border-white/10 pt-4">
          <span className="text-sm text-gray-400">Share URL</span>
          {profile.profile_public ? (
            <a
              href={sharePath}
              className="break-all text-sm text-cyan-300 hover:text-cyan-200"
            >
              {sharePath}
            </a>
          ) : (
            <span className="text-sm text-gray-500">
              Enable public profile to activate your share link.
            </span>
          )}
          <button
            type="button"
            className={buttonClass}
            disabled={!profile.profile_public}
            onClick={() => void copyShareLink()}
          >
            Copy link
          </button>
        </div>
      </section>

      {loadingSections && (
        <p role="status" className="text-sm text-gray-500">
          Loading saved profile sections…
        </p>
      )}
    </div>
  );
}
