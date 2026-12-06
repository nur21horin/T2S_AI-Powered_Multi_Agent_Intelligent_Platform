"use client";

import { useEffect, useState } from "react";

import { getPublicStudentProfile, type PublicStudentProfile } from "@/lib/api";

function displayDate(value: string | null): string {
  if (!value) return "Date not provided";
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? value
    : date.toLocaleDateString(undefined, {
        year: "numeric",
        month: "short",
        day: "numeric",
      });
}

export default function PublicStudentProfileView({
  userId,
}: {
  userId: string;
}) {
  const [profile, setProfile] = useState<PublicStudentProfile | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    getPublicStudentProfile(userId)
      .then((value) => {
        if (active) setProfile(value);
      })
      .catch((reason: unknown) => {
        if (active)
          setError(
            reason instanceof Error
              ? reason.message
              : "This profile is not available.",
          );
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [userId]);

  if (loading)
    return (
      <main className="mx-auto min-h-screen max-w-5xl px-5 py-16 text-sm text-gray-400">
        Loading public profile…
      </main>
    );
  if (!profile)
    return (
      <main className="mx-auto min-h-screen max-w-5xl px-5 py-16 text-center">
        <h1 className="text-2xl font-semibold text-white">
          Profile unavailable
        </h1>
        <p className="mt-3 text-sm text-gray-400">
          {error || "This profile is not public or could not be found."}
        </p>
      </main>
    );

  return (
    <main className="mx-auto min-h-screen max-w-5xl space-y-5 px-4 py-8 text-white sm:px-6">
      <header className="overflow-hidden rounded-2xl border border-white/10 bg-[#0c1120]">
        <div
          className="h-36 bg-gradient-to-r from-cyan-950 via-[#12233a] to-violet-950 sm:h-52"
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
        <div className="flex flex-col gap-4 px-5 pb-6 sm:flex-row sm:items-end sm:px-7">
          <div className="-mt-12 flex h-24 w-24 shrink-0 items-center justify-center rounded-2xl border-4 border-[#0c1120] bg-violet-500/20 text-3xl font-bold text-violet-200 sm:-mt-14 sm:h-28 sm:w-28">
            {profile.profile_picture_url ? (
              <span
                className="h-full w-full rounded-xl bg-cover bg-center"
                style={{
                  backgroundImage: `url("${profile.profile_picture_url}")`,
                }}
                aria-label={`${profile.full_name} profile photo`}
              />
            ) : (
              profile.full_name.trim().charAt(0).toUpperCase()
            )}
          </div>
          <div className="min-w-0 flex-1 pb-1">
            <p className="text-xs font-semibold uppercase tracking-widest text-cyan-300">
              T2S student profile
            </p>
            <h1 className="mt-1 text-2xl font-bold sm:text-3xl">
              {profile.full_name}
            </h1>
            {profile.headline && (
              <p className="mt-1 text-sm text-gray-300">{profile.headline}</p>
            )}
            <p className="mt-2 text-sm text-gray-500">
              {[profile.university, profile.department, profile.location]
                .filter(Boolean)
                .join(" · ")}
            </p>
          </div>
        </div>
      </header>

      {profile.bio && (
        <section className="rounded-2xl border border-white/10 bg-white/[0.04] p-5">
          <h2 className="font-semibold">About</h2>
          <p className="mt-3 whitespace-pre-wrap text-sm leading-6 text-gray-300">
            {profile.bio}
          </p>
          {profile.career_goals && (
            <p className="mt-4 whitespace-pre-wrap text-sm leading-6 text-gray-400">
              {profile.career_goals}
            </p>
          )}
        </section>
      )}
      {(profile.degree ||
        profile.major ||
        profile.start_year ||
        profile.graduation_year ||
        profile.cgpa !== null) && (
        <section className="rounded-2xl border border-white/10 bg-white/[0.04] p-5">
          <h2 className="font-semibold">Education</h2>
          <p className="mt-3 text-sm text-gray-300">
            {[profile.degree, profile.major, profile.university]
              .filter(Boolean)
              .join(" · ")}
          </p>
          <p className="mt-2 text-sm text-gray-500">
            {[
              profile.start_year,
              profile.graduation_year
                ? `Graduates ${profile.graduation_year}`
                : null,
            ]
              .filter(Boolean)
              .join(" · ")}
          </p>
          {profile.cgpa !== null && (
            <p className="mt-2 text-sm text-gray-400">CGPA: {profile.cgpa}</p>
          )}
        </section>
      )}
      {profile.skills.length > 0 && (
        <section className="rounded-2xl border border-white/10 bg-white/[0.04] p-5">
          <h2 className="font-semibold">Skills</h2>
          <div className="mt-4 flex flex-wrap gap-2">
            {profile.skills.map((skill) => (
              <span
                key={skill.skill_id}
                className="rounded-xl border border-cyan-400/20 bg-cyan-400/10 px-3 py-2 text-sm text-cyan-100"
              >
                {skill.name}
                <small className="ml-2 text-cyan-200/60">
                  {skill.proficiency}
                </small>
              </span>
            ))}
          </div>
        </section>
      )}
      {profile.experiences.length > 0 && (
        <section className="rounded-2xl border border-white/10 bg-white/[0.04] p-5">
          <h2 className="font-semibold">Experience</h2>
          <div className="mt-4 space-y-5">
            {profile.experiences.map((item) => (
              <article
                key={item.id}
                className="border-l-2 border-cyan-400/40 pl-4"
              >
                <h3 className="font-medium">{item.position}</h3>
                <p className="mt-1 text-sm text-gray-300">
                  {item.organization}
                </p>
                <p className="mt-1 text-xs text-gray-500">
                  {displayDate(item.start_date)} –{" "}
                  {item.end_date ? displayDate(item.end_date) : "Present"}
                </p>
                {item.description && (
                  <p className="mt-3 whitespace-pre-wrap text-sm leading-6 text-gray-400">
                    {item.description}
                  </p>
                )}
              </article>
            ))}
          </div>
        </section>
      )}
      {profile.projects.length > 0 && (
        <section className="rounded-2xl border border-white/10 bg-white/[0.04] p-5">
          <h2 className="font-semibold">Projects</h2>
          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            {profile.projects.map((project) => (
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
                  <h3 className="font-medium">{project.title}</h3>
                  {project.description && (
                    <p className="mt-2 whitespace-pre-wrap text-sm leading-6 text-gray-400">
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
                  <div className="mt-3 flex gap-3 text-sm text-cyan-300">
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
                </div>
              </article>
            ))}
          </div>
        </section>
      )}
      {(profile.interests.length > 0 ||
        profile.publications.length > 0 ||
        profile.orcid_url ||
        profile.google_scholar_url) && (
        <section className="rounded-2xl border border-white/10 bg-white/[0.04] p-5">
          <h2 className="font-semibold">Research & publications</h2>
          {profile.interests.length > 0 && (
            <div className="mt-4 flex flex-wrap gap-2">
              {profile.interests.map((interest) => (
                <span
                  key={interest}
                  className="rounded-full border border-violet-400/20 bg-violet-400/10 px-3 py-1.5 text-xs text-violet-200"
                >
                  {interest}
                </span>
              ))}
            </div>
          )}
          {profile.projects.filter((project) =>
            /research/i.test(project.project_type ?? ""),
          ).length > 0 && (
            <div className="mt-4">
              <h3 className="text-sm font-medium">Research projects</h3>
              <ul className="mt-2 space-y-1 text-sm text-gray-400">
                {profile.projects
                  .filter((project) =>
                    /research/i.test(project.project_type ?? ""),
                  )
                  .map((project) => (
                    <li key={project.id}>{project.title}</li>
                  ))}
              </ul>
            </div>
          )}
          {profile.publications.length > 0 && (
            <div className="mt-4 space-y-4">
              {profile.publications.map((publication) => (
                <article
                  key={publication.id}
                  className="border-l-2 border-violet-400/40 pl-4"
                >
                  <h3 className="font-medium">{publication.title}</h3>
                  <p className="mt-1 text-sm text-gray-400">
                    {publication.venue || "Publication"} ·{" "}
                    {displayDate(publication.published_at)}
                  </p>
                  {publication.doi && (
                    <p className="mt-1 text-xs text-gray-500">
                      DOI: {publication.doi}
                    </p>
                  )}
                  {publication.url && (
                    <a
                      className="mt-2 inline-block text-sm text-cyan-300"
                      href={publication.url}
                      target="_blank"
                      rel="noreferrer"
                    >
                      Open publication
                    </a>
                  )}
                </article>
              ))}
            </div>
          )}
          {(profile.orcid_url || profile.google_scholar_url) && (
            <div className="mt-4 flex gap-4 text-sm text-cyan-300">
              {profile.orcid_url && (
                <a href={profile.orcid_url} target="_blank" rel="noreferrer">
                  ORCID
                </a>
              )}
              {profile.google_scholar_url && (
                <a
                  href={profile.google_scholar_url}
                  target="_blank"
                  rel="noreferrer"
                >
                  Google Scholar
                </a>
              )}
            </div>
          )}
        </section>
      )}
      {profile.records.length > 0 && (
        <section className="rounded-2xl border border-white/10 bg-white/[0.04] p-5">
          <h2 className="font-semibold">Certifications & achievements</h2>
          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            {profile.records.map((record) => (
              <article
                key={record.id}
                className="rounded-xl border border-white/10 bg-[#0c1120] p-4"
              >
                <p className="text-xs font-semibold uppercase tracking-widest text-violet-300">
                  {record.record_type.toLowerCase()}
                </p>
                <h3 className="mt-2 font-medium">{record.title}</h3>
                <p className="mt-1 text-sm text-gray-400">
                  {record.issuing_organization || ""} ·{" "}
                  {displayDate(record.occurred_at)}
                </p>
                {record.credential_url && (
                  <a
                    className="mt-3 inline-block text-sm text-cyan-300"
                    href={record.credential_url}
                    target="_blank"
                    rel="noreferrer"
                  >
                    Credential
                  </a>
                )}
              </article>
            ))}
          </div>
        </section>
      )}
      <footer className="pb-6 text-center text-xs text-gray-600">
        Shared from T2S
      </footer>
    </main>
  );
}
