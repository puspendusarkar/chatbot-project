import { useEffect, useState } from "react";
import { fetchPersonas, resetSession, sendMessage } from "./api";
import type { PersonaInfo } from "./api";
import type { ChatMessage } from "./types";
import { MessageList } from "./components/MessageList";
import { ChatInput } from "./components/ChatInput";
import { PersonaSelector } from "./components/PersonaSelector";
import "./App.css";

const SESSION_STORAGE_KEY = "chatbot.session_id";

function newId(): string {
  return crypto.randomUUID();
}

export default function App() {
  const [personas, setPersonas] = useState<PersonaInfo[]>([]);
  const [persona, setPersona] = useState("assistant");
  const [sessionId, setSessionId] = useState<string | null>(() =>
    localStorage.getItem(SESSION_STORAGE_KEY),
  );
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchPersonas()
      .then((list) => {
        setPersonas(list);
        setPersona((current) => (list.some((p) => p.key === current) ? current : list[0]?.key ?? current));
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Could not reach the chatbot API."));
  }, []);

  async function handleSend(text: string) {
    setError(null);
    setMessages((prev) => [...prev, { id: newId(), role: "user", content: text }]);
    setIsLoading(true);

    try {
      const res = await sendMessage({ message: text, sessionId, persona });
      setSessionId(res.session_id);
      localStorage.setItem(SESSION_STORAGE_KEY, res.session_id);
      setMessages((prev) => [...prev, { id: newId(), role: "assistant", content: res.reply }]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong.");
    } finally {
      setIsLoading(false);
    }
  }

  async function handleReset() {
    setMessages([]);
    setError(null);
    if (sessionId) {
      try {
        await resetSession(sessionId);
      } catch {
        // Session may already be gone server-side (e.g. API restarted);
        // a fresh one is created on the next message regardless.
      }
    }
    localStorage.removeItem(SESSION_STORAGE_KEY);
    setSessionId(null);
  }

  return (
    <div className="app">
      <header className="app-header">
        <h1>Chatbot</h1>
        <div className="app-header-controls">
          <PersonaSelector personas={personas} value={persona} onChange={setPersona} disabled={isLoading} />
          <button className="reset-button" onClick={handleReset} disabled={isLoading}>
            Reset
          </button>
        </div>
      </header>

      <main className="chat-panel">
        <MessageList messages={messages} isLoading={isLoading} />
      </main>

      {error && <div className="error-banner">{error}</div>}

      <footer>
        <ChatInput disabled={isLoading} onSend={handleSend} />
      </footer>
    </div>
  );
}
