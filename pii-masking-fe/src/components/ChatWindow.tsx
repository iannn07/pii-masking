"use client"

import { useState, useRef, useEffect } from "react"
import MessageBubble from "./MessageBubble"
import PipelineLog, { type PipelineStep } from "./PipelineLog"

interface Message {
  id: string
  role: "user" | "assistant"
  content: string
  hasWarning?: boolean
  pipelineTrace?: PipelineStep[]
}

const PROMPT_CHIPS = [
  "Show me all customers with their contact details",
  "Which invoices are overdue?",
  "Show recent transactions with bank account numbers",
]

export default function ChatWindow() {
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState("")
  const [loading, setLoading] = useState(false)
  const bottomRef = useRef<HTMLDivElement>(null)
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" })
  }, [messages, loading])

  async function sendMessage(question?: string) {
    const q = (question ?? input).trim()
    if (!q || loading) return

    const userMsg: Message = {
      id: crypto.randomUUID(),
      role: "user",
      content: q,
    }
    setMessages((prev) => [...prev, userMsg])
    setInput("")
    setLoading(true)

    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: q }),
      })

      if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: "Unknown error" }))
        throw new Error(err.detail ?? `HTTP ${res.status}`)
      }

      const data = await res.json()
      const assistantMsg: Message = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: data.answer,
        hasWarning: !data.token_validation?.valid,
        pipelineTrace: data.pipeline_trace ?? [],
      }
      setMessages((prev) => [...prev, assistantMsg])
    } catch (err) {
      const errorMsg: Message = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: `Error: ${err instanceof Error ? err.message : "Something went wrong."}`,
      }
      setMessages((prev) => [...prev, errorMsg])
    } finally {
      setLoading(false)
    }
  }

  function handleKeyDown(e: React.KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault()
      sendMessage()
    }
  }

  const isEmpty = messages.length === 0

  return (
    <div className="flex flex-col h-full">
      {/* Message list */}
      <div className="flex-1 overflow-y-auto custom-scroll px-4 py-6">
        {isEmpty && (
          <div
            className="flex flex-col items-center justify-center h-full text-center gap-5"
            style={{ animation: "fade-slide-up 0.6s cubic-bezier(0.22, 1, 0.36, 1) both" }}
          >
            {/* Animated shield */}
            <div className="animate-shimmer-shield">
              <svg width="64" height="64" viewBox="0 0 64 64" fill="none">
                <path
                  d="M32 4L8 14v16C8 44.4 18.4 57.2 32 60c13.6-2.8 24-15.6 24-30V14L32 4z"
                  stroke="var(--accent-emerald)"
                  strokeWidth="2"
                  strokeLinejoin="round"
                  fill="rgba(0,229,116,0.08)"
                />
                <path
                  d="M22 32l7 7 13-13"
                  stroke="var(--accent-emerald)"
                  strokeWidth="2.5"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
            </div>

            <div>
              <p
                className="text-base font-semibold mb-1"
                style={{ color: "var(--text-primary)", fontFamily: "var(--font-ibm-mono)" }}
              >
                Secure ERP Query
              </p>
              <p
                className="text-xs leading-relaxed max-w-[260px]"
                style={{ color: "var(--text-secondary)" }}
              >
                PII is masked before reaching the AI and restored in your answer.
              </p>
            </div>

            {/* Prompt chips */}
            <div className="flex flex-col items-center gap-2 w-full max-w-sm mt-1">
              {PROMPT_CHIPS.map((chip, i) => (
                <button
                  key={chip}
                  onClick={() => sendMessage(chip)}
                  className="w-full text-left px-4 py-2.5 rounded-lg text-xs transition-all duration-200 cursor-pointer"
                  style={{
                    fontFamily: "var(--font-ibm-mono)",
                    color: "var(--text-secondary)",
                    background: "var(--bg-panel)",
                    border: "1px solid var(--border-subtle)",
                    animation: `fade-slide-up 0.5s cubic-bezier(0.22, 1, 0.36, 1) ${0.1 + i * 0.08}s both`,
                  }}
                  onMouseEnter={(e) => {
                    e.currentTarget.style.borderColor = "var(--border-accent)"
                    e.currentTarget.style.color = "var(--accent-emerald)"
                    e.currentTarget.style.background = "var(--accent-emerald-muted)"
                  }}
                  onMouseLeave={(e) => {
                    e.currentTarget.style.borderColor = "var(--border-subtle)"
                    e.currentTarget.style.color = "var(--text-secondary)"
                    e.currentTarget.style.background = "var(--bg-panel)"
                  }}
                >
                  &ldquo;{chip}&rdquo;
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((msg) => (
          <div key={msg.id}>
            <MessageBubble
              role={msg.role}
              content={msg.content}
              hasWarning={msg.hasWarning}
            />
            {msg.role === "assistant" && msg.pipelineTrace && msg.pipelineTrace.length > 0 && (
              <div className="px-8 mb-2">
                <PipelineLog trace={msg.pipelineTrace} />
              </div>
            )}
          </div>
        ))}

        {/* Loading indicator */}
        {loading && (
          <div className="flex justify-start mb-4">
            <div
              className="glass-panel rounded-2xl rounded-bl-sm px-5 py-3.5 flex items-center gap-1.5"
              style={{ borderLeft: "2px solid var(--border-accent)" }}
            >
              {[0, 1, 2].map((i) => (
                <span
                  key={i}
                  className="w-1.5 h-1.5 rounded-full"
                  style={{
                    background: "var(--accent-emerald)",
                    animation: `bounce-emerald 1.2s ease-in-out ${i * 0.15}s infinite`,
                  }}
                />
              ))}
            </div>
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      {/* Input area */}
      <div
        className="shrink-0 px-4 py-3 border-t"
        style={{
          background: "rgba(7, 11, 15, 0.7)",
          borderColor: "var(--border-subtle)",
          backdropFilter: "blur(12px)",
        }}
      >
        <div className="flex gap-2 items-end max-w-3xl mx-auto">
          <textarea
            ref={textareaRef}
            className="flex-1 resize-none rounded-xl px-4 py-2.5 text-sm leading-relaxed transition-all duration-200 focus:outline-none placeholder:text-[var(--text-muted)] min-h-[42px] max-h-[160px]"
            style={{
              fontFamily: "var(--font-dm-sans)",
              background: "var(--bg-input)",
              border: "1px solid var(--border-subtle)",
              color: "var(--text-primary)",
            }}
            rows={1}
            placeholder="Ask about ERP data… (Enter to send, Shift+Enter for newline)"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            onFocus={(e) => {
              e.currentTarget.style.borderColor = "var(--border-focus)"
              e.currentTarget.style.boxShadow = "var(--shadow-glow)"
            }}
            onBlur={(e) => {
              e.currentTarget.style.borderColor = "var(--border-subtle)"
              e.currentTarget.style.boxShadow = "none"
            }}
            disabled={loading}
          />
          <button
            onClick={() => sendMessage()}
            disabled={loading || !input.trim()}
            className="rounded-xl px-4 text-sm font-semibold transition-all duration-200 h-[42px] shrink-0 flex items-center gap-1.5"
            style={{
              fontFamily: "var(--font-ibm-mono)",
              background: loading || !input.trim() ? "var(--bg-input)" : "var(--accent-emerald)",
              color: loading || !input.trim() ? "var(--text-muted)" : "var(--text-on-emerald)",
              border: loading || !input.trim() ? "1px solid var(--border-subtle)" : "1px solid transparent",
              cursor: loading || !input.trim() ? "not-allowed" : "pointer",
              letterSpacing: "0.04em",
            }}
            onMouseEnter={(e) => {
              if (!loading && input.trim()) {
                e.currentTarget.style.background = "var(--accent-emerald-dark)"
              }
            }}
            onMouseLeave={(e) => {
              if (!loading && input.trim()) {
                e.currentTarget.style.background = "var(--accent-emerald)"
              }
            }}
          >
            Send
            <svg width="12" height="12" viewBox="0 0 12 12" fill="none">
              <path
                d="M1 6h10M7 2l4 4-4 4"
                stroke="currentColor"
                strokeWidth="1.5"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
          </button>
        </div>
      </div>
    </div>
  )
}
