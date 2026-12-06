"use client";

import Link from "next/link";
import { useEffect, useState, type FormEvent } from "react";
import {
  apiRequest,
  type Room,
  type RoomMembership,
  type RoomMembershipRequest,
} from "@/lib/api";

<<<<<<< HEAD
type RoomTab = "discover" | "my-rooms" | "manage";
type ManagedRole = "ADMIN" | "MODERATOR" | "MEMBER";

const fieldClass =
  "w-full rounded-xl border border-white/10 bg-[#0c1120] px-4 py-3 text-sm text-white outline-none focus:border-violet-400";
const actionClass =
  "rounded-xl bg-violet-500 px-4 py-3 text-sm font-medium text-white transition hover:bg-violet-600 disabled:cursor-not-allowed disabled:opacity-50";
=======
const rooms = [
  {
    id: 1,
    name: "Artificial Intelligence",
    category: "AI & ML",
    description:
      "Explore artificial intelligence concepts, intelligent systems and practical AI applications.",
    teacher: "AI Faculty",
    members: 45,
    level: "Intermediate",
    color: "emerald",
  },
  {
    id: 2,
    name: "Machine Learning",
    category: "AI & ML",
    description:
      "Learn machine learning algorithms, model development and real-world data applications.",
    teacher: "ML Faculty",
    members: 38,
    level: "Intermediate",
    color: "teal",
  },
  {
    id: 3,
    name: "Web Development",
    category: "Development",
    description:
      "Build modern websites using HTML, CSS, JavaScript and modern frontend frameworks.",
    teacher: "Web Faculty",
    members: 62,
    level: "Beginner",
    color: "blue",
  },
  {
    id: 4,
    name: "Competitive Programming",
    category: "Programming",
    description:
      "Practice problem solving, data structures and algorithms through coding challenges.",
    teacher: "CP Faculty",
    members: 51,
    level: "Advanced",
    color: "orange",
  },
  {
    id: 5,
    name: "Data Science",
    category: "Data",
    description:
      "Explore data analysis, visualization, statistics and predictive modeling.",
    teacher: "Data Faculty",
    members: 29,
    level: "Beginner",
    color: "green",
  },
  {
    id: 6,
    name: "Cybersecurity",
    category: "Security",
    description:
      "Understand cybersecurity principles, network security and secure software practices.",
    teacher: "Security Faculty",
    members: 34,
    level: "Intermediate",
    color: "red",
  },
];
>>>>>>> origin/main

