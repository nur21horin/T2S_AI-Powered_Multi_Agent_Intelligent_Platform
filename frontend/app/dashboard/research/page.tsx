
"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { apiRequest, type NamedItem, type Opportunity } from "@/lib/api";

type ResearchProject = { id: string; title: string; field: string; status: string; description: string; organization: string; deadline: string | null };
const papers: { title: string; field: string; year: string; type: string }[] = [];

const interests = [
  "Artificial Intelligence", "Machine Learning", "Web Development", "Cybersecurity", "Data Science", "Natural Language Processing",
];

export default function ResearchPage() {
  const [researchProjects, setResearchProjects] = useState<ResearchProject[]>([]);
  const [selectedInterests, setSelectedInterests] = useState<string[]>([]);
  const [interestIds, setInterestIds] = useState<Record<string, string>>({});

  const [joinedProjects, setJoinedProjects] = useState<string[]>([]);
  const [activeTab, setActiveTab] = useState("Projects");
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([
      apiRequest<Opportunity[]>("/opportunities?opportunity_type=RESEARCH&limit=100"),
      apiRequest<{ opportunity_id: string }[]>("/opportunities/applications/me?limit=100"),
    ]).then(([opportunities, applications]) => {
      setResearchProjects(opportunities.filter((item) => item.status === "PUBLISHED").map((item) => ({
        id: item.id, title: item.title, field: item.opportunity_type, status: item.status,
        description: item.description, organization: item.organization, deadline: item.deadline,
      })));
      setJoinedProjects(applications.map((item) => item.opportunity_id));
    }).catch((reason: unknown) => setError(reason instanceof Error ? reason.message : "Could not load research opportunities."));
  }, []);

  async function toggleInterest(interest: string) {
    if (selectedInterests.includes(interest)) {
      const id = interestIds[interest];
      if (id) {
        try { await apiRequest(`/profiles/me/interests/${id}`, { method: "DELETE" }); }
        catch (reason) { setError(reason instanceof Error ? reason.message : "Could not remove interest."); return; }
      }
      setSelectedInterests((previous) => previous.filter((item) => item !== interest));
      return;
    }
    try {
      const items = await apiRequest<NamedItem[]>("/profiles/me/interests", { method: "PUT", body: JSON.stringify({ names: [interest] }) });
      setInterestIds((previous) => ({ ...previous, [interest]: items[0]?.id ?? "" }));
      setSelectedInterests((previous) => [...previous, interest]);
    } catch (reason) { setError(reason instanceof Error ? reason.message : "Could not save interest."); }
  }

  async function toggleProject(id: string) {
    try {
      await apiRequest(`/opportunities/${id}/applications`, { method: "POST", body: JSON.stringify({}) });
      setJoinedProjects((previous) => [...previous, id]);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not apply to this research opportunity.");
    }
  }

  return (
    <div className="space-y-8">
      {/* Page heading */}
      <section>
        <p className="text-sm font-medium text-teal-300">
          RESEARCH AND INNOVATION
        </p>

        <h1 className="mt-2 text-3xl font-bold">
          Research Hub
        </h1>

        <p className="mt-3 max-w-2xl text-sm leading-6 text-gray-400">
          Discover research opportunities, explore academic topics,
          and connect with students who share your research interests.
        </p>
        <Link href="/dashboard/ai" className="mt-4 inline-flex rounded-xl bg-violet-500 px-4 py-3 text-sm">Ask the Research Agent →</Link>
      </section>
      {error && <p role="alert" className="text-sm text-rose-300">{error}</p>}

      {/* Statistics */}
      <section className="grid gap-4 sm:grid-cols-3">
        {[
          { label: "Research Opportunities", value: String(researchProjects.length).padStart(2, "0") },
          { label: "Research Papers", value: "Unavailable" },
          {
            label: "My Research Interests",
            value: String(selectedInterests.length).padStart(2, "0"),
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
        {["Projects", "Research Papers", "My Interests"].map((tab) => (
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

      {/* Research projects */}
      {activeTab === "Projects" && (
        <section className="space-y-5">
          <div>
            <h2 className="text-xl font-semibold">
              Available Research Projects
            </h2>
            <p className="mt-1 text-sm text-gray-400">
              Explore projects and express your interest in joining.
            </p>
          </div>

          <div className="grid gap-5 lg:grid-cols-2">
            {researchProjects.map((project) => {
              const isJoined = joinedProjects.includes(project.id);

              return (
                <article
                  key={project.id}
                  className="rounded-2xl border border-white/10 bg-white/[0.035] p-5 transition hover:border-emerald-400/40"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="rounded-full bg-emerald-400/10 px-3 py-1 text-xs text-emerald-300">
                      {project.field}
                    </span>

                    <span className="text-xs text-gray-400">
                      {project.status}
                    </span>
                  </div>

                  <h3 className="mt-5 text-lg font-semibold">
                    {project.title}
                  </h3>

                  <p className="mt-3 text-sm leading-6 text-gray-400">
                    {project.description}
                  </p>

                  <div className="mt-5 flex flex-wrap gap-4 border-t border-white/10 pt-4 text-xs text-gray-400">
                    <span>{project.organization}</span>
                    <span>{project.deadline ? `Deadline ${new Date(project.deadline).toLocaleDateString()}` : "No deadline"}</span>
                  </div>

                  <button
                    type="button"
                    onClick={() => void toggleProject(project.id)}
                    disabled={isJoined}
                    className={`mt-5 w-full rounded-xl px-4 py-3 text-sm font-medium transition ${
                      isJoined
                        ? "border border-teal-400/30 bg-teal-400/10 text-teal-300"
                        : "bg-emerald-500 text-white hover:bg-emerald-600"
                    }`}
                  >
                    {isJoined ? "Application Submitted ✓" : "Apply to Opportunity"}
                  </button>
                </article>
              );
            })}
          </div>
          {researchProjects.length === 0 && <div className="rounded-2xl border border-white/10 p-8 text-center text-sm text-gray-400">No published research opportunities are currently available.</div>}
        </section>
      )}

      {/* Research papers */}
      {activeTab === "Research Papers" && (
        <section className="space-y-4">
          <div>
            <h2 className="text-xl font-semibold">Research Paper Library</h2>
            <p className="mt-1 text-sm text-gray-400">
              The backend does not currently provide a research-paper library.
            </p>
          </div>

          {papers.map((paper) => (
            <article
              key={paper.title}
              className="rounded-2xl border border-white/10 bg-white/[0.035] p-5"
            >
              <div className="flex flex-wrap items-center justify-between gap-3">
                <span className="rounded-full bg-teal-400/10 px-3 py-1 text-xs text-teal-300">
                  {paper.type}
                </span>
                <span className="text-xs text-gray-500">{paper.year}</span>
              </div>

              <h3 className="mt-4 font-semibold">{paper.title}</h3>
              <p className="mt-2 text-sm text-gray-400">{paper.field}</p>
            </article>
          ))}
          <div role="status" className="rounded-2xl border border-amber-400/20 bg-amber-400/5 p-5 text-sm text-gray-400">Research papers and resource storage are unavailable. The original paper-list layout remains here without sample content.</div>
        </section>
      )}

      {/* Research interests */}
      {activeTab === "My Interests" && (
        <section className="rounded-2xl border border-white/10 bg-white/[0.035] p-6">
          <h2 className="text-xl font-semibold">Select Research Interests</h2>

          <p className="mt-2 text-sm text-gray-400">
            Select the research fields you are interested in exploring.
          </p>

          <div className="mt-5 flex flex-wrap gap-3">
            {interests.map((interest) => {
              const selected = selectedInterests.includes(interest);

              return (
                <button
                  key={interest}
                  type="button"
                  onClick={() => toggleInterest(interest)}
                  className={`rounded-xl border px-4 py-3 text-sm transition ${
                    selected
                      ? "border-emerald-400/50 bg-emerald-400/10 text-emerald-300"
                      : "border-white/10 bg-[#073b36] text-gray-400 hover:text-white"
                  }`}
                >
                  {selected ? "✓ " : "+ "}
                  {interest}
                </button>
              );
            })}
          </div>

          <p className="mt-6 text-sm text-gray-400">
            Selected interests: {selectedInterests.length}. Existing saved interests cannot be loaded because the backend has no interest-list read endpoint.
          </p>
        </section>
      )}
    </div>
  );
}
