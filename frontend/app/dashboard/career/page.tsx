
"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  apiRequest,
  type CareerGuidance,
  type Opportunity,
  type User,
} from "@/lib/api";
type Application = { opportunity_id: string; status: string };

export default function CareerPage() {
  const [activeTab, setActiveTab] = useState("Career Paths");
  const [opportunities, setOpportunities] = useState<Opportunity[]>([]);
  const [savedOpportunities, setSavedOpportunities] = useState<string[]>([]);
  const [applications, setApplications] = useState<string[]>([]);
  const [guidance, setGuidance] = useState<CareerGuidance[]>([]);
  const [isStudent, setIsStudent] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  useEffect(() => {
    apiRequest<User>("/auth/me").then(async (currentUser) => {
      const student = currentUser.role.toUpperCase() === "STUDENT";
      setIsStudent(student);
      const [items, mine] = await Promise.all([
        apiRequest<Opportunity[]>("/opportunities?limit=100"),
        apiRequest<Application[]>("/opportunities/applications/me?limit=100"),
      ]);
      setOpportunities(items.filter((item) => item.status === "PUBLISHED"));
      setApplications(mine.map((item) => item.opportunity_id));
      if (student) {
        const publishedGuidance = await apiRequest<CareerGuidance[]>(
          "/alumni/guidance?limit=100",
        );
        setGuidance(publishedGuidance);
      }
    }).catch((reason: unknown) => setError(reason instanceof Error ? reason.message : "Could not load career opportunities."));
  }, []);

  function toggleOpportunity(id: string) {
    setSavedOpportunities((previous) =>
      previous.includes(id)
        ? previous.filter((item) => item !== id)
        : [...previous, id]
    );
  }

  async function apply(id: string) {
    try {
      await apiRequest(`/opportunities/${id}/applications`, { method: "POST", body: JSON.stringify({}) });
      setApplications((items) => [...items, id]);
      setNotice("Application submitted.");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not submit application.");
    }
  }

  return (
    <div className="space-y-8">
      {/* Heading */}
      <section>
        <p className="text-sm font-medium text-teal-300">
          CAREER DEVELOPMENT
        </p>

        <h1 className="mt-2 text-3xl font-bold">Career Hub</h1>

        <p className="mt-3 max-w-2xl text-sm leading-6 text-gray-400">
          Explore career paths, understand required skills and discover
          opportunities that can support your professional development.
        </p>
      </section>
      {error && <p role="alert" className="text-sm text-rose-300">{error}</p>}
      {notice && <p role="status" className="text-sm text-emerald-300">{notice}</p>}

      {/* Statistics */}
      <section className="grid gap-4 sm:grid-cols-3">
        {[
          { label: "Career Paths", value: "AI assistant" },
          { label: "Published Opportunities", value: String(opportunities.length).padStart(2, "0") },
          {
            label: "Saved Items",
            value: String(savedOpportunities.length).padStart(2, "0"),
          },
        ].map((stat) => (
          <div
            key={stat.label}
            className="rounded-2xl border border-white/10 bg-white/[0.035] p-5"
          >
            <p className="text-sm text-gray-400">{stat.label}</p>
            <h2 className="mt-3 text-3xl font-bold">{stat.value}</h2>
          </div>
        ))}
      </section>

      {/* Tabs */}
      <section className="flex flex-wrap gap-2 border-b border-white/10 pb-4">
        {["Career Paths", "Opportunities", "My Saved Items", ...(isStudent ? ["Career Guidance", "Mentorship"] : [])].map((tab) => (
          <button
            key={tab}
            type="button"
            onClick={() => setActiveTab(tab)}
            className={`rounded-xl px-4 py-2 text-sm transition ${
              activeTab === tab
                ? "bg-emerald-500 text-white"
                : "border border-white/10 text-gray-400 hover:text-white"
            }`}
          >
            {tab}
          </button>
        ))}
      </section>

      {/* Career paths */}
      {activeTab === "Career Paths" && (
        <section className="space-y-5">
          <div>
            <h2 className="text-xl font-semibold">Explore Career Paths</h2>
            <p className="mt-1 text-sm text-gray-400">
              Discover different professional directions and their required skills.
            </p>
          </div>

          <div className="grid gap-5 lg:grid-cols-2">
<<<<<<< HEAD
            <article className="rounded-2xl border border-violet-400/20 bg-white/[0.035] p-5 hover:border-violet-400/40 lg:col-span-2">
              <span className="rounded-full bg-violet-400/10 px-3 py-1 text-xs text-violet-300">Career Agent</span>
              <h3 className="mt-5 text-xl font-semibold">Personalized career paths</h3>
              <p className="mt-2 text-sm leading-6 text-gray-400">Career path recommendations and skill-gap analysis are generated for your profile by the Career Agent. This backend does not publish a static career-path catalog.</p>
              <Link href="/dashboard/ai" className="mt-5 inline-flex rounded-xl bg-violet-500 px-5 py-3 text-sm font-medium">Ask the Career Agent →</Link>
            </article>
=======
            {careers.map((career) => {
              const isSaved = savedCareers.includes(career.id);

              return (
                <article
                  key={career.id}
                  className="rounded-2xl border border-white/10 bg-white/[0.035] p-5 hover:border-emerald-400/40"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="rounded-full bg-emerald-400/10 px-3 py-1 text-xs text-emerald-300">
                      {career.category}
                    </span>
                    <span className="text-xs text-gray-400">
                      {career.level}
                    </span>
                  </div>

                  <h3 className="mt-5 text-xl font-semibold">
                    {career.title}
                  </h3>

                  <p className="mt-2 text-sm leading-6 text-gray-400">
                    {career.description}
                  </p>

                  <div className="mt-5">
                    <p className="text-xs font-semibold text-gray-400">
                      REQUIRED SKILLS
                    </p>

                    <div className="mt-3 flex flex-wrap gap-2">
                      {career.skills.map((skill) => (
                        <span
                          key={skill}
                          className="rounded-lg border border-white/10 bg-[#073b36] px-3 py-2 text-xs text-gray-300"
                        >
                          {skill}
                        </span>
                      ))}
                    </div>
                  </div>

                  <div className="mt-5">
                    <div className="flex justify-between text-xs">
                      <span className="text-gray-400">
                        Example skill match
                      </span>
                      <span className="text-teal-300">{career.match}%</span>
                    </div>

                    <div className="mt-2 h-2 overflow-hidden rounded-full bg-white/10">
                      <div
                        className="h-full rounded-full bg-teal-400"
                        style={{ width: `${career.match}%` }}
                      />
                    </div>
                  </div>

                  <button
                    type="button"
                    onClick={() => toggleCareer(career.id)}
                    className={`mt-5 w-full rounded-xl border px-4 py-3 text-sm transition ${
                      isSaved
                        ? "border-teal-400/30 bg-teal-400/10 text-teal-300"
                        : "border-white/10 bg-white/[0.04] text-gray-300 hover:border-emerald-400/40"
                    }`}
                  >
                    {isSaved ? "Saved ✓" : "Save Career Path"}
                  </button>
                </article>
              );
            })}
>>>>>>> origin/main
          </div>
        </section>
      )}

      {/* Opportunities */}
      {activeTab === "Opportunities" && (
        <section className="space-y-5">
          <div>
            <h2 className="text-xl font-semibold">Career Opportunities</h2>
            <p className="mt-1 text-sm text-gray-400">
              Published opportunities returned by the T2S opportunity service.
            </p>
          </div>

          {opportunities.map((opportunity) => {
            const isSaved = savedOpportunities.includes(opportunity.id);

            return (
              <article
                key={opportunity.id}
                className="rounded-2xl border border-white/10 bg-white/[0.035] p-5"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
<<<<<<< HEAD
                  <span className="rounded-full bg-cyan-400/10 px-3 py-1 text-xs text-cyan-300">
                    {opportunity.opportunity_type}
=======
                  <span className="rounded-full bg-teal-400/10 px-3 py-1 text-xs text-teal-300">
                    {opportunity.type}
>>>>>>> origin/main
                  </span>
                  <span className="text-xs text-gray-500">
                    {opportunity.location || "Location not specified"}
                  </span>
                </div>

                <h3 className="mt-4 text-lg font-semibold">
                  {opportunity.title}
                </h3>

                <p className="mt-2 text-sm text-gray-400">
                  {opportunity.organization}
                </p>

                <p className="mt-2 text-sm text-gray-500">
                  {opportunity.deadline ? `Deadline: ${new Date(opportunity.deadline).toLocaleDateString()}` : "No deadline specified"}
                </p>

                <p className="mt-3 text-sm text-gray-400">{opportunity.description}</p>

                {opportunity.application_url && <a className="mt-3 inline-block text-sm text-cyan-300" href={opportunity.application_url} target="_blank" rel="noreferrer">External application →</a>}

                <button
                  type="button"
                  onClick={() => toggleOpportunity(opportunity.id)}
                  className="mt-5 rounded-xl border border-white/10 px-4 py-3 text-sm text-gray-300 hover:border-teal-400/40"
                >
                  {isSaved ? "Saved ✓" : "Save Opportunity"}
                </button>
                <button type="button" disabled={applications.includes(opportunity.id)} onClick={() => void apply(opportunity.id)} className="ml-3 mt-5 rounded-xl bg-violet-500 px-4 py-3 text-sm text-white disabled:opacity-50">{applications.includes(opportunity.id) ? "Applied" : "Apply on T2S"}</button>
              </article>
            );
          })}
        </section>
      )}

      {/* Saved items */}
      {activeTab === "Career Guidance" && isStudent && (
        <section className="space-y-5">
          <div>
            <h2 className="text-xl font-semibold">Alumni career guidance</h2>
            <p className="mt-1 text-sm text-gray-400">Published advice from alumni. These posts are stored in the platform database.</p>
          </div>
          {guidance.map((item) => (
            <article key={item.id} className="rounded-2xl border border-white/10 bg-white/[0.035] p-5">
              <span className="rounded-full bg-cyan-400/10 px-3 py-1 text-xs text-cyan-300">{item.topic.replaceAll("_", " ")}</span>
              <h3 className="mt-4 text-lg font-semibold">{item.title}</h3>
              <p className="mt-1 text-xs text-gray-500">Shared by {item.alumni_name}</p>
              <p className="mt-4 whitespace-pre-wrap text-sm leading-6 text-gray-300">{item.content}</p>
            </article>
          ))}
          {!guidance.length && <p className="text-sm text-gray-500">No published guidance is available yet.</p>}
        </section>
      )}

      {activeTab === "Mentorship" && isStudent && (
        <section className="rounded-2xl border border-white/10 bg-white/[0.035] p-6">
          <h2 className="text-xl font-semibold">Alumni Mentorship</h2>
          <p className="mt-2 max-w-2xl text-sm leading-6 text-gray-400">
            Browse alumni profiles, filter by their experience and skills, send a personal request, and keep track of decisions from your mentorship workspace.
          </p>
          <Link href="/dashboard/mentorship" className="mt-5 inline-flex rounded-xl bg-violet-500 px-5 py-3 text-sm font-medium hover:bg-violet-600">
            Open alumni directory →
          </Link>
        </section>
      )}

      {activeTab === "My Saved Items" && (
        <section className="space-y-5">
          <h2 className="text-xl font-semibold">My Saved Items</h2>

          {savedOpportunities.length === 0 ? (
            <div className="rounded-2xl border border-white/10 p-8 text-center">
              <p className="font-medium">No saved items yet</p>
              <p className="mt-2 text-sm text-gray-400">
                Save a career path or opportunity to see it here.
              </p>
            </div>
          ) : (
            <>
              {opportunities
                .filter((item) => savedOpportunities.includes(item.id))
                .map((item) => (
                  <div
                    key={item.id}
                    className="rounded-xl border border-white/10 bg-white/[0.035] p-4"
                  >
                    <p className="font-medium">{item.title}</p>
                    <p className="mt-1 text-xs text-gray-400">Opportunity</p>
                  </div>
                ))}
            </>
          )}
        </section>
      )}
    </div>
  );
}
