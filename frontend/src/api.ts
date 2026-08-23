const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

export interface PersonaInfo {
  key: string;
  name: string;
  description: string;
}

export interface ChatResponse {
  session_id: string;
  reply: string;
  persona: string;
}

async function handle<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed with status ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export function fetchPersonas(): Promise<PersonaInfo[]> {
  return fetch(`${API_BASE_URL}/api/personas`).then((res) => handle<PersonaInfo[]>(res));
}

export function sendMessage(params: {
  message: string;
  sessionId: string | null;
  persona: string;
}): Promise<ChatResponse> {
  return fetch(`${API_BASE_URL}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message: params.message,
      session_id: params.sessionId,
      persona: params.persona,
    }),
  }).then((res) => handle<ChatResponse>(res));
}

export function resetSession(sessionId: string): Promise<void> {
  return fetch(`${API_BASE_URL}/api/reset`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId }),
  })
    .then((res) => handle<{ status: string }>(res))
    .then(() => undefined);
}
