import React, { useEffect, useRef, useState } from "react";
import { useChatStream } from "../hooks/useChatStream.js";
import MessageBubble from "./MessageBubble.jsx";

const SUGGESTIONS = [
  "What are the monthly fees on chequing accounts?",
  "Am I covered if the bank fails?",
  "How much down payment do I need for a $600,000 home?",
  "What should I do if I spot a transaction I don't recognize?",
  "Is there a free account for international students?",
];

export default function ChatWindow() {
  const { messages, sendMessage, isStreaming } = useChatStream();
  const [draft, setDraft] = useState("");
  const scrollRef = useRef(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({
      top: scrollRef.current.scrollHeight,
      behavior: "smooth",
    });
  }, [messages]);

  const submit = () => {
    sendMessage(draft);
    setDraft("");
  };

  return (
    <div className="chat-window">
      <div className="messages" ref={scrollRef}>
        {messages.length === 0 && (
          <div className="empty-state">
            <p className="empty-title">Ask about accounts, fees, mortgages, or fraud protection.</p>
            <div className="suggestions">
              {SUGGESTIONS.map((q) => (
                <button key={q} className="suggestion" onClick={() => sendMessage(q)}>
                  {q}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((m, i) => (
          <MessageBubble
            key={i}
            message={m}
            isLast={i === messages.length - 1}
            isStreaming={isStreaming}
          />
        ))}
      </div>

      <div className="composer">
        <textarea
          value={draft}
          rows={1}
          placeholder="Ask a banking question…"
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              submit();
            }
          }}
        />
        <button
          className="send"
          onClick={submit}
          disabled={isStreaming || !draft.trim()}
        >
          {isStreaming ? "Answering…" : "Ask"}
        </button>
      </div>
    </div>
  );
}
