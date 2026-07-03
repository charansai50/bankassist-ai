import React from "react";
import CitationChip from "./CitationChip.jsx";

export default function MessageBubble({ message, isLast, isStreaming }) {
  const { role, content, citations = [], guarded, error } = message;
  const streamingNow = isLast && isStreaming && role === "assistant";

  return (
    <div className={`bubble-row ${role}`}>
      <div className={`bubble ${role}`}>
        {role === "assistant" && <span className="bubble-label">BankAssist</span>}
        <p className="bubble-text">
          {content}
          {streamingNow && <span className="caret" aria-hidden="true" />}
        </p>

        {error && <p className="bubble-error">Something went wrong: {error}</p>}

        {guarded && !streamingNow && (
          <p className="guarded-note">
            Guardrail engaged — no relevant passage was found, so no answer was generated.
          </p>
        )}

        {citations.length > 0 && (
          <div className="citations">
            <span className="citations-label">Sources</span>
            {citations.map((c) => (
              <CitationChip key={c.n} citation={c} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
