import axios, { AxiosError } from "axios";
import { useAuth } from "@/stores/auth";

const baseURL = import.meta.env.VITE_API_BASE ?? "";

export const api = axios.create({
  baseURL,
  timeout: 30_000,
});

// ---- attach JWT ----
api.interceptors.request.use((cfg) => {
  const token = useAuth.getState().token;
  if (token) cfg.headers.Authorization = `Bearer ${token}`;
  return cfg;
});

// ---- handle 401 ----
api.interceptors.response.use(
  (r) => r,
  (err: AxiosError) => {
    if (err.response?.status === 401) {
      useAuth.getState().logout();
    }
    return Promise.reject(err);
  }
);

// ============================================================
//  Typed API helpers
// ============================================================

export interface SearchFilters {
  keywords?: string[];
  phrases?: string[];
  exclude?: string[];
  hashtags?: string[];
  mentions?: string[];
  lang?: string | null;
  location?: string | null;
  min_likes?: number;
  min_retweets?: number;
  min_replies?: number;
  min_views?: number;
  date_from?: string | null;
  date_to?: string | null;
  verified_only?: boolean;
  min_followers?: number;
  bio_contains?: string | null;
  content_type?: "any" | "text" | "photo" | "video" | "link";
  sentiment?: "any" | "positive" | "negative" | "neutral";
  topic?: string | null;
  ai_classify?: boolean;
  min_relevance?: number;
  regex?: string | null;
  max_results?: number;
  source?: "auto" | "api" | "scrape";
}

export interface PostOut {
  id: number;
  x_post_id: string;
  text: string;
  url?: string;
  lang?: string;
  likes: number;
  retweets: number;
  replies: number;
  quotes: number;
  views: number;
  hashtags: string[];
  mentions: string[];
  media: { type?: string; url?: string }[];
  sentiment?: string;
  sentiment_score?: number;
  topic?: string;
  virality_score?: number;
  saved: boolean;
  source: string;
  created_at: string;
  fetched_at: string;
  author?: {
    id: number;
    username: string;
    display_name?: string;
    avatar_url?: string;
    verified?: boolean;
    followers?: number;
    bot_score?: number;
  };
}

export interface TaskOut {
  id: number;
  name: string;
  status: "pending" | "running" | "paused" | "completed" | "failed" | "cancelled";
  progress: number;
  posts_found: number;
  params: Record<string, unknown>;
  error?: string | null;
  started_at?: string | null;
  finished_at?: string | null;
  created_at: string;
}

export interface DashboardStats {
  posts_total: number;
  authors_total: number;
  active_tasks: number;
  ws_clients: number;
  speed_per_minute: number;
}

// ---- endpoints ----

export const apiAuth = {
  login: async (username: string, password: string) => {
    const fd = new FormData();
    fd.append("username", username);
    fd.append("password", password);
    const r = await api.post("/api/auth/login", fd);
    return r.data as { access_token: string; refresh_token: string };
  },
  me: async () => (await api.get("/api/auth/me")).data,
};

export const apiPosts = {
  list: async (params: Record<string, any> = {}) =>
    (await api.get("/api/posts", { params })).data,
  get: async (id: number) => (await api.get(`/api/posts/${id}`)).data as PostOut,
  toggleSave: async (id: number) =>
    (await api.post(`/api/posts/${id}/save`)).data as PostOut,
  semantic: async (q: string, limit = 30) =>
    (await api.post("/api/posts/semantic", null, { params: { query: q, limit } }))
      .data as PostOut[],
};

export const apiSearch = {
  start: async (filters: SearchFilters) =>
    (await api.post("/api/search", filters)).data as TaskOut,
};

export const apiTasks = {
  list: async () => (await api.get("/api/tasks")).data as TaskOut[],
  cancel: async (id: number) => (await api.delete(`/api/tasks/${id}`)).data as TaskOut,
};

export const apiPresets = {
  list: async () => (await api.get("/api/presets")).data,
  create: async (payload: any) => (await api.post("/api/presets", payload)).data,
  update: async (id: number, payload: any) =>
    (await api.put(`/api/presets/${id}`, payload)).data,
  remove: async (id: number) => (await api.delete(`/api/presets/${id}`)).data,
};

export const apiAnalytics = {
  dashboard: async () => (await api.get("/api/analytics/dashboard")).data as DashboardStats,
  timeseries: async (hours = 24, bucket = 60) =>
    (await api.get("/api/analytics/timeseries", { params: { hours, bucket_minutes: bucket } }))
      .data as { t: string; count: number }[],
  top: async () => (await api.get("/api/analytics/top")).data as { hashtags: [string, number][]; keywords: [string, number][] },
  trending: async (window_hours = 2) =>
    (await api.get("/api/analytics/trending", { params: { window_hours } })).data as [string, number][],
  summary: async (hashtag?: string) =>
    (await api.get("/api/analytics/summary", { params: { hashtag, limit: 30 } })).data as { summary: string; based_on_posts: number },
};

export const apiAccounts = {
  list: async () => (await api.get("/api/accounts")).data,
  create: async (p: any) => (await api.post("/api/accounts", p)).data,
  remove: async (id: number) => (await api.delete(`/api/accounts/${id}`)).data,
};

export const apiProxies = {
  list: async () => (await api.get("/api/proxies")).data,
  create: async (p: any) => (await api.post("/api/proxies", p)).data,
  remove: async (id: number) => (await api.delete(`/api/proxies/${id}`)).data,
  test: async () => (await api.post("/api/proxies/test")).data,
};

export const apiExports = {
  download: async (req: { format: string; saved_only?: boolean; task_id?: number; limit?: number }) => {
    const r = await api.post("/api/export", req, { responseType: "blob" });
    return r;
  },
};

export const apiLogs = {
  tail: async (lines = 200) => (await api.get("/api/logs", { params: { lines } })).data as { lines: string[] },
};
