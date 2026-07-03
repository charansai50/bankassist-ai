import { useCallback, useRef, useState } from "react";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

/**
 * Manages the message list and streams answers from POST /chat (SSE).
 * Message shape: { role: "user"|"assistant", content, citations?, guarded?, error? }
 */
export function useChatStream() {
  const [messages, setMessages] = useState([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const sessionIdRef = useRef(
    typeof crypto !== "undefined" && crypto.randomUUID
      ? crypto.randomUUID()
      : String(Date.now())
  );

  const sendMessage = useCallback(
    async (text) => {
      const question = text.trim();
      if (!question || isStreaming) return;

      setMessages((prev) => [
        ...prev,
        { role: "user", content: question },
        { role: "assistant", content: "", citations: [], guarded: false },
      ]);
      setIsStreaming(true);

      const patchLast = (patch) =>
        setMessages((prev) => {
          const next = [...prev];
          const last = next[next.length - 1];
          next[next.length - 1] =
            typeof patch === "function" ? patch(last) : { ...last, ...patch };
          return next;
        });

      try {
        const res = await fetch(`${API_URL}/chat`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            session_id: sessionIdRef.current,
            message: question,
          }),
        });
        if (!res.ok || !res.body) {
          throw new Error(`Server responded ${res.status}`);
        }

        const reader = res.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";

        while (true) {
          const { value, done } = await reader.read();
          if (done) break;
          buffer += decoder.decode(value, { stream: true });

          // SSE frames are separated by a blank line
          const frames = buffer.split("\n\n");
          buffer = frames.pop() || "";

          for (const frame of frames) {
            const line = frame.split("\n").find((l) => l.startsWith("data: "));
            if (!line) continue;
            const event = JSON.parse(line.slice(6));

            if (event.type === "token") {
              patchLast((last) => ({
                ...last,
                content: last.content + event.text,
              }));
            } else if (event.type === "done") {
              patchLast({ citations: event.citations, guarded: event.guarded });
            } else if (event.type === "error") {
              patchLast({ error: event.message });
            }
          }
        }
      } catch (err) {
        patchLast({ error: err.message });
      } finally {
        setIsStreaming(false);
      }
    },
    [isStreaming]
  );

  return { messages, sendMessage, isStreaming };
}
