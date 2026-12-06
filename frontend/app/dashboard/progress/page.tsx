
"use client";

import { useEffect, useState } from "react";
import { apiRequest, type Progress, type Room } from "@/lib/api";

type RoomProgress = Progress & { name: string; category: string };

export default function ProgressPage() {
  const [selectedRoom, setSelectedRoom] = useState("All Rooms");
  const [progress, setProgress] = useState<Progress | null>(null);
  const [roomsProgress, setRoomsProgress] = useState<RoomProgress[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    (async () => {
      try {
        const [overall, joined, owned] = await Promise.all([
          apiRequest<Progress>("/progress/me"), apiRequest<Room[]>("/rooms/joined"), apiRequest<Room[]>("/rooms/owned"),
        ]);
        setProgress(overall);
        const rooms = [...new Map([...joined, ...owned].map((room) => [room.id, room])).values()];
        const rows = await Promise.all(rooms.map(async (room) => ({
          ...await apiRequest<Progress>(`/progress/me?room_id=${room.id}`),
          name: room.name, category: room.topic || room.visibility,
        })));
        setRoomsProgress(rows);
      } catch (reason) {
        setError(reason instanceof Error ? reason.message : "Could not load progress.");
      }
    })();
  }, []);

  const filteredCourses = selectedRoom === "All Rooms" ? roomsProgress : roomsProgress.filter((item) => item.room_id === selectedRoom);
  const stats = [
    { label: "Task Completion", value: progress ? `${progress.completion_percentage}%` : "—", color: "text-cyan-300" },
    { label: "Accessible Rooms", value: roomsProgress.length, color: "text-white" },
    { label: "Tasks Completed", value: progress?.completed_tasks ?? "—", color: "text-green-400" },
    { label: "Awaiting Review", value: progress?.awaiting_review ?? "—", color: "text-purple-400" },
  ];

  return (
    <div className="space-y-8">
      <div>
        <p className="text-sm font-semibold text-teal-300">
          LEARNING ANALYTICS
        </p>
        <h1 className="mt-2 text-3xl font-bold">Progress Tracking</h1>
        <p className="mt-2 text-gray-400">
          Monitor your learning journey and celebrate your achievements.
        </p>
      </div>
      {error && <p role="alert" className="text-sm text-rose-300">{error}</p>}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
<<<<<<< HEAD
        {stats.map((item) => (
=======
        {[
          { label: "Overall Progress", value: "62%", color: "text-teal-300" },
          { label: "Courses Enrolled", value: "04", color: "text-white" },
          { label: "Lessons Completed", value: "26", color: "text-green-400" },
          { label: "Learning Hours", value: "48h", color: "text-purple-400" },
        ].map((item) => (
>>>>>>> origin/main
          <div
            key={item.label}
            className="rounded-2xl border border-white/10 bg-white/[0.04] p-5"
          >
            <p className="text-sm text-gray-400">{item.label}</p>
            <h2 className={`mt-3 text-3xl font-bold ${item.color}`}>
              {item.value}
            </h2>
          </div>
        ))}
      </div>

      <section className="rounded-2xl border border-white/10 bg-white/[0.04] p-6">
        <h2 className="text-xl font-semibold">Overall Learning Progress</h2>
        <p className="mt-2 text-sm text-gray-400">
          {progress ? `${progress.completed_tasks} of ${progress.total_tasks} available tasks completed.` : "Loading your task progress…"}
        </p>

        <div className="mt-5 h-4 overflow-hidden rounded-full bg-gray-700">
          <div
<<<<<<< HEAD
            className="h-full rounded-full bg-cyan-400"
            style={{ width: `${Math.max(0, Math.min(progress?.completion_percentage ?? 0, 100))}%` }}
          />
        </div>
        <p className="mt-2 text-right text-sm text-cyan-300">{progress?.completion_percentage ?? 0}% completed</p>
=======
            className="h-full rounded-full bg-teal-400"
            style={{ width: "62%" }}
          />
        </div>
        <p className="mt-2 text-right text-sm text-teal-300">62% completed</p>
>>>>>>> origin/main
      </section>

      <section className="rounded-2xl border border-white/10 bg-white/[0.04] p-6">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <h2 className="text-xl font-semibold">Progress by Room</h2>
            <p className="mt-1 text-sm text-gray-400">
              Task progress for rooms you own or have joined.
            </p>
          </div>

          <select
<<<<<<< HEAD
            value={selectedRoom}
            onChange={(event) => setSelectedRoom(event.target.value)}
            className="rounded-lg border border-white/10 bg-[#0c1120] px-4 py-2 text-white"
=======
            value={selectedCourse}
            onChange={(event) => setSelectedCourse(event.target.value)}
            className="rounded-lg border border-white/10 bg-[#073b36] px-4 py-2 text-white"
>>>>>>> origin/main
          >
            <option>All Rooms</option>
            {roomsProgress.filter((room) => room.room_id).map((room) => <option key={room.room_id} value={room.room_id!}>{room.name}</option>)}
          </select>
        </div>

        <div className="mt-6 space-y-6">
          {filteredCourses.map((course) => (
            <div key={course.room_id}>
              <div className="flex flex-wrap justify-between gap-2">
                <div>
                  <h3 className="font-semibold">{course.name}</h3>
                  <p className="mt-1 text-sm text-gray-400">
                    {course.category} · {course.completed_tasks} of {course.total_tasks} tasks complete
                  </p>
                </div>
<<<<<<< HEAD
                <span className="font-semibold text-cyan-300">
                  {course.completion_percentage}%
=======
                <span className="font-semibold text-teal-300">
                  {course.progress}%
>>>>>>> origin/main
                </span>
              </div>

              <div className="mt-3 h-2 overflow-hidden rounded-full bg-gray-700">
                <div
<<<<<<< HEAD
                  className="h-full rounded-full bg-cyan-400"
                  style={{ width: `${course.completion_percentage}%` }}
=======
                  className="h-full rounded-full bg-teal-400"
                  style={{ width: `${course.progress}%` }}
>>>>>>> origin/main
                />
              </div>
            </div>
          ))}

          {filteredCourses.length === 0 && (
            <p className="text-gray-400">No courses found.</p>
          )}
        </div>
      </section>

      <section className="rounded-2xl border border-white/10 bg-white/[0.04] p-6">
        <h2 className="text-xl font-semibold">Evaluation Summary</h2>
        <div className="mt-4 flex items-center gap-4"><div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-cyan-400/10 text-3xl">✓</div><div><h3 className="font-semibold">{progress?.evaluated_tasks ?? 0} tasks evaluated</h3><p className="mt-1 text-sm text-gray-400">Average score: {progress?.average_score ?? "Not available"}. Course lessons, study hours, and achievements are not tracked by this backend.</p></div></div>
      </section>
    </div>
  );
}
