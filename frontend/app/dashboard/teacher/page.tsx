
"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { apiRequest, type Room, type Task } from "@/lib/api";

type TaskOverview = Task & { roomName: string; reviewCount: number };

export default function TeacherDashboard() {
  const [rooms, setRooms] = useState<Room[]>([]);
  const [tasks, setTasks] = useState<TaskOverview[]>([]);
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const owned = await apiRequest<Room[]>("/rooms/owned");
        const grouped = await Promise.all(owned.map(async (room) => ({ room, tasks: await apiRequest<Task[]>(`/rooms/${room.id}/tasks?limit=100`) })));
        const rows = await Promise.all(grouped.flatMap(({ room, tasks: roomTasks }) => roomTasks.map(async (task) => {
          let reviewCount = 0;
          try {
            const submissions = await apiRequest<{ status: string }[]>(`/tasks/${task.id}/submissions`);
            reviewCount = submissions.filter((submission) => submission.status !== "EVALUATED").length;
          } catch { /* Submission review is permission-limited by the backend. */ }
          return { ...task, roomName: room.name, reviewCount };
        })));
        if (active) { setRooms(owned); setTasks(rows); }
      } catch (reason) { if (active) setError(reason instanceof Error ? reason.message : "Could not load teaching data."); }
    })();
    return () => { active = false; };
  }, []);
  const stats = [
    { label: "Published tasks", value: tasks.filter((task) => task.status === "PUBLISHED").length },
    { label: "Rooms managed", value: rooms.length },
    { label: "Submissions to review", value: tasks.reduce((sum, task) => sum + task.reviewCount, 0) },
  ];

  return (
    <div className="space-y-8">
      <section>
        <p className="text-sm font-medium text-teal-300">
          TEACHER WORKSPACE
        </p>
        <h1 className="mt-2 text-3xl font-bold">Teaching overview</h1>
        <p className="mt-2 text-gray-400">
          Organize learning activities and support student development.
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
        <h2 className="text-xl font-semibold">Task overview</h2>
        <p className="mt-2 text-sm text-gray-400">
          Tasks in rooms you own. Submission counts appear where your account can review submissions.
        </p>

        <div className="mt-5 space-y-3">
          {tasks.map((task) => (
            <div
<<<<<<< HEAD
              key={task.id}
              className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-white/5 bg-[#0c1120] p-4"
=======
              key={task.title}
              className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-white/5 bg-[#073b36] p-4"
>>>>>>> origin/main
            >
              <p className="font-medium">{task.title} <span className="text-xs text-gray-500">· {task.roomName}</span></p>
              <span className="text-sm text-gray-400">
                {task.reviewCount} submissions to review · {task.status}
              </span>
            </div>
          ))}
          {tasks.length === 0 && !error && <p className="text-sm text-gray-400">No tasks are currently available in rooms you own.</p>}
        </div>
      </section>

      <Link
        href="/dashboard/rooms"
        className="block rounded-2xl border border-white/10 p-5 transition hover:border-teal-400/50"
      >
        <h2 className="font-semibold">Technical rooms →</h2>
        <p className="mt-2 text-sm text-gray-400">
          Explore collaborative learning spaces.
        </p>
      </Link>
    </div>
  );
}
