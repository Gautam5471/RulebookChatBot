const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

const TOKEN_STORAGE_KEY = "rulebook_admin_token";
const ADMIN_USER_KEY = "rulebook_admin_user";

export function getStoredToken() {
  return localStorage.getItem(TOKEN_STORAGE_KEY) || "";
}

export function getStoredAdminUser() {
  return localStorage.getItem(ADMIN_USER_KEY) || "";
}

export function setAuthSession(token, username) {
  localStorage.setItem(TOKEN_STORAGE_KEY, token);
  localStorage.setItem(ADMIN_USER_KEY, username);
}

export function clearAuthSession() {
  localStorage.removeItem(TOKEN_STORAGE_KEY);
  localStorage.removeItem(ADMIN_USER_KEY);
}

async function request(path, options = {}) {
  const token = getStoredToken();
  const headers = { ...(options.headers || {}) };

  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  if (!(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers,
    });
  } catch {
    throw new Error(
      "Unable to reach the RuleBook AI backend server. Please verify the API server is running."
    );
  }

  const contentType = response.headers.get("content-type") || "";
  const data = contentType.includes("application/json")
    ? await response.json().catch(() => ({}))
    : await response.text();

  if (!response.ok) {
    if (response.status === 401 && token && !path.includes("/api/auth/login")) {
      clearAuthSession();
    }
    const detail =
      (typeof data === "object" && data?.detail) ||
      (typeof data === "string" && data) ||
      `Request failed with status ${response.status}`;
    const err = new Error(detail);
    err.status = response.status;
    throw err;
  }

  return data;
}

export const api = {
  getHealth: () => request("/api/health"),

  // Chat & Conversations
  sendMessage: (question, conversationId = null) =>
    request("/api/chat", {
      method: "POST",
      body: JSON.stringify({
        question,
        conversation_id: conversationId,
      }),
    }),

  listConversations: () => request("/api/conversations"),
  getConversation: (conversationId) => request(`/api/conversations/${conversationId}`),
  deleteConversation: (conversationId) =>
    request(`/api/conversations/${conversationId}`, { method: "DELETE" }),

  // Documents
  listDocuments: (includeConfidential = false) =>
    request(`/api/documents?include_confidential=${includeConfidential ? "true" : "false"}`),

  uploadDocument: (file, accessLevel = "public") => {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("access_level", accessLevel);
    return request("/api/documents/upload", {
      method: "POST",
      body: formData,
    });
  },

  getDocumentDetail: (documentId) => request(`/api/documents/${documentId}`),
  deleteDocument: (documentId) =>
    request(`/api/documents/${documentId}`, { method: "DELETE" }),
  seedSampleRulebooks: () =>
    request("/api/documents/seed-sample", { method: "POST" }),

  // Auth & Admin
  loginAdmin: (username, password) =>
    request("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    }),
  getAdminProfile: () => request("/api/auth/me"),
  getAdminStats: () => request("/api/admin/stats"),
};
