interface MessageBubbleProps {
  role: "user" | "assistant"
  content: string
  hasWarning?: boolean
}

export default function MessageBubble({ role, content, hasWarning }: MessageBubbleProps) {
  const isUser = role === "user"

  return (
    <div
      className="flex mb-4"
      style={{
        justifyContent: isUser ? "flex-end" : "flex-start",
        animation: "fade-slide-up 0.35s cubic-bezier(0.22, 1, 0.36, 1) both",
      }}
    >
      {/* Assistant avatar pip */}
      {!isUser && (
        <div
          className="w-6 h-6 rounded-full shrink-0 mt-1 mr-2.5 flex items-center justify-center"
          style={{
            background: "var(--accent-emerald-muted)",
            border: "1px solid var(--border-accent)",
          }}
        >
          <svg width="10" height="10" viewBox="0 0 16 16" fill="none">
            <path
              d="M8 1L2 3.5v4C2 11.1 4.6 14.1 8 15c3.4-.9 6-3.9 6-7.5v-4L8 1z"
              stroke="var(--accent-emerald)"
              strokeWidth="1.5"
              strokeLinejoin="round"
              fill="rgba(0,229,116,0.15)"
            />
          </svg>
        </div>
      )}

      <div style={{ maxWidth: "78%" }}>
        {/* Role label */}
        <p
          className="text-xs mb-1.5"
          style={{
            fontFamily: "var(--font-ibm-mono)",
            color: "var(--text-muted)",
            letterSpacing: "0.08em",
            textAlign: isUser ? "right" : "left",
          }}
        >
          {isUser ? "YOU" : "ASSISTANT"}
        </p>

        {/* Bubble */}
        <div
          className="rounded-2xl px-4 py-3 text-sm leading-relaxed whitespace-pre-wrap break-words"
          style={
            isUser
              ? {
                  background: "var(--accent-emerald)",
                  color: "var(--text-on-emerald)",
                  borderRadius: "18px 18px 4px 18px",
                  fontFamily: "var(--font-dm-sans)",
                  fontWeight: 500,
                }
              : {
                  background: "var(--bg-panel)",
                  border: "1px solid var(--border-subtle)",
                  borderLeft: "2px solid var(--accent-emerald)",
                  color: "var(--text-primary)",
                  borderRadius: "4px 18px 18px 18px",
                  fontFamily: "var(--font-dm-sans)",
                  boxShadow: "var(--shadow-panel)",
                }
          }
        >
          {content}

          {hasWarning && (
            <div
              className="mt-3 pt-2.5 flex items-start gap-2 text-xs rounded-lg px-3 py-2"
              style={{
                background: "rgba(245, 158, 11, 0.08)",
                border: "1px solid rgba(245, 158, 11, 0.25)",
                color: "#fbbf24",
                fontFamily: "var(--font-ibm-mono)",
              }}
            >
              <svg width="12" height="12" viewBox="0 0 12 12" fill="none" className="shrink-0 mt-0.5">
                <path
                  d="M6 1L1 10h10L6 1zM6 5v2.5M6 8.5v.5"
                  stroke="#fbbf24"
                  strokeWidth="1.2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
              <span>Some PII tokens may not have been fully restored.</span>
            </div>
          )}
        </div>
      </div>

      {/* User avatar pip */}
      {isUser && (
        <div
          className="w-6 h-6 rounded-full shrink-0 mt-1 ml-2.5 flex items-center justify-center text-xs font-bold"
          style={{
            background: "var(--accent-emerald-dark)",
            color: "var(--text-on-emerald)",
            fontFamily: "var(--font-ibm-mono)",
          }}
        >
          U
        </div>
      )}
    </div>
  )
}
