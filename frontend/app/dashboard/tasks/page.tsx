"use client";

import { useEffect, useState } from "react";
import { apiRequest, type Room, type Task } from "@/lib/api";

type TaskWithRoom = Task & { roomName: string };
type Submission = { task_id: string; status: string; attempt_number: number };

export default function TasksPage() {
  const [tasks, setTasks] = useState<TaskWithRoom[]>([]);
  const [submissions, setSubmissions] = useState<Record<string, Submission | null>>({});
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const [joined, owned] = await Promise.all([
          apiRequest<Room[]>("/rooms/joined"), apiRequest<Room[]>("/rooms/owned"),
        ]);
        const rooms = [...new Map([...joined, ...owned].map((room) => [room.id, room])).values()];
        const grouped = await Promise.all(rooms.map(async (room) => ({
          room,
          tasks: await apiRequest<Task[]>(`/rooms/${room.id}/tasks?limit=100`),
        })));
        const rows = grouped.flatMap(({ room, tasks: roomTasks }) => roomTasks.map((task) => ({ ...task, roomName: room.name })));
        const mySubmissions = await Promise.all(rows.map(async (task) => {
          try {
            const items = await apiRequest<Submission[]>(`/tasks/${task.id}/submissions/mine`);
            return [task.id, items.at(-1) ?? null] as const;
          } catch {
            return [task.id, null] as const;
          }
        }));
        if (active) {
          setTasks(rows);
          setSubmissions(Object.fromEntries(mySubmissions));
        }
      } catch (reason) {
        if (active) setError(reason instanceof Error ? reason.message : "Could not load assignments.");
      }
    })();
    return () => { active = false; };
  }, []);

  async function submit(task: TaskWithRoom) {
    const content = drafts[task.id]?.trim();
    if (!content) { setError("Enter your submission before sending it."); return; }
    try {
      const submitted = await apiRequest<Submission>(`/tasks/${task.id}/submissions`, {
        method: "POST", body: JSON.stringify({ content }),
      });
      setSubmissions((previous) => ({ ...previous, [task.id]: submitted }));
      setDrafts((previous) => ({ ...previous, [task.id]: "" }));
      setMessage(`Submission sent for “${task.title}”.`);
      setError("");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not submit work.");
    }
  }

  const published = tasks.filter((task) => task.status === "PUBLISHED");
  const completed = Object.values(submissions).filter((submission) => submission?.status === "EVALUATED").length;

  return (
    <div className="space-y-8">
      <div>
        <p className="text-sm text-teal-300">LEARNING MANAGEMENT</p>
        <h1 className="mt-2 text-3xl font-bold">Tasks & Assignments</h1>
        <p className="mt-2 text-gray-400">Assignments are loaded from rooms you own or have joined. Submit your work through the T2S task service.</p>
      </div>

      {error && <p role="alert" className="text-sm text-rose-300">{error}</p>}
      {message && <p role="status" className="text-sm text-emerald-300">{message}</p>}

      <div className="grid gap-4 sm:grid-cols-3">
        {[
          { label: "Total Tasks", value: tasks.length },
          { label: "Published", value: published.length },
          { label: "Evaluated", value: completed },
        ].map((stat) => (
          <div key={stat.label} className="rounded-2xl border border-white/10 bg-white/[0.04] p-5">
            <p className="text-sm text-gray-400">{stat.label}</p>
            <h2 className="mt-3 text-3xl font-bold">{String(stat.value).padStart(2, "0")}</h2>
          </div>
        ))}
      </div>

      <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-6">
        <h2 className="text-xl font-semibold">My Assignments</h2>
        <div className="mt-5 space-y-4">
<<<<<<< HEAD
          {tasks.map((task) => {
            const submission = submissions[task.id];
            const canSubmit = task.status === "PUBLISHED" && (!submission || task.allow_resubmission);
            return (
              <article key={task.id} className="rounded-xl border border-white/10 p-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <p className="text-xs text-violet-300">{task.roomName} · {task.difficulty}</p>
                    <h3 className="mt-2 font-semibold">{task.title}</h3>
                  </div>
                  <span className="text-sm text-cyan-300">{task.status}</span>
                </div>
                <p className="mt-2 whitespace-pre-wrap text-sm text-gray-400">{task.description || task.instructions || "No task description provided."}</p>
                <p className="mt-2 text-xs text-gray-500">Deadline: {task.due_at ? new Date(task.due_at).toLocaleString() : "Not specified"} · Maximum score: {task.max_score}</p>
                {submission && <p className="mt-3 text-sm text-yellow-300">Your submission: {submission.status} · attempt {submission.attempt_number}</p>}
                {canSubmit && <div className="mt-4 space-y-3">
                  <textarea maxLength={100000} value={drafts[task.id] ?? ""} onChange={(event) => setDrafts((previous) => ({ ...previous, [task.id]: event.target.value }))} rows={4} placeholder="Enter your task submission" className="w-full rounded-lg border border-white/10 bg-[#0c1120] p-3 text-sm text-white" />
                  <button type="button" onClick={() => void submit(task)} className="rounded-lg bg-cyan-600 px-4 py-2 text-sm">Submit assignment</button>
                </div>}
              </article>
            );
          })}
          {tasks.length === 0 && !error && <p className="rounded-xl border border-white/10 p-6 text-center text-sm text-gray-400">No tasks are currently available in your rooms.</p>}
=======
          <div className="rounded-xl border border-white/10 p-4">
            <h3 className="font-semibold">Build a React Portfolio</h3>
            <p className="mt-2 text-sm text-gray-400">
              Create a responsive portfolio using React.
            </p>
            <p className="mt-2 text-xs text-gray-500">
              Deadline: November 12, 2026
            </p>

            <select
              value={status}
              onChange={(event) => setStatus(event.target.value)}
              className="mt-4 rounded-lg border border-white/10 bg-[#073b36] px-4 py-2 text-white"
            >
              <option>Pending</option>
              <option>In Progress</option>
              <option>Completed</option>
            </select>

            <p className="mt-3 text-sm text-teal-300">
              Current status: {status}
            </p>
          </div>

          <div className="rounded-xl border border-white/10 p-4">
            <h3 className="font-semibold">Python Data Analysis</h3>
            <p className="mt-2 text-sm text-gray-400">
              Analyze a dataset and present your findings.
            </p>
            <p className="mt-2 text-xs text-gray-500">
              Deadline: November 15, 2026
            </p>
            <span className="mt-3 inline-block text-sm text-yellow-400">
              Pending
            </span>
          </div>
>>>>>>> origin/main
        </div>
      </div>
    </div>
  );
}
