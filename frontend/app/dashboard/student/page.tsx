
"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { apiRequest, type Progress, type Room } from "@/lib/api";

export default function StudentDashboard() {
  const [rooms, setRooms] = useState<(Room & { progress?: Progress })[]>([]);
  const [progress, setProgress] = useState<Progress | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const [overall, joined] = await Promise.all([apiRequest<Progress>("/progress/me"), apiRequest<Room[]>("/rooms/joined")]);
        const withProgress = await Promise.all(joined.map(async (room) => {
          try { return { ...room, progress: await apiRequest<Progress>(`/progress/me?room_id=${room.id}`) }; }
          catch { return room; }
        }));
        if (active) { setProgress(overall); setRooms(withProgress); }
      } catch (reason) { if (active) setError(reason instanceof Error ? reason.message : "Could not load learning data."); }
    })();
    return () => { active = false; };
  }, []);
  const stats = [
    { label: "Rooms joined", value: rooms.length },
    { label: "Tasks pending", value: progress?.pending_tasks ?? "—" },
    { label: "Tasks completed", value: progress?.completed_tasks ?? "—" },
  ];

  return (
    <div className="space-y-8">
      <section>
        <p className="text-sm font-medium text-teal-300">
          STUDENT WORKSPACE
        </p>
        <h1 className="mt-2 text-3xl font-bold">My learning dashboard</h1>
        <p className="mt-2 text-gray-400">
          Track your learning, build skills, and explore new opportunities.
        </p>
      </section>
      {error && <p role="alert" className="text-sm text-rose-300">{error}</p>}

      <section className="grid gap-4 sm:grid-cols-3">
        {stats.map((stat) => (
          <div
            key={stat.label}
            className="rounded-2xl border border-white/10 bg-white/[0.04] p-5"
          >
            <p className="text-sm text-gray-400">{stat.label}</p>
            <p className="mt-3 text-3xl font-bold">{stat.value}</p>
          </div>
        ))}
      </section>

      <section className="rounded-2xl border border-white/10 bg-white/[0.04] p-6">
        <h2 className="text-xl font-semibold">Continue learning</h2>
        <div className="mt-5 space-y-3">
          {rooms.map((room) => (
            <div
<<<<<<< HEAD
              key={room.id}
              className="rounded-xl border border-white/5 bg-[#0c1120] p-4"
            >
              <div className="flex justify-between gap-3">
                <span className="font-medium">{room.name}</span>
                <span className="text-sm text-cyan-300">
                  {room.progress ? `${room.progress.completion_percentage}%` : "Progress unavailable"}
=======
              key={course.title}
              className="rounded-xl border border-white/5 bg-[#073b36] p-4"
            >
              <div className="flex justify-between gap-3">
                <span className="font-medium">{course.title}</span>
                <span className="text-sm text-teal-300">
                  {course.progress}
>>>>>>> origin/main
                </span>
              </div>
              <div className="mt-3 h-2 overflow-hidden rounded-full bg-white/10">
                <div
<<<<<<< HEAD
                  className="h-full rounded-full bg-cyan-400"
                  style={{ width: `${room.progress?.completion_percentage ?? 0}%` }}
=======
                  className="h-full rounded-full bg-teal-400"
                  style={{ width: course.progress }}
>>>>>>> origin/main
                />
              </div>
            </div>
          ))}
          {rooms.length === 0 && <p className="text-sm text-gray-400">Join a room to see task progress here. Course lesson tracking is not available in this backend.</p>}
        </div>
      </section>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <Link
          href="/dashboard/mentorship"
          className="rounded-2xl border border-violet-400/30 bg-violet-400/[0.05] p-5 transition hover:border-violet-400/60"
        >
          <h2 className="font-semibold">Alumni Mentorship →</h2>
          <p className="mt-2 text-sm text-gray-400">
            Find alumni mentors, request guidance, and track your requests.
          </p>
        </Link>

        <Link
          href="/dashboard/tasks"
          className="rounded-2xl border border-white/10 p-5 transition hover:border-teal-400/50"
        >
          <h2 className="font-semibold">My tasks →</h2>
          <p className="mt-2 text-sm text-gray-400">
            View assignments and track your work.
          </p>
        </Link>

        <Link
          href="/dashboard/knowledge"
          className="rounded-2xl border border-white/10 p-5 transition hover:border-teal-400/50"
        >
          <h2 className="font-semibold">Knowledge Hub →</h2>
          <p className="mt-2 text-sm text-gray-400">
            Explore learning resources.
          </p>
        </Link>
      </div>
    </div>
  );
}