export default function RoomsPage() {
  const [tab, setTab] = useState<RoomTab>("discover");
  const [search, setSearch] = useState("");
  const [rooms, setRooms] = useState<Room[]>([]);
  const [joined, setJoined] = useState<Room[]>([]);
  const [owned, setOwned] = useState<Room[]>([]);
  const [requests, setRequests] = useState<RoomMembershipRequest[]>([]);
  const [selectedRoom, setSelectedRoom] = useState<Room | null>(null);
  const [managedRequests, setManagedRequests] = useState<RoomMembershipRequest[]>([]);
  const [members, setMembers] = useState<RoomMembership[]>([]);
  const [newName, setNewName] = useState("");
  const [newTopic, setNewTopic] = useState("");
  const [newDescription, setNewDescription] = useState("");
  const [newVisibility, setNewVisibility] = useState<"PUBLIC" | "PRIVATE">("PUBLIC");
  const [newDiscoverable, setNewDiscoverable] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);

  async function loadWorkspace(isActive: () => boolean = () => true) {
    const [available, myRooms, myOwnedRooms, myRequests] = await Promise.all([
      apiRequest<Room[]>("/rooms"),
      apiRequest<Room[]>("/rooms/joined"),
      apiRequest<Room[]>("/rooms/owned"),
      apiRequest<RoomMembershipRequest[]>("/rooms/join-requests/mine"),
    ]);
    if (!isActive()) return;
    setRooms(available.filter((room) => !room.is_archived));
    setJoined(myRooms.filter((room) => !room.is_archived));
    setOwned(myOwnedRooms.filter((room) => !room.is_archived));
    setRequests(myRequests);
  }

  useEffect(() => {
    let active = true;
    async function initialLoad() {
      try {
        await loadWorkspace(() => active);
      } catch (reason) {
        if (active) {
          setError(reason instanceof Error ? reason.message : "Could not load rooms.");
        }
      }
    }
    const refreshOnFocus = () => {
      void loadWorkspace(() => active).catch((reason: unknown) => {
        if (active) {
          setError(reason instanceof Error ? reason.message : "Could not refresh rooms.");
        }
      });
    };
    void initialLoad();
    window.addEventListener("focus", refreshOnFocus);
    return () => {
      active = false;
      window.removeEventListener("focus", refreshOnFocus);
    };
  }, []);

  const joinedIds = new Set(joined.map((room) => room.id));
  const pendingRequests = requests.filter((request) => request.status === "PENDING");
  const searchable = (room: Room) =>
    `${room.name} ${room.topic ?? ""} ${room.description ?? ""}`
      .toLowerCase()
      .includes(search.trim().toLowerCase());
  const discoverableRooms = rooms.filter(searchable);
  const myRooms = joined.filter(searchable);
  const managementRooms = Array.from(
    new Map(
      [...owned, ...joined.filter((room) => room.membership_role === "ADMIN")].map((room) => [
        room.id,
        room,
      ]),
    ).values(),
  );

  function latestRequest(roomId: string) {
    return requests.find((request) => request.room_id === roomId);
  }

  async function joinRoom(room: Room) {
    setBusy(true);
    setError("");
    try {
      if (room.visibility === "PUBLIC") {
        await apiRequest(`/rooms/${room.id}/membership`, { method: "POST" });
        setNotice("You joined the public room.");
      } else {
        await apiRequest(`/rooms/${room.id}/join-requests`, { method: "POST" });
        setNotice("Your private-room request was submitted.");
      }
      await loadWorkspace();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not join this room.");
    } finally {
      setBusy(false);
    }
  }

  async function cancelRequest(request: RoomMembershipRequest) {
    setError("");
    try {
      await apiRequest(`/rooms/${request.room_id}/join-requests/${request.id}`, {
        method: "DELETE",
      });
      setNotice("Your pending request was cancelled.");
      await loadWorkspace();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not cancel the request.");
    }
  }

  async function leaveRoom(room: Room) {
    setError("");
    try {
      await apiRequest(`/rooms/${room.id}/membership`, { method: "DELETE" });
      setNotice("You left the room.");
      await loadWorkspace();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not leave the room.");
    }
  }

  async function createRoom(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      await apiRequest<Room>("/rooms", {
        method: "POST",
        body: JSON.stringify({
          name: newName,
          topic: newTopic || null,
          description: newDescription || null,
          visibility: newVisibility,
          discoverable: newVisibility === "PRIVATE" && newDiscoverable,
        }),
      });
      setNewName("");
      setNewTopic("");
      setNewDescription("");
      setNewVisibility("PUBLIC");
      setNewDiscoverable(false);
      setNotice("Your technical room was created.");
      await loadWorkspace();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not create the room.");
    } finally {
      setBusy(false);
    }
  }

  async function openManagement(room: Room) {
    setError("");
    try {
      const [roomRequests, roomMembers] = await Promise.all([
        apiRequest<RoomMembershipRequest[]>(`/rooms/${room.id}/join-requests`),
        apiRequest<RoomMembership[]>(`/rooms/${room.id}/members`),
      ]);
      setSelectedRoom(room);
      setManagedRequests(roomRequests);
      setMembers(roomMembers);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not load room management.");
    }
  }

  async function refreshManagement(roomId: string) {
    const [roomRequests, roomMembers] = await Promise.all([
      apiRequest<RoomMembershipRequest[]>(`/rooms/${roomId}/join-requests`),
      apiRequest<RoomMembership[]>(`/rooms/${roomId}/members`),
    ]);
    setManagedRequests(roomRequests);
    setMembers(roomMembers);
  }

  async function decideRequest(request: RoomMembershipRequest, decision: "approve" | "reject") {
    setError("");
    try {
      await apiRequest(`/rooms/${request.room_id}/join-requests/${request.id}/${decision}`, {
        method: "POST",
      });
      setNotice(decision === "approve" ? "Membership request approved." : "Membership request rejected.");
      await Promise.all([loadWorkspace(), refreshManagement(request.room_id)]);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not update the membership request.");
    }
  }

  async function changeMemberRole(member: RoomMembership, role: ManagedRole) {
    if (!selectedRoom) return;
    setError("");
    try {
      await apiRequest(`/rooms/${selectedRoom.id}/members/${member.user_id}`, {
        method: "PATCH",
        body: JSON.stringify({ role }),
      });
      setNotice(`${member.user.full_name}'s room role was updated.`);
      await refreshManagement(selectedRoom.id);
      await loadWorkspace();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not update the member role.");
    }
  }

  async function removeMember(member: RoomMembership) {
    if (!selectedRoom) return;
    setError("");
    try {
      await apiRequest(`/rooms/${selectedRoom.id}/members/${member.user_id}`, {
        method: "DELETE",
      });
      setNotice(`${member.user.full_name} was removed from the room.`);
      await Promise.all([refreshManagement(selectedRoom.id), loadWorkspace()]);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not remove the member.");
    }
  }

  async function saveRoomSettings(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedRoom) return;
    setError("");
    try {
      const updated = await apiRequest<Room>(`/rooms/${selectedRoom.id}`, {
        method: "PATCH",
        body: JSON.stringify({
          name: selectedRoom.name,
          topic: selectedRoom.topic,
          description: selectedRoom.description,
          visibility: selectedRoom.visibility,
          discoverable: selectedRoom.visibility === "PRIVATE" && selectedRoom.discoverable,
        }),
      });
      setSelectedRoom({ ...updated, membership_role: selectedRoom.membership_role });
      setNotice("Room settings saved.");
      await loadWorkspace();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not save room settings.");
    }
  }

  const tabs: { id: RoomTab; label: string }[] = [
    { id: "discover", label: "Discover Rooms" },
    { id: "my-rooms", label: `My Rooms (${joined.length})` },
    { id: "manage", label: "Manage Rooms" },
  ];

  return (
    <div className="space-y-8">
<<<<<<< HEAD
      <section className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-sm font-medium text-violet-300">LEARNING COMMUNITIES</p>
          <h1 className="mt-2 text-3xl font-bold">Technical Rooms</h1>
          <p className="mt-3 max-w-2xl text-sm leading-6 text-gray-400">
            Join public communities instantly or request access to discoverable private rooms.
            Private room content stays restricted to active members.
          </p>
        </div>
        <button
          type="button"
          onClick={() => void loadWorkspace().catch((reason: unknown) => setError(reason instanceof Error ? reason.message : "Could not refresh rooms."))}
          className="rounded-xl border border-white/15 px-4 py-2 text-sm text-gray-200 hover:bg-white/10"
        >
          Refresh
        </button>
=======

      {/* Page heading */}
      <section>
        <p className="text-sm font-medium text-emerald-300">
          LEARNING COMMUNITIES
        </p>

        <h1 className="mt-2 text-3xl font-bold">
          Technical Rooms
        </h1>

        <p className="mt-3 max-w-2xl text-sm leading-6 text-gray-400">
          Discover teacher-led technical communities, develop
          practical skills and collaborate with other students.
        </p>
      </section>

      {/* Statistics */}
      <section className="grid gap-4 sm:grid-cols-3">

        <div className="rounded-2xl border border-white/10 bg-white/[0.035] p-5">
          <p className="text-sm text-gray-400">Available Rooms</p>
          <h2 className="mt-3 text-3xl font-bold">
            {rooms.length.toString().padStart(2, "0")}
          </h2>
        </div>

        <div className="rounded-2xl border border-white/10 bg-white/[0.035] p-5">
          <p className="text-sm text-gray-400">Total Members</p>
          <h2 className="mt-3 text-3xl font-bold">
            {rooms.reduce((total, room) => total + room.members, 0)}
          </h2>
        </div>

        <div className="rounded-2xl border border-white/10 bg-white/[0.035] p-5">
          <p className="text-sm text-gray-400">My Requests</p>
          <h2 className="mt-3 text-3xl font-bold text-emerald-300">
            {requests.length.toString().padStart(2, "0")}
          </h2>
        </div>

      </section>

      {/* Search */}
      <section>
        <label
          htmlFor="room-search"
          className="mb-3 block text-sm font-medium"
        >
          Find a technical room
        </label>

        <input
          id="room-search"
          type="text"
          placeholder="Search AI, Web Development, Data Science..."
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          className="w-full rounded-xl border border-white/10 bg-[#073b36] px-4 py-3 text-sm text-white outline-none transition placeholder:text-gray-500 focus:border-emerald-400"
        />
>>>>>>> origin/main
      </section>

      {error && <p role="alert" className="text-sm text-rose-300">{error}</p>}
      {notice && <p role="status" className="text-sm text-emerald-300">{notice}</p>}

      <section className="grid gap-4 sm:grid-cols-3">
        <div className="rounded-2xl border border-white/10 bg-white/[0.035] p-5">
          <p className="text-sm text-gray-400">Discoverable Rooms</p>
          <h2 className="mt-3 text-3xl font-bold">{rooms.length.toString().padStart(2, "0")}</h2>
        </div>
        <div className="rounded-2xl border border-white/10 bg-white/[0.035] p-5">
          <p className="text-sm text-gray-400">My Rooms</p>
          <h2 className="mt-3 text-3xl font-bold">{joined.length.toString().padStart(2, "0")}</h2>
        </div>
        <div className="rounded-2xl border border-white/10 bg-white/[0.035] p-5">
          <p className="text-sm text-gray-400">Pending Requests</p>
          <h2 className="mt-3 text-3xl font-bold text-violet-300">
            {pendingRequests.length.toString().padStart(2, "0")}
          </h2>
        </div>
      </section>

      <nav aria-label="Room sections" className="flex flex-wrap gap-2 border-b border-white/10 pb-3">
        {tabs.map((item) => (
          <button
            key={item.id}
            type="button"
            onClick={() => setTab(item.id)}
            className={`rounded-xl px-4 py-2 text-sm transition ${
              tab === item.id ? "bg-violet-500 text-white" : "bg-white/[0.04] text-gray-300 hover:bg-white/10"
            }`}
          >
            {item.label}
          </button>
        ))}
      </nav>

      {(tab === "discover" || tab === "my-rooms") && (
        <section className="space-y-5">
          <div>
            <label htmlFor="room-search" className="mb-3 block text-sm font-medium">
              {tab === "discover" ? "Find a technical room" : "Search my rooms"}
            </label>
            <input
              id="room-search"
              type="search"
              placeholder="Search AI, Web Development, Data Science..."
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              className={fieldClass}
            />
          </div>

<<<<<<< HEAD
          {tab === "my-rooms" && requests.length > 0 && (
            <div className="rounded-2xl border border-white/10 bg-white/[0.035] p-5">
              <h2 className="text-lg font-semibold">My Join Requests</h2>
              <div className="mt-4 divide-y divide-white/10">
                {requests.map((request) => {
                  const room = rooms.find((item) => item.id === request.room_id);
                  return (
                    <div key={request.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                      <div>
                        <p className="font-medium">{room?.name ?? "Private room"}</p>
                        <p className="mt-1 text-xs text-gray-400">Status: {request.status}</p>
                      </div>
                      {request.status === "PENDING" && (
                        <button
                          type="button"
                          onClick={() => void cancelRequest(request)}
                          className="rounded-lg border border-white/15 px-3 py-2 text-sm text-gray-200 hover:bg-white/10"
                        >
                          Cancel Request
                        </button>
                      )}
                    </div>
                  );
                })}
=======
          <span className="text-xs text-gray-400">
            {filteredRooms.length} rooms found
          </span>
        </div>

        <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">

          {filteredRooms.map((room) => {

            const requested = requests.includes(room.id);

            return (
              <div
                key={room.id}
                className="flex flex-col rounded-2xl border border-white/10 bg-white/[0.035] p-5 transition hover:border-emerald-400/40"
              >

                <div className="flex items-center justify-between">

                  <span className="rounded-full bg-emerald-400/10 px-3 py-1 text-xs text-emerald-300">
                    {room.category}
                  </span>

                  <span className="text-xs text-gray-400">
                    {room.level}
                  </span>

                </div>

                <h3 className="mt-5 text-lg font-semibold">
                  {room.name}
                </h3>

                <p className="mt-3 min-h-16 text-sm leading-6 text-gray-400">
                  {room.description}
                </p>

                <div className="mt-5 space-y-2 border-t border-white/10 pt-4">

                  <div className="flex justify-between text-xs">
                    <span className="text-gray-500">Instructor</span>
                    <span className="text-gray-300">
                      {room.teacher}
                    </span>
                  </div>

                  <div className="flex justify-between text-xs">
                    <span className="text-gray-500">Members</span>
                    <span className="text-gray-300">
                      {room.members} students
                    </span>
                  </div>

                </div>

                <button
                  type="button"
                  onClick={() => toggleRequest(room.id)}
                  className={`mt-5 w-full rounded-xl px-4 py-3 text-sm font-medium transition ${
                    requested
                      ? "border border-green-400/30 bg-green-400/10 text-green-300"
                      : "bg-emerald-500 text-white hover:bg-emerald-600"
                  }`}
                >
                  {requested ? "Request Sent ✓" : "Request to Join →"}
                </button>

>>>>>>> origin/main
              </div>
            </div>
          )}

          {tab === "my-rooms" && myRooms.length > 0 && (
            <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
              {myRooms.map((room) => (
                <article key={room.id} className="rounded-2xl border border-white/10 bg-white/[0.035] p-5">
                  <div className="flex items-center justify-between gap-3">
                    <span className="rounded-full bg-violet-400/10 px-3 py-1 text-xs text-violet-300">
                      {room.topic || "Technical room"}
                    </span>
                    <span className="text-xs text-gray-400">{room.visibility}</span>
                  </div>
                  <h2 className="mt-5 text-lg font-semibold">{room.name}</h2>
                  <p className="mt-2 min-h-12 text-sm text-gray-400">{room.description || "No description provided."}</p>
                  <p className="mt-4 text-xs text-gray-400">Membership: {room.membership_role ?? "MEMBER"}</p>
                  <div className="mt-5 flex gap-2">
                    <Link href={`/dashboard/rooms/${room.id}`} className={`${actionClass} flex-1 text-center`}>
                      Open Room
                    </Link>
                    {room.membership_role !== "OWNER" && (
                      <button
                        type="button"
                        onClick={() => void leaveRoom(room)}
                        className="rounded-xl border border-white/15 px-4 py-3 text-sm text-gray-200 hover:bg-white/10"
                      >
                        Leave
                      </button>
                    )}
                  </div>
                </article>
              ))}
            </div>
          )}
          {tab === "my-rooms" && myRooms.length === 0 && requests.length === 0 && (
            <p className="rounded-2xl border border-white/10 p-8 text-center text-sm text-gray-400">
              You have not joined or requested any rooms yet.
            </p>
          )}

          {tab === "discover" && (
            <>
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-xl font-semibold">Explore Communities</h2>
                  <p className="mt-1 text-sm text-gray-400">Private rooms appear only when their owner enables discovery.</p>
                </div>
                <span className="text-xs text-gray-400">{discoverableRooms.length} rooms found</span>
              </div>
              <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
                {discoverableRooms.map((room) => {
                  const request = latestRequest(room.id);
                  const isJoined = joinedIds.has(room.id);
                  const isOwnerOrAdmin = room.membership_role === "OWNER" || room.membership_role === "ADMIN";
                  return (
                    <article key={room.id} className="flex flex-col rounded-2xl border border-white/10 bg-white/[0.035] p-5 transition hover:border-violet-400/40">
                      <div className="flex items-center justify-between gap-3">
                        <span className="rounded-full bg-violet-400/10 px-3 py-1 text-xs text-violet-300">{room.topic || "Technical room"}</span>
                        <span className={`text-xs ${room.visibility === "PRIVATE" ? "text-amber-300" : "text-emerald-300"}`}>
                          {room.visibility === "PRIVATE" ? "Private · discoverable" : "Public"}
                        </span>
                      </div>
                      <h3 className="mt-5 text-lg font-semibold">{room.name}</h3>
                      <p className="mt-3 min-h-16 text-sm leading-6 text-gray-400">{room.description || "No description provided."}</p>
                      <p className="mt-4 text-xs text-gray-400">Room slug: {room.slug}</p>
                      <div className="mt-auto flex flex-wrap gap-2 pt-5">
                        {isJoined ? (
                          <Link href={`/dashboard/rooms/${room.id}`} className={`${actionClass} flex-1 text-center`}>
                            Open Room
                          </Link>
                        ) : request?.status === "PENDING" ? (
                          <>
                            <span className="flex-1 rounded-xl border border-amber-400/30 bg-amber-400/10 px-4 py-3 text-center text-sm text-amber-200">Pending</span>
                            <button type="button" onClick={() => void cancelRequest(request)} className="rounded-xl border border-white/15 px-3 py-3 text-sm text-gray-200 hover:bg-white/10">Cancel</button>
                          </>
                        ) : (
                          <button
                            type="button"
                            disabled={busy}
                            onClick={() => void joinRoom(room)}
                            className={`${actionClass} w-full`}
                          >
                            {room.visibility === "PUBLIC" ? "Join Room" : "Request to Join"}
                          </button>
                        )}
                        {isOwnerOrAdmin && (
                          <button
                            type="button"
                            onClick={() => { setTab("manage"); void openManagement(room); }}
                            className="w-full rounded-xl border border-white/15 px-4 py-3 text-sm text-gray-200 hover:bg-white/10"
                          >
                            Manage Room
                          </button>
                        )}
                        {request && request.status !== "PENDING" && !isJoined && (
                          <p className="w-full text-center text-xs text-gray-400">Last request: {request.status.toLowerCase()}</p>
                        )}
                      </div>
                    </article>
                  );
                })}
              </div>
              {discoverableRooms.length === 0 && (
                <p className="rounded-2xl border border-white/10 p-10 text-center text-sm text-gray-400">
                  No rooms found. Try another search.
                </p>
              )}
            </>
          )}
        </section>
      )}

      {tab === "manage" && (
        <section className="space-y-6">
          <form onSubmit={(event) => void createRoom(event)} className="rounded-2xl border border-white/10 bg-white/[0.035] p-5">
            <h2 className="text-xl font-semibold">Create a Technical Room</h2>
            <div className="mt-4 grid gap-4 md:grid-cols-2">
              <label className="space-y-2 text-sm">Room name
                <input required maxLength={120} value={newName} onChange={(event) => setNewName(event.target.value)} className={fieldClass} />
              </label>
              <label className="space-y-2 text-sm">Topic
                <input maxLength={120} value={newTopic} onChange={(event) => setNewTopic(event.target.value)} className={fieldClass} />
              </label>
              <label className="space-y-2 text-sm md:col-span-2">Description
                <textarea maxLength={5000} rows={3} value={newDescription} onChange={(event) => setNewDescription(event.target.value)} className={fieldClass} />
              </label>
              <label className="space-y-2 text-sm">Visibility
                <select value={newVisibility} onChange={(event) => setNewVisibility(event.target.value as "PUBLIC" | "PRIVATE")} className={fieldClass}>
                  <option value="PUBLIC">Public — users can join immediately</option>
                  <option value="PRIVATE">Private — requires approval</option>
                </select>
              </label>
              {newVisibility === "PRIVATE" && (
                <label className="flex items-center gap-3 self-end pb-3 text-sm text-gray-300">
                  <input type="checkbox" checked={newDiscoverable} onChange={(event) => setNewDiscoverable(event.target.checked)} />
                  Show this private room in discovery
                </label>
              )}
            </div>
            <button type="submit" disabled={busy} className={`${actionClass} mt-5`}>Create Room</button>
          </form>

          <div className="grid gap-5 lg:grid-cols-[minmax(0,0.8fr)_minmax(0,1.2fr)]">
            <div className="rounded-2xl border border-white/10 bg-white/[0.035] p-5">
              <h2 className="text-lg font-semibold">Rooms You Manage</h2>
              {managementRooms.length === 0 ? (
                <p className="mt-4 text-sm text-gray-400">Your owned and admin rooms will appear here.</p>
              ) : (
                <div className="mt-4 space-y-3">
                  {managementRooms.map((room) => (
                    <button
                      key={room.id}
                      type="button"
                      onClick={() => void openManagement(room)}
                      className={`w-full rounded-xl border px-4 py-3 text-left transition ${
                        selectedRoom?.id === room.id ? "border-violet-400/50 bg-violet-400/10" : "border-white/10 hover:bg-white/[0.06]"
                      }`}
                    >
                      <span className="block font-medium">{room.name}</span>
                      <span className="mt-1 block text-xs text-gray-400">{room.visibility} · {room.membership_role}</span>
                    </button>
                  ))}
                </div>
              )}
            </div>

            {selectedRoom && (
              <div className="space-y-5">
                {selectedRoom.membership_role === "OWNER" && (
                  <form onSubmit={(event) => void saveRoomSettings(event)} className="rounded-2xl border border-white/10 bg-white/[0.035] p-5">
                    <h2 className="text-lg font-semibold">Room Settings</h2>
                    <div className="mt-4 grid gap-3">
                      <label className="space-y-2 text-sm">Name
                        <input required maxLength={120} value={selectedRoom.name} onChange={(event) => setSelectedRoom({ ...selectedRoom, name: event.target.value })} className={fieldClass} />
                      </label>
                      <label className="space-y-2 text-sm">Topic
                        <input maxLength={120} value={selectedRoom.topic ?? ""} onChange={(event) => setSelectedRoom({ ...selectedRoom, topic: event.target.value || null })} className={fieldClass} />
                      </label>
                      <label className="space-y-2 text-sm">Description
                        <textarea maxLength={5000} rows={3} value={selectedRoom.description ?? ""} onChange={(event) => setSelectedRoom({ ...selectedRoom, description: event.target.value || null })} className={fieldClass} />
                      </label>
                      <label className="space-y-2 text-sm">Visibility
                        <select value={selectedRoom.visibility} onChange={(event) => setSelectedRoom({ ...selectedRoom, visibility: event.target.value as "PUBLIC" | "PRIVATE" })} className={fieldClass}>
                          <option value="PUBLIC">Public</option>
                          <option value="PRIVATE">Private</option>
                        </select>
                      </label>
                      {selectedRoom.visibility === "PRIVATE" && (
                        <label className="flex items-center gap-3 text-sm text-gray-300">
                          <input type="checkbox" checked={selectedRoom.discoverable} onChange={(event) => setSelectedRoom({ ...selectedRoom, discoverable: event.target.checked })} />
                          Allow discovery (membership still requires approval)
                        </label>
                      )}
                    </div>
                    <button type="submit" className={`${actionClass} mt-4`}>Save Settings</button>
                  </form>
                )}

                <div className="rounded-2xl border border-white/10 bg-white/[0.035] p-5">
                  <h2 className="text-lg font-semibold">Pending Join Requests</h2>
                  <div className="mt-4 space-y-3">
                    {managedRequests.filter((request) => request.status === "PENDING").map((request) => (
                      <div key={request.id} className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-white/10 p-3">
                        <div>
                          <p className="font-medium">{request.user.full_name}</p>
                          <p className="text-xs text-gray-400">Requesting to join {selectedRoom.name}</p>
                        </div>
                        <div className="flex gap-2">
                          <button type="button" onClick={() => void decideRequest(request, "approve")} className="rounded-lg bg-emerald-500/20 px-3 py-2 text-sm text-emerald-200 hover:bg-emerald-500/30">Accept</button>
                          <button type="button" onClick={() => void decideRequest(request, "reject")} className="rounded-lg bg-rose-500/15 px-3 py-2 text-sm text-rose-200 hover:bg-rose-500/25">Reject</button>
                        </div>
                      </div>
                    ))}
                    {managedRequests.every((request) => request.status !== "PENDING") && (
                      <p className="text-sm text-gray-400">No pending requests.</p>
                    )}
                  </div>
                </div>

                <div className="rounded-2xl border border-white/10 bg-white/[0.035] p-5">
                  <h2 className="text-lg font-semibold">Active Members ({members.length})</h2>
                  <div className="mt-4 divide-y divide-white/10">
                    {members.map((member) => (
                      <div key={member.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                        <div>
                          <p className="font-medium">{member.user.full_name}</p>
                          <p className="text-xs text-gray-400">{member.role}</p>
                        </div>
                        <div className="flex flex-wrap items-center gap-2">
                          {selectedRoom.membership_role === "OWNER" && member.role !== "OWNER" && (
                            <select
                              aria-label={`Role for ${member.user.full_name}`}
                              value={member.role}
                              onChange={(event) => void changeMemberRole(member, event.target.value as ManagedRole)}
                              className="rounded-lg border border-white/10 bg-[#0c1120] px-3 py-2 text-sm"
                            >
                              <option value="MEMBER">Member</option>
                              <option value="MODERATOR">Moderator</option>
                              <option value="ADMIN">Admin</option>
                            </select>
                          )}
                          {member.role !== "OWNER" && (selectedRoom.membership_role === "OWNER" || member.role === "MEMBER") && (
                            <button type="button" onClick={() => void removeMember(member)} className="rounded-lg border border-rose-400/30 px-3 py-2 text-sm text-rose-200 hover:bg-rose-500/10">
                              Remove
                            </button>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>
        </section>
      )}
    </div>
  );
}
