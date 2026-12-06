export type ConversationTurn = {
  role: "user" | "assistant";
  content: string;
};

export type AIAgentResult = {
  agent: string;
  success: boolean;
  result: unknown;
  error: string | null;
};

export type AIChatResponse = {
  success: boolean;
  answer: string;
  selected_agents: string[];
  agent_results: AIAgentResult[];
  request_id: string;
  conversation_id: string | null;
};

export type AIConversationHistory = {
  conversation_id: string;
  messages: ConversationTurn[];
};

export type User = {
  id: string;
  email: string;
  full_name: string;
  role: string;
  is_verified: boolean;
};
export type NamedItem = { id: string; name: string };
export type Profile = {
  id: string;
  user_id: string;
  profile_type: string;
  department?: string | null;
  academic_year?: number | null;
  semester?: string | null;
  technical_background?: string | null;
  graduation_year?: number | null;
  cgpa?: number | null;
  leaderboard_visible?: boolean | null;
  bio?: string | null;
  learning_goals?: string | null;
  skills_discoverable?: boolean | null;
  headline?: string | null;
  university?: string | null;
  location?: string | null;
  profile_picture_url?: string | null;
  cover_image_url?: string | null;
  degree?: string | null;
  major?: string | null;
  start_year?: number | null;
  career_goals?: string | null;
  orcid_url?: string | null;
  google_scholar_url?: string | null;
  profile_public?: boolean;
  education_public?: boolean;
  cgpa_public?: boolean;
  skills_public?: boolean;
  experience_public?: boolean;
  projects_public?: boolean;
  publications_public?: boolean;
  records_public?: boolean;
  designation?: string | null;
  introduction?: string | null;
  areas_of_expertise?: string | null;
  research_interests?: string | null;
  mentorship_interests?: string | null;
  graduation_program?: string | null;
  professional_background?: string | null;
  current_professional_field?: string | null;
  job_title?: string | null;
  company?: string | null;
  experience_years?: number | null;
  linkedin_url?: string | null;
  github_url?: string | null;
  mentorship_available?: boolean | null;
};
export type Room = {
  id: string;
  owner_id: string;
  name: string;
  slug: string;
  description: string | null;
  topic: string | null;
  visibility: "PUBLIC" | "PRIVATE";
  discoverable: boolean;
  is_archived: boolean;
  membership_role: "OWNER" | "ADMIN" | "MODERATOR" | "MEMBER" | null;
};
export type RoomUser = { id: string; full_name: string; role: string };
export type RoomMembership = {
  id: string;
  room_id: string;
  user_id: string;
  role: "OWNER" | "ADMIN" | "MODERATOR" | "MEMBER";
  is_active: boolean;
  user: RoomUser;
};
export type RoomMembershipRequest = {
  id: string;
  room_id: string;
  user_id: string;
  status: "PENDING" | "APPROVED" | "REJECTED" | "CANCELLED";
  user: RoomUser;
};
export type Task = {
  id: string;
  room_id: string;
  creator_id: string;
  title: string;
  description: string | null;
  instructions: string | null;
  difficulty: string;
  status: string;
  starts_at: string | null;
  due_at: string | null;
  max_score: number;
  allow_resubmission: boolean;
  max_attempts: number | null;
};
export type Progress = {
  user_id: string;
  room_id: string | null;
  total_tasks: number;
  completed_tasks: number;
  pending_tasks: number;
  awaiting_review: number;
  evaluated_tasks: number;
  average_score: number | null;
  total_earned_score: number;
  total_possible_score: number;
  completion_percentage: number;
};
export type ProfileSkill = {
  skill_id: string;
  name: string;
  category: string | null;
  proficiency: "beginner" | "intermediate" | "advanced" | "expert";
  endorsement_count: number;
};
export type ProfileExperience = {
  id: string;
  profile_id: string;
  experience_type:
    | "job"
    | "internship"
    | "research_fellowship"
    | "teaching"
    | "other";
  organization: string;
  position: string;
  employment_type:
    | "full_time"
    | "part_time"
    | "contract"
    | "internship"
    | "volunteer"
    | "other";
  start_date: string;
  end_date: string | null;
  description: string | null;
};
export type ProfilePublication = {
  id: string;
  profile_id: string;
  title: string;
  research_project: string | null;
  doi: string | null;
  venue: string | null;
  published_at: string | null;
  url: string | null;
};
export type ProfilePortfolioRecord = {
  id: string;
  record_type: "ACHIEVEMENT" | "CERTIFICATION";
  title: string;
  description: string | null;
  issuing_organization: string | null;
  credential_url: string | null;
  occurred_at: string | null;
};
export type Project = {
  id: string;
  owner_id: string;
  team_id: string | null;
  title: string;
  description: string | null;
  objectives: string | null;
  project_type: string | null;
  technologies: string[];
  github_url: string | null;
  live_demo_url: string | null;
  image_url: string | null;
  contributors: string[];
  visibility: string;
  status: string;
};
export type PublicStudentProfile = {
  user_id: string;
  full_name: string;
  headline: string | null;
  university: string | null;
  department: string | null;
  location: string | null;
  profile_picture_url: string | null;
  cover_image_url: string | null;
  bio: string | null;
  career_goals: string | null;
  degree: string | null;
  major: string | null;
  start_year: number | null;
  graduation_year: number | null;
  cgpa: number | null;
  orcid_url: string | null;
  google_scholar_url: string | null;
  interests: string[];
  skills: ProfileSkill[];
  experiences: ProfileExperience[];
  publications: ProfilePublication[];
  projects: Project[];
  records: ProfilePortfolioRecord[];
};
export type Team = {
  id: string;
  owner_id: string;
  name: string;
  description: string | null;
  visibility: string;
  status: string;
};
export type Opportunity = {
  id: string;
  owner_id: string;
  title: string;
  description: string;
  opportunity_type: string;
  organization: string;
  location: string | null;
  application_url: string | null;
  deadline: string | null;
  status: string;
};
export type AlumniDashboardStats = {
  total_opportunities: number;
  active_opportunities: number;
  mentorship_requests: number;
  pending_requests: number;
  published_guidance: number;
};
export type CareerGuidance = {
  id: string;
  alumni_id: string;
  alumni_name: string;
  title: string;
  content: string;
  topic: string;
  status: string;
  published_at: string | null;
};
export type Mentor = {
  user_id: string;
  full_name: string;
  department: string | null;
  graduation_program: string | null;
  graduation_year: number | null;
  current_professional_field: string | null;
  job_title: string | null;
  company: string | null;
  expertise: string | null;
  skills: string[];
  bio: string | null;
};
export type MentorshipRequest = {
  id: string;
  student_id: string;
  student_name: string;
  alumni_id: string;
  alumni_name: string;
  message: string;
  response: string | null;
  status: string;
  responded_at: string | null;
};
export type LeaderboardEntry = {
  user_id: string;
  full_name: string;
  department: string | null;
  graduation_year: number | null;
  cgpa: number | null;
  rank: number;
  skill_activity_score: number;
  skill_count: number;
  project_count: number;
  achievement_count: number;
  course_count: number;
  activity_count: number;
  skills: string[];
};
export type LeaderboardResponse = {
  ranking: "academic" | "skills";
  page: number;
  limit: number;
  total: number;
  top_three: LeaderboardEntry[];
  entries: LeaderboardEntry[];
};
export type PortfolioRecord = {
  id: string;
  record_type: "ACHIEVEMENT" | "COURSE" | "ACTIVITY";
  title: string;
  description: string | null;
  source: string | null;
  status: string | null;
  occurred_at: string | null;
};
export type StudentLeaderboardProfile = {
  user_id: string;
  full_name: string;
  department: string | null;
  graduation_year: number | null;
  academic_year: number | null;
  semester: string | null;
  cgpa: number | null;
  bio: string | null;
  skills: string[];
  projects: Project[];
  achievements: PortfolioRecord[];
  courses: PortfolioRecord[];
  activities: PortfolioRecord[];
  academic_rank: number | null;
  skill_activity_rank: number | null;
  skill_activity_score: number;
};

