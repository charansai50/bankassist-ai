import React, { useState } from "react";

export default function CitationChip({ citation }) {
  const [open, setOpen] = useState(false);
  const { n, source, section, similarity, excerpt } = citation;

  return (
    <div className={`citation-chip ${open ? "open" : ""}`}>
      <button
        className="citation-tab"
        onClick={() => setOpen((o) => !o)}
        aria-expanded={open}
      >
        <span className="citation-n">[{n}]</span>
        <span className="citation-source">{source}</span>
        <span className="citation-sim">{(similarity * 100).toFixed(0)}%</span>
      </button>
      {open && (
        <div className="citation-body">
          {section && <p className="citation-section">§ {section}</p>}
          <p className="citation-excerpt">{excerpt}</p>
        </div>
      )}
    </div>
  );
}
