
"use client";

import { useState } from "react";
import Link from "next/link";

type Resource = { id: string; title: string; category: string; type: string; level: string; description: string; author: string };
const resources: Resource[] = [];

const categories = [
  "All",
  "Artificial Intelligence",
  "Web Development",
  "Machine Learning",
  "Programming",
  "Research",
  "Cybersecurity",
];

export default function KnowledgePage() {
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("All");
  const [saved, setSaved] = useState<string[]>([]);

  const filteredResources = resources.filter((resource) => {
    const matchesSearch =
      `${resource.title} ${resource.description} ${resource.category}`
        .toLowerCase()
        .includes(search.toLowerCase());

    const matchesCategory =
      category === "All" || resource.category === category;

    return matchesSearch && matchesCategory;
  });

  function toggleSave(id: string) {
    setSaved((previous) =>
      previous.includes(id)
        ? previous.filter((item) => item !== id)
        : [...previous, id]
    );
  }

  return (
    <div className="space-y-8">

      {/* Heading */}
      <section>
        <p className="text-sm font-medium text-teal-300">
          LEARNING RESOURCES
        </p>

        <h1 className="mt-2 text-3xl font-bold">
          Knowledge Hub
        </h1>

        <p className="mt-3 max-w-2xl text-sm leading-6 text-gray-400">
          Discover courses, tutorials, books and educational
          resources to strengthen your knowledge and technical skills.
        </p>
      </section>

      <section role="status" className="rounded-2xl border border-amber-400/20 bg-amber-400/5 p-5"><h2 className="font-semibold">Resource catalog unavailable</h2><p className="mt-2 text-sm text-gray-400">The backend does not currently provide resource storage or search. The original search, category, saved-resource, and card layout remains available when a catalog is connected.</p><Link href="/dashboard/ai" className="mt-3 inline-block text-sm text-cyan-300">Ask the AI Assistant →</Link></section>

      {/* Statistics */}
      <section className="grid gap-4 sm:grid-cols-3">
        {[
          { label: "Available Resources", value: "Unavailable" },
          { label: "Resource Categories", value: "Unavailable" },
          { label: "Saved Resources", value: saved.length },
        ].map((stat) => (
          <div
            key={stat.label}
            className="rounded-2xl border border-white/10 bg-white/[0.035] p-5"
          >
            <p className="text-sm text-gray-400">{stat.label}</p>
            <h2 className="mt-3 text-3xl font-bold">
              {String(stat.value).padStart(2, "0")}
            </h2>
          </div>
        ))}
      </section>

      {/* Search */}
      <section>
        <label
          htmlFor="resource-search"
          className="mb-3 block text-sm font-medium"
        >
          Search learning resources
        </label>

        <input
          id="resource-search"
          type="text"
          placeholder="Search courses, books, tutorials..."
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          className="w-full rounded-xl border border-white/10 bg-[#073b36] px-4 py-3 text-sm text-white outline-none placeholder:text-gray-500 focus:border-teal-400"
        />
      </section>

      {/* Categories */}
      <section>
        <h2 className="mb-4 text-lg font-semibold">
          Browse Categories
        </h2>

        <div className="flex flex-wrap gap-2">
          {categories.map((item) => (
            <button
              key={item}
              type="button"
              onClick={() => setCategory(item)}
              className={`rounded-full px-4 py-2 text-xs transition ${
                category === item
                  ? "bg-teal-500 text-white"
                  : "border border-white/10 bg-white/[0.035] text-gray-400 hover:border-teal-400/40 hover:text-white"
              }`}
            >
              {item}
            </button>
          ))}
        </div>
      </section>

      {/* Resources */}
      <section>
        <div className="mb-5 flex items-center justify-between gap-3">
          <div>
            <h2 className="text-xl font-semibold">
              Explore Resources
            </h2>
            <p className="mt-1 text-sm text-gray-400">
              Search will apply when the platform resource catalog is available.
            </p>
          </div>

          <span className="text-xs text-gray-400">
            {filteredResources.length} results
          </span>
        </div>

        <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
          {filteredResources.map((resource) => {
            const isSaved = saved.includes(resource.id);

            return (
              <article
                key={resource.id}
                className="flex flex-col rounded-2xl border border-white/10 bg-white/[0.035] p-5 transition hover:border-teal-400/40"
              >
                <div className="flex items-center justify-between">
                  <span className="rounded-full bg-teal-400/10 px-3 py-1 text-xs text-teal-300">
                    {resource.type}
                  </span>

                  <span className="text-xs text-gray-500">
                    {resource.level}
                  </span>
                </div>

                <h3 className="mt-5 text-lg font-semibold">
                  {resource.title}
                </h3>

                <p className="mt-3 min-h-16 text-sm leading-6 text-gray-400">
                  {resource.description}
                </p>

                <div className="mt-5 border-t border-white/10 pt-4">
                  <p className="text-xs text-gray-500">
                    CATEGORY
                  </p>

                  <p className="mt-1 text-sm text-teal-300">
                    {resource.category}
                  </p>

                  <p className="mt-3 text-xs text-gray-500">
                    By {resource.author}
                  </p>
                </div>

                <button
                  type="button"
                  onClick={() => toggleSave(resource.id)}
                  className={`mt-5 w-full rounded-xl border px-4 py-3 text-sm font-medium transition ${
                    isSaved
                      ? "border-teal-400/30 bg-teal-400/10 text-teal-300"
                      : "border-white/10 bg-white/[0.04] text-gray-300 hover:border-teal-400/40"
                  }`}
                >
                  {isSaved ? "Saved ✓" : "Save Resource +"}
                </button>
              </article>
            );
          })}
        </div>

        {filteredResources.length === 0 && (
          <div className="rounded-2xl border border-white/10 p-10 text-center">
            <h3 className="font-semibold">No resources found</h3>
            <p className="mt-2 text-sm text-gray-400">
              Try another search or category.
            </p>
          </div>
        )}
      </section>
    </div>
  );
}
