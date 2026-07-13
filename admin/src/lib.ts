export function cn(...parts: Array<string | false | null | undefined>) {
  return parts.filter(Boolean).join(" ");
}

const API_BASE = import.meta.env.VITE_API_BASE || "";

export function getToken() {
  return localStorage.getItem("zl_admin_token") || "";
}

export function setToken(token: string) {
  localStorage.setItem("zl_admin_token", token);
}

export function clearToken() {
  localStorage.removeItem("zl_admin_token");
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers || {});
  if (!headers.has("Content-Type") && init.body) {
    headers.set("Content-Type", "application/json");
  }
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);

  const res = await fetch(`${API_BASE}${path}`, { ...init, headers });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || res.statusText);
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

export type Plan = {
  id: number;
  software_id: number;
  software_name: string;
  display_name: string;
  version: string;
  platform: string;
  markdown: string;
  script_type: string;
  script_content: string;
  official_link: string;
  valid_count: number;
  invalid_count: number;
  select_count: number;
  created_at: string;
  updated_at: string;
};

export type Feedback = {
  id: number;
  plan_id: number;
  rating: string;
  comment: string;
  platform: string;
  handled: boolean;
  created_at: string;
  software_name: string;
  version: string;
  plan_platform: string;
};

export type Stat = {
  software_name: string;
  version: string;
  platform: string;
  count: number;
};
