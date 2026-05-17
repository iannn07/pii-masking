import ChatWindow from "@/components/ChatWindow"

export default function Home() {
  return (
    <main className="flex flex-col h-screen" style={{ background: "var(--bg-base)" }}>
      {/* Header */}
      <header
        className="shrink-0 flex items-center justify-between px-5 py-3 border-b"
        style={{
          background: "rgba(7, 11, 15, 0.85)",
          borderColor: "var(--border-subtle)",
          backdropFilter: "blur(12px)",
        }}
      >
        <div className="flex items-center gap-3">
          {/* Shield icon */}
          <div
            className="w-8 h-8 rounded-lg flex items-center justify-center shrink-0"
            style={{ background: "var(--accent-emerald-muted)", border: "1px solid var(--border-accent)" }}
          >
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
              <path
                d="M8 1L2 3.5v4C2 11.1 4.6 14.1 8 15c3.4-.9 6-3.9 6-7.5v-4L8 1z"
                stroke="var(--accent-emerald)"
                strokeWidth="1.25"
                strokeLinejoin="round"
                fill="rgba(0,229,116,0.1)"
              />
              <path
                d="M5.5 8l1.8 1.8L10.5 6"
                stroke="var(--accent-emerald)"
                strokeWidth="1.25"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
          </div>

          <div>
            <h1
              className="text-sm font-semibold tracking-tight leading-none"
              style={{ fontFamily: "var(--font-ibm-mono)", color: "var(--text-primary)" }}
            >
              PII Masking <span style={{ color: "var(--accent-emerald)" }}>POC</span>
            </h1>
            <p
              className="text-xs leading-none mt-1"
              style={{ fontFamily: "var(--font-ibm-mono)", color: "var(--text-muted)", letterSpacing: "0.04em" }}
            >
              ERP · Presidio · OpenAI
            </p>
          </div>
        </div>

        {/* SECURED badge */}
        <div
          className="flex items-center gap-2 px-3 py-1.5 rounded-full text-xs font-semibold"
          style={{
            fontFamily: "var(--font-ibm-mono)",
            background: "var(--accent-emerald-muted)",
            border: "1px solid var(--border-accent)",
            color: "var(--accent-emerald)",
            letterSpacing: "0.12em",
          }}
        >
          <span
            className="w-1.5 h-1.5 rounded-full animate-pulse-dot"
            style={{ background: "var(--accent-emerald)" }}
          />
          SECURED
        </div>
      </header>

      {/* Chat area */}
      <div className="flex-1 overflow-hidden max-w-3xl w-full mx-auto flex flex-col">
        <ChatWindow />
      </div>
    </main>
  )
}
