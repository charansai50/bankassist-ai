import React from "react";
import ChatWindow from "./components/ChatWindow.jsx";

export default function App() {
  return (
    <div className="app">
      <header className="masthead">
        <div className="masthead-inner">
          <div className="wordmark">
            <span className="wordmark-mark">MT</span>
            <div>
              <h1>BankAssist&nbsp;AI</h1>
              <p className="wordmark-sub">Maple Trust Bank · grounded answers, cited sources</p>
            </div>
          </div>
          <span className="badge-demo">Demo knowledge base</span>
        </div>
      </header>

      <main className="chat-shell">
        <ChatWindow />
      </main>

      <footer className="disclaimer">
        BankAssist answers only from its document library and cites every source.
        It does not provide financial advice. Fictional bank, for demonstration.
      </footer>
    </div>
  );
}
