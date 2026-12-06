"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { apiRequest, type Room, type Task } from "@/lib/api";

export default function RoomDetailPage() {
  const { roomId } = useParams<{ roomId: string }>();
  const [room, setRoom] = useState<Room | null>(null);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    Promise.all([
      apiRequest<Room>(`/rooms/${roomId}`),
      apiRequest<Task[]>(`/rooms/${roomId}/tasks`),
    ])
      .then(([roomData, roomTasks]) => {
        if (!active) return;
        setRoom(roomData);
        setTasks(roomTasks);
      })
      .catch((reason: unknown) => {
        if (active) setError(reason instanceof Error ? reason.message : "Could not open this room.");
      });
    return () => {
      active = false;
    };
  }, [roomId]);

  if (error) {
    return (
      <section className="space-y-4 rounded-2xl border border-white/10 bg-white/[0.035] p-8">
        <p role="alert" className="text-sm text-rose-300">{error}</p>
        <Link href="/dashboard/rooms" className="text-sm text-violet-300 hover:text-violet-200">
          Return to Technical Rooms
        </Link>
      </section>
    );
  }

  if (!room) {
    return <p className="text-sm text-gray-400">Loading room...</p>;
  }

  return (
    <div className="space-y-8">
      <section>
        <Link href="/dashboard/rooms" className="text-sm text-violet-300 hover:text-violet-200">
          ← Technical Rooms
        </Link>
        <div className="mt-5 flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-sm text-violet-300">{room.topic || "Technical room"} · {room.visibility}</p>
            <h1 className="mt-2 text-3xl font-bold">{room.name}</h1>
          </div>
          <span className="rounded-full border border-emerald-400/30 bg-emerald-400/10 px-3 py-1 text-xs text-emerald-200">
            {room.membership_role || "Room access"}
          </span>
        </div>
        {room.description && <p className="mt-4 max-w-3xl text-sm leading-6 text-gray-400">{room.description}</p>}
      </section>

      <section className="rounded-2xl border border-white/10 bg-white/[0.035] p-5">
        <div className="flex items-center justify-between gap-3">
          <div>
            <h2 className="text-xl font-semibold">Room Tasks</h2>
            <p className="mt-1 text-sm text-gray-400">Published assignments and learning activities for this room.</p>
          </div>
          <span className="text-xs text-gray-400">{tasks.length} tasks</span>
        </div>
        {tasks.length ? (
          <div className="mt-5 space-y-3">
            {tasks.map((task) => (
              <article key={task.id} className="rounded-xl border border-white/10 p-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <h3 className="font-medium">{task.title}</h3>
                    {task.description && <p className="mt-2 text-sm text-gray-400">{task.description}</p>}
                  </div>
                  <span className="rounded-full bg-violet-400/10 px-3 py-1 text-xs text-violet-200">
                    {task.status} · {task.difficulty}
                  </span>
                </div>
                {task.due_at && <p className="mt-3 text-xs text-gray-500">Due {new Date(task.due_at).toLocaleString()}</p>}
              </article>
            ))}
          </div>
        ) : (
          <p className="mt-5 rounded-xl border border-white/10 p-6 text-center text-sm text-gray-400">
            No published tasks are available in this room yet.
          </p>
        )}
      </section>
    </div>
  );
}
