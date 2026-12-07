"use client";

import { useEffect, useState } from "react";
import {
  ApiError,
  apiRequest,
  type NamedItem,
  type Profile,
  type User,
} from "@/lib/api";
import StudentProfessionalProfile from "@/components/StudentProfessionalProfile";

export default function ProfilePage() {
  const [user, setUser] = useState<User | null>(null);
  const [profile, setProfile] = useState<Profile | null>(null);
  const [department, setDepartment] = useState("");
  const [semester, setSemester] = useState("");
  const [bio, setBio] = useState("");
  const [leaderboardVisible, setLeaderboardVisible] = useState(false);
  const [skills, setSkills] = useState<NamedItem[]>([]);
  const [interests, setInterests] = useState<NamedItem[]>([]);

  const [newSkill, setNewSkill] = useState("");
  const [newInterest, setNewInterest] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    const loadProfile = async () => {
      try {
        const currentUser = await apiRequest<User>("/auth/me");
        let currentProfile: Profile;
        try {
          currentProfile = await apiRequest<Profile>("/profiles/me");
        } catch (reason) {
          if (!(reason instanceof ApiError && reason.status === 404))
            throw reason;
          currentProfile = await apiRequest<Profile>("/profiles/me", {
            method: "PUT",
            body: JSON.stringify({}),
          });
        }
        if (!active) return;
        setUser(currentUser);
        setProfile(currentProfile);
        setDepartment(currentProfile.department ?? "");
        setSemester(currentProfile.semester ?? "");
        setBio(currentProfile.bio ?? currentProfile.introduction ?? "");
        setLeaderboardVisible(currentProfile.leaderboard_visible ?? false);
      } catch (reason) {
        if (active)
          setError(
            reason instanceof Error
              ? reason.message
              : "Could not load your profile.",
          );
      }
    };
    void loadProfile();
    return () => {
      active = false;
    };
  }, []);

  function addSkill() {
    const value = newSkill.trim();

    if (
      value &&
      !skills.some((item) => item.name.toLowerCase() === value.toLowerCase())
    ) {
      apiRequest<NamedItem[]>("/profiles/me/skills", {
        method: "PUT",
        body: JSON.stringify({ names: [value] }),
      })
        .then((items) => {
          setSkills((previous) => [
            ...previous,
            ...items.filter(
              (item) => !previous.some((saved) => saved.id === item.id),
            ),
          ]);
          setMessage(
            "Skill saved. Existing skills are not returned by the backend.",
          );
          setError("");
        })
        .catch((reason: unknown) =>
          setError(
            reason instanceof Error ? reason.message : "Could not save skill.",
          ),
        );
      setNewSkill("");
    }
  }

  async function removeSkill(skill: NamedItem) {
    try {
      await apiRequest(`/profiles/me/skills/${skill.id}`, { method: "DELETE" });
      setSkills((previous) => previous.filter((item) => item.id !== skill.id));
    } catch (reason) {
      setError(
        reason instanceof Error ? reason.message : "Could not remove skill.",
      );
    }
  }

  function addInterest() {
    const value = newInterest.trim();

    if (
      value &&
      !interests.some((item) => item.name.toLowerCase() === value.toLowerCase())
    ) {
      apiRequest<NamedItem[]>("/profiles/me/interests", {
        method: "PUT",
        body: JSON.stringify({ names: [value] }),
      })
        .then((items) => {
          setInterests((previous) => [
            ...previous,
            ...items.filter(
              (item) => !previous.some((saved) => saved.id === item.id),
            ),
          ]);
          setMessage(
            "Interest saved. Existing interests are not returned by the backend.",
          );
          setError("");
        })
        .catch((reason: unknown) =>
          setError(
            reason instanceof Error
              ? reason.message
              : "Could not save interest.",
          ),
        );
      setNewInterest("");
    }
  }

  async function removeInterest(interest: NamedItem) {
    try {
      await apiRequest(`/profiles/me/interests/${interest.id}`, {
        method: "DELETE",
      });
      setInterests((previous) =>
        previous.filter((item) => item.id !== interest.id),
      );
    } catch (reason) {
      setError(
        reason instanceof Error ? reason.message : "Could not remove interest.",
      );
    }
  }

  const completedFields = [
    user?.full_name ?? "",
    user?.email ?? "",
    department,
    semester,
    bio,
  ].filter((value) => value.trim() !== "").length;

  const profileProgress = Math.round(
    ((completedFields +
      (skills.length > 0 ? 1 : 0) +
      (interests.length > 0 ? 1 : 0)) /
      8) *
      100,
  );

  async function saveProfile() {
    if (!profile) return;
    const payload =
      profile.profile_type === "student"
        ? { department, semester, bio, leaderboard_visible: leaderboardVisible }
        : profile.profile_type === "teacher"
          ? { department, introduction: bio }
          : { bio };
    try {
      const updated = await apiRequest<Profile>("/profiles/me", {
        method: "PUT",
        body: JSON.stringify(payload),
      });
      setProfile(updated);
      setMessage("Profile changes saved.");
      setError("");
    } catch (reason) {
      setError(
        reason instanceof Error ? reason.message : "Could not save profile.",
      );
    }
  }

  if (profile?.profile_type === "student" && user) {
    return <StudentProfessionalProfile user={user} initialProfile={profile} />;
  }

  return (
    <div className="space-y-8">
      {/* Page Heading */}
      <section>
<<<<<<< HEAD
        <p className="text-sm font-medium text-cyan-300">
          {profile?.profile_type?.toUpperCase() ?? "ACCOUNT"} PROFILE
=======
        <p className="text-sm font-medium text-teal-300">
          STUDENT ACCOUNT
>>>>>>> origin/main
        </p>

        <h1 className="mt-2 text-3xl font-bold">My Profile</h1>

        <p className="mt-2 text-gray-400">
          Manage your personal information, technical skills and academic
          interests.
        </p>
      </section>
      {error && (
        <p role="alert" className="text-sm text-rose-300">
          {error}
        </p>
      )}

      {/* Profile Overview */}
      <section className="rounded-2xl border border-white/10 bg-white/[0.04] p-6">
        <div className="flex flex-col gap-5 sm:flex-row sm:items-center">
<<<<<<< HEAD
          <div className="flex h-20 w-20 shrink-0 items-center justify-center rounded-2xl bg-violet-500/20 text-3xl font-bold text-violet-300">
            {user?.full_name.trim().charAt(0).toUpperCase() || "T"}
=======

          <div className="flex h-20 w-20 shrink-0 items-center justify-center rounded-2xl bg-emerald-500/20 text-3xl font-bold text-emerald-300">
            {name.trim().charAt(0).toUpperCase() || "S"}
>>>>>>> origin/main
          </div>

          <div className="min-w-0 flex-1">
            <h2 className="text-2xl font-semibold">
              {user?.full_name || "Loading profile…"}
            </h2>

            <p className="mt-2 text-sm text-gray-400">
              {department || "Department not set"} · University information is
              not available in this profile API
            </p>

<<<<<<< HEAD
            <p className="mt-1 text-sm text-cyan-300">
              {semester || user?.role}
            </p>
          </div>

          <div className="rounded-xl border border-violet-400/20 bg-violet-400/5 p-4">
            <p className="text-xs text-gray-400">PROFILE COMPLETION</p>
=======
            <p className="mt-1 text-sm text-teal-300">
              {semester}
            </p>
          </div>

          <div className="rounded-xl border border-emerald-400/20 bg-emerald-400/5 p-4">
            <p className="text-xs text-gray-400">
              PROFILE COMPLETION
            </p>
>>>>>>> origin/main

            <p className="mt-2 text-2xl font-bold text-emerald-300">
              {profileProgress}%
            </p>
          </div>
        </div>

        <div className="mt-6 h-2 overflow-hidden rounded-full bg-white/10">
          <div
            className="h-full rounded-full bg-emerald-400 transition-all"
            style={{ width: `${profileProgress}%` }}
          />
        </div>
      </section>

      {profile?.profile_type === "student" && (
        <section className="rounded-2xl border border-cyan-400/20 bg-cyan-400/[0.04] p-6">
          <h2 className="text-xl font-semibold">Student profile visibility</h2>
          <p className="mt-2 text-sm leading-6 text-gray-400">
            Opting in makes your profile available in the alumni leaderboard,
            including academic ranking, skills, public projects, achievements,
            courses, and learning activities. You can change this setting at any
            time.
          </p>
          <label className="mt-4 flex items-center gap-3 text-sm text-gray-200">
            <input
              type="checkbox"
              checked={leaderboardVisible}
              onChange={(event) => setLeaderboardVisible(event.target.checked)}
            />
            Show my profile in the alumni leaderboard
          </label>
        </section>
      )}

      {/* Personal Information */}
      <section className="rounded-2xl border border-white/10 bg-white/[0.04] p-6">
        <div className="mb-6">
          <h2 className="text-xl font-semibold">Personal Information</h2>

          <p className="mt-1 text-sm text-gray-400">
            Update your basic student information.
          </p>
        </div>

        <div className="grid gap-5 sm:grid-cols-2">
          <div>
            <label className="mb-2 block text-sm text-gray-300">
              Full Name
            </label>

            <input
<<<<<<< HEAD
              value={user?.full_name ?? ""}
              readOnly
              className="w-full rounded-xl border border-white/10 bg-[#0c1120] px-4 py-3 text-sm text-gray-400 outline-none"
=======
              value={name}
              onChange={(event) => setName(event.target.value)}
              className="w-full rounded-xl border border-white/10 bg-[#073b36] px-4 py-3 text-sm text-white outline-none focus:border-teal-400"
              placeholder="Enter your name"
>>>>>>> origin/main
            />
          </div>

          <div>
            <label className="mb-2 block text-sm text-gray-300">
              Email Address
            </label>

            <input
              type="email"
<<<<<<< HEAD
              value={user?.email ?? ""}
              readOnly
              className="w-full rounded-xl border border-white/10 bg-[#0c1120] px-4 py-3 text-sm text-gray-400 outline-none"
=======
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              className="w-full rounded-xl border border-white/10 bg-[#073b36] px-4 py-3 text-sm text-white outline-none focus:border-teal-400"
              placeholder="Enter your email"
>>>>>>> origin/main
            />
          </div>

          <div>
            <label className="mb-2 block text-sm text-gray-300">
              University
            </label>

            <input
<<<<<<< HEAD
              value="Not provided by this backend"
              readOnly
              className="w-full rounded-xl border border-white/10 bg-[#0c1120] px-4 py-3 text-sm text-gray-500 outline-none"
=======
              value={university}
              onChange={(event) => setUniversity(event.target.value)}
              className="w-full rounded-xl border border-white/10 bg-[#073b36] px-4 py-3 text-sm text-white outline-none focus:border-teal-400"
>>>>>>> origin/main
            />
          </div>

          <div>
            <label className="mb-2 block text-sm text-gray-300">
              Department
            </label>

            <input
              value={department}
              onChange={(event) => setDepartment(event.target.value)}
              className="w-full rounded-xl border border-white/10 bg-[#073b36] px-4 py-3 text-sm text-white outline-none focus:border-teal-400"
            />
          </div>

          <div>
            <label className="mb-2 block text-sm text-gray-300">
              Current Semester
            </label>

            <input
              value={semester}
              onChange={(event) => setSemester(event.target.value)}
              className="w-full rounded-xl border border-white/10 bg-[#073b36] px-4 py-3 text-sm text-white outline-none focus:border-teal-400"
            />
          </div>
        </div>

        <div className="mt-5">
          <label className="mb-2 block text-sm text-gray-300">About Me</label>

          <textarea
            value={bio}
            onChange={(event) => setBio(event.target.value)}
            rows={4}
            className="w-full resize-y rounded-xl border border-white/10 bg-[#073b36] px-4 py-3 text-sm text-white outline-none focus:border-teal-400"
            placeholder="Write something about yourself..."
          />
        </div>
      </section>

      {/* Technical Skills */}
      <section className="rounded-2xl border border-white/10 bg-white/[0.04] p-6">
        <h2 className="text-xl font-semibold">Technical Skills</h2>

        <p className="mt-1 text-sm text-gray-400">
          Add the technologies and programming languages you know.
        </p>

        <div className="mt-5 flex flex-col gap-3 sm:flex-row">
          <input
            value={newSkill}
            onChange={(event) => setNewSkill(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter") {
                event.preventDefault();
                addSkill();
              }
            }}
            placeholder="Example: Python"
            className="min-w-0 flex-1 rounded-xl border border-white/10 bg-[#073b36] px-4 py-3 text-sm text-white outline-none focus:border-teal-400"
          />

          <button
            type="button"
            onClick={addSkill}
            className="rounded-xl bg-emerald-500 px-5 py-3 text-sm font-medium text-white hover:bg-emerald-600"
          >
            + Add Skill
          </button>
        </div>

        <div className="mt-5 flex flex-wrap gap-3">
          {skills.map((skill) => (
            <span
<<<<<<< HEAD
              key={skill.id}
              className="flex items-center gap-2 rounded-xl border border-cyan-400/20 bg-cyan-400/10 px-4 py-2 text-sm text-cyan-300"
=======
              key={skill}
              className="flex items-center gap-2 rounded-xl border border-teal-400/20 bg-teal-400/10 px-4 py-2 text-sm text-teal-300"
>>>>>>> origin/main
            >
              {skill.name}

              <button
                type="button"
                onClick={() => void removeSkill(skill)}
                aria-label={`Remove ${skill.name}`}
                className="text-gray-400 hover:text-red-400"
              >
                ×
              </button>
            </span>
          ))}
        </div>
      </section>

      {/* Research Interests */}
      <section className="rounded-2xl border border-white/10 bg-white/[0.04] p-6">
        <h2 className="text-xl font-semibold">Research & Career Interests</h2>

        <p className="mt-1 text-sm text-gray-400">
          Add topics that interest you academically or professionally.
        </p>

        <div className="mt-5 flex flex-col gap-3 sm:flex-row">
          <input
            value={newInterest}
            onChange={(event) => setNewInterest(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter") {
                event.preventDefault();
                addInterest();
              }
            }}
            placeholder="Example: Data Science"
            className="min-w-0 flex-1 rounded-xl border border-white/10 bg-[#073b36] px-4 py-3 text-sm text-white outline-none focus:border-teal-400"
          />

          <button
            type="button"
            onClick={addInterest}
            className="rounded-xl bg-emerald-500 px-5 py-3 text-sm font-medium text-white hover:bg-emerald-600"
          >
            + Add Interest
          </button>
        </div>

        <div className="mt-5 flex flex-wrap gap-3">
          {interests.map((interest) => (
            <span
<<<<<<< HEAD
              key={interest.id}
              className="flex items-center gap-2 rounded-xl border border-violet-400/20 bg-violet-400/10 px-4 py-2 text-sm text-violet-300"
=======
              key={interest}
              className="flex items-center gap-2 rounded-xl border border-emerald-400/20 bg-emerald-400/10 px-4 py-2 text-sm text-emerald-300"
>>>>>>> origin/main
            >
              {interest.name}

              <button
                type="button"
                onClick={() => void removeInterest(interest)}
                aria-label={`Remove ${interest.name}`}
                className="text-gray-400 hover:text-red-400"
              >
                ×
              </button>
            </span>
          ))}
        </div>
      </section>

      {/* Save Button */}
      <section className="flex flex-col items-start gap-3">
        <button
          type="button"
          onClick={saveProfile}
<<<<<<< HEAD
          disabled={!profile}
          className="rounded-xl bg-cyan-500 px-8 py-3 font-semibold text-white transition hover:bg-cyan-600 disabled:opacity-50"
=======
          className="rounded-xl bg-teal-500 px-8 py-3 font-semibold text-white transition hover:bg-teal-600"
>>>>>>> origin/main
        >
          Save Changes
        </button>

        {message && (
          <p className="text-sm text-teal-300" role="status">
            {message}
          </p>
        )}
        {!skills.length && (
          <p className="text-xs text-gray-500">
            Saved skills and interests cannot be loaded when this page opens
            because the API has no list retrieval endpoint.
          </p>
        )}
      </section>
    </div>
  );
}