type AuthResponse = {
  access_token: string;
  csrf_token: string;
};

export type DemoRole = "student" | "teacher" | "alumni";

type ApiErrorBody = {
  error?: { message?: string; details?: unknown };
  detail?: string;
  message?: string;
};

const API_BASE_URL = (
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1"
).replace(/\/$/, "");
const ACCESS_TOKEN_KEY = "t2s_access_token";
const CSRF_TOKEN_KEY = "t2s_csrf_token";
let refreshInFlight: Promise<string> | null = null;
const emailVerificationRequests = new Map<string, Promise<void>>();

export class ApiError extends Error {
  constructor(
    message: string,
    public readonly status: number,
    public readonly details?: unknown,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function responseError(response: Response): Promise<ApiError> {
  let message = `Request failed (${response.status}).`;
  try {
    const body = (await response.json()) as ApiErrorBody;
    message = body.error?.message ?? body.detail ?? body.message ?? message;
    return new ApiError(message, response.status, body.error?.details);
  } catch {
    // Keep the status-based message for non-JSON responses.
  }
  return new ApiError(message, response.status);
}

async function readAuthResponse(response: Response): Promise<AuthResponse> {
  if (!response.ok) throw await responseError(response);
  return (await response.json()) as AuthResponse;
}

function saveAuth(auth: AuthResponse) {
  window.sessionStorage.setItem(ACCESS_TOKEN_KEY, auth.access_token);
  window.sessionStorage.setItem(CSRF_TOKEN_KEY, auth.csrf_token);
}

export async function login(email: string, password: string): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/auth/login`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  saveAuth(await readAuthResponse(response));
}

export async function loginWithDemoAccount(role: DemoRole): Promise<void> {
  const response = await fetch("/api/demo-login", {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ role }),
  });
  saveAuth(await readAuthResponse(response));
}

export async function registerAccount(
  email: string,
  fullName: string,
  password: string,
): Promise<User> {
  const response = await fetch(`${API_BASE_URL}/auth/register`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, full_name: fullName, password }),
  });
  if (!response.ok) throw await responseError(response);
  return (await response.json()) as User;
}

export async function verifyEmail(token: string): Promise<void> {
  const existingRequest = emailVerificationRequests.get(token);
  if (existingRequest) return existingRequest;
  const request = (async () => {
    const response = await fetch(`${API_BASE_URL}/auth/email/verify`, {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token }),
    });
    if (!response.ok) throw await responseError(response);
  })();
  // Keep both outcomes for this browser page lifetime. Strict Mode effect
  // replay and remounts must observe the same request/result for a one-time token.
  emailVerificationRequests.set(token, request);
  return request;
}

export function hasAccessToken(): boolean {
  return Boolean(window.sessionStorage.getItem(ACCESS_TOKEN_KEY));
}

function getAccessToken(): string | null {
  return window.sessionStorage.getItem(ACCESS_TOKEN_KEY);
}

async function performAccessTokenRefresh(): Promise<string> {
  let csrfToken = window.sessionStorage.getItem(CSRF_TOKEN_KEY);
  if (!csrfToken) {
    const csrfResponse = await fetch(`${API_BASE_URL}/auth/csrf`, {
      credentials: "include",
    });
    if (!csrfResponse.ok) {
      throw await responseError(csrfResponse);
    }
    const body = (await csrfResponse.json()) as { csrf_token: string };
    csrfToken = body.csrf_token;
    window.sessionStorage.setItem(CSRF_TOKEN_KEY, csrfToken);
  }

  const response = await fetch(`${API_BASE_URL}/auth/refresh`, {
    method: "POST",
    credentials: "include",
    headers: { "X-CSRF-Token": csrfToken },
  });
  const auth = await readAuthResponse(response);
  saveAuth(auth);
  return auth.access_token;
}

function expireSession(): void {
  clearAuthTokens();
  if (window.location.pathname !== "/login") {
    window.location.replace("/login");
  }
}

function refreshAccessToken(): Promise<string> {
  if (!refreshInFlight) {
    refreshInFlight = performAccessTokenRefresh()
      .catch((error: unknown) => {
        expireSession();
        throw error;
      })
      .finally(() => {
        refreshInFlight = null;
      });
  }
  return refreshInFlight;
}

async function tokenAfterUnauthorized(rejectedToken: string): Promise<string> {
  // Another request may already have completed the shared refresh while this
  // request's 401 was in flight. Reuse that newer token instead of rotating again.
  const currentToken = getAccessToken();
  if (currentToken && currentToken !== rejectedToken) return currentToken;
  return refreshAccessToken();
}

export async function sendAIChat(
  message: string,
  conversationContext: ConversationTurn[],
  conversationId: string | null = null,
): Promise<AIChatResponse> {
  let accessToken = getAccessToken();
  if (!accessToken) {
    throw new ApiError("Please sign in to use T2S AI chat.", 401);
  }

  const send = (token: string) =>
    fetch(`${API_BASE_URL}/ai/chat`, {
      method: "POST",
      credentials: "include",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({
        message,
        conversation_context: conversationContext,
        conversation_id: conversationId,
      }),
    });

  let response = await send(accessToken);
  if (response.status === 401) {
    try {
      accessToken = await tokenAfterUnauthorized(accessToken);
    } catch {
      throw new ApiError("Your session expired. Please sign in again.", 401);
    }
    response = await send(accessToken);
  }
  if (!response.ok) {
    const error = await responseError(response);
    if (response.status === 401) expireSession();
    throw error;
  }
  return (await response.json()) as AIChatResponse;
}

export async function getAIConversation(
  conversationId: string,
): Promise<AIConversationHistory> {
  return apiRequest<AIConversationHistory>(
    `/ai/conversations/${conversationId}`,
  );
}

export async function getPublicStudentProfile(
  userId: string,
): Promise<PublicStudentProfile> {
  const response = await fetch(
    `${API_BASE_URL}/profiles/${encodeURIComponent(userId)}/public`,
    { cache: "no-store" },
  );
  if (!response.ok) throw await responseError(response);
  return (await response.json()) as PublicStudentProfile;
}

function clearAuthTokens(): void {
  window.sessionStorage.removeItem(ACCESS_TOKEN_KEY);
  window.sessionStorage.removeItem(CSRF_TOKEN_KEY);
  window.sessionStorage.removeItem("t2s_ai_conversation_id");
}

export async function logout(): Promise<void> {
  try {
    let csrfToken = window.sessionStorage.getItem(CSRF_TOKEN_KEY);
    if (!csrfToken) {
      const response = await fetch(`${API_BASE_URL}/auth/csrf`, {
        credentials: "include",
      });
      if (response.ok) {
        csrfToken = ((await response.json()) as { csrf_token: string })
          .csrf_token;
      }
    }
    if (csrfToken) {
      await apiRequest("/auth/logout", {
        method: "POST",
        headers: { "X-CSRF-Token": csrfToken },
      });
    }
  } finally {
    clearAuthTokens();
  }
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  let token = getAccessToken();
  if (!token) throw new ApiError("Please sign in to continue.", 401);
  const send = (accessToken: string) =>
    fetch(`${API_BASE_URL}${path}`, {
      ...options,
      credentials: "include",
      headers: {
        ...(options.body ? { "Content-Type": "application/json" } : {}),
        ...options.headers,
        Authorization: `Bearer ${accessToken}`,
      },
    });
  let response = await send(token);
  if (response.status === 401) {
    try {
      token = await tokenAfterUnauthorized(token);
    } catch {
      throw new ApiError("Your session expired. Please sign in again.", 401);
    }
    response = await send(token);
  }
  if (!response.ok) {
    const error = await responseError(response);
    if (response.status === 401) expireSession();
    throw error;
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}
