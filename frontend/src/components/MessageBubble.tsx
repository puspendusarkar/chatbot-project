import type { ChatMessage } from "../types";

export function MessageBubble({ message }: { message: ChatMessage }) {
  return (
    <div className={`message ${message.role}`}>
      <div className="message-role">{message.role === "user" ? "You" : "Bot"}</div>
      <div className="message-content">{message.content}</div>
    </div>
  );
}
