"use client"

import { useState } from "react"

export interface PipelineStep {
  step: string
  label: string
  status: "ok" | "warn" | "error"
  detail: string
  data?: string | null
}

interface PipelineLogProps {
  trace: PipelineStep[]
}

const STATUS_CONFIG = {
  ok: {
    color: "var(--accent-emerald)",
    bg: "rgba(0,229,116,0.08)",
    border: "rgba(0,229,116,0.2)",
    icon: (
      <svg width="10" height="10" viewBox="0 0 10 10" fill="none">
        <path d="M2 5l2.5 2.5L8 3" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    ),
  },
  warn: {
    color: "#fbbf24",
    bg: "rgba(251,191,36,0.08)",
    border: "rgba(251,191,36,0.2)",
    icon: (
      <svg width="10" height="10" viewBox="0 0 10 10" fill="none">
        <path d="M5 3v2.5M5 7v.5" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" />
        <path d="M1 8.5L5 1.5l4 7H1z" stroke="currentColor" strokeWidth="1.2" strokeLinejoin="round" />
      </svg>
    ),
  },
  error: {
    color: "#f87171",
    bg: "rgba(248,113,113,0.08)",
    border: "rgba(248,113,113,0.2)",
    icon: (
      <svg width="10" height="10" viewBox="0 0 10 10" fill="none">
        <path d="M2.5 2.5l5 5M7.5 2.5l-5 5" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" />
      </svg>
    ),
  },
}

const STEP_PREFIXES: Record<string, string> = {
  TEXT2SQL: "sql",
  DB_QUERY: "db ",
  MASKING: "pii",
  PRE_VALIDATE: "chk",
  SYNTHESIS: "llm",
  POST_VALIDATE: "chk",
  DEMASK: "rst",
}

export default function PipelineLog({ trace }: PipelineLogProps) {
  const [open, setOpen] = useState(false)
  const [expandedStep, setExpandedStep] = useState<string | null>(null)

  const hasWarn = trace.some((s) => s.status === "warn" || s.status === "error")

  return (
    <div
      className="mt-2 rounded-lg overflow-hidden"
      style={{
        background: "rgba(7, 11, 15, 0.8)",
        border: "1px solid var(--border-subtle)",
        fontFamily: "var(--font-ibm-mono)",
        animation: "fade-slide-up 0.3s cubic-bezier(0.22,1,0.36,1) 0.15s both",
      }}
    >
      {/* Header toggle */}
      <button
        onClick={() => setOpen((v) => !v)}
        className="w-full flex items-center justify-between px-3 py-2 text-left transition-colors duration-150"
        style={{
          color: hasWarn ? "#fbbf24" : "var(--text-secondary)",
          borderBottom: open ? "1px solid var(--border-subtle)" : "none",
        }}
        onMouseEnter={(e) => (e.currentTarget.style.background = "rgba(255,255,255,0.03)")}
        onMouseLeave={(e) => (e.currentTarget.style.background = "transparent")}
      >
        <span className="flex items-center gap-2 text-xs">
          <span style={{ color: hasWarn ? "#fbbf24" : "var(--accent-emerald)", fontSize: 10 }}>
            {open ? "▼" : "▶"}
          </span>
          <span style={{ color: "var(--text-muted)", letterSpacing: "0.08em" }}>PIPELINE TRACE</span>
          <span
            className="px-1.5 py-0.5 rounded text-xs"
            style={{
              background: hasWarn ? "rgba(251,191,36,0.1)" : "var(--accent-emerald-muted)",
              color: hasWarn ? "#fbbf24" : "var(--accent-emerald)",
              border: `1px solid ${hasWarn ? "rgba(251,191,36,0.2)" : "var(--border-accent)"}`,
              fontSize: 9,
              letterSpacing: "0.1em",
            }}
          >
            {trace.length} STEPS
          </span>
        </span>
        <span style={{ fontSize: 9, color: "var(--text-muted)", letterSpacing: "0.06em" }}>
          {open ? "collapse" : "expand"}
        </span>
      </button>

      {/* Steps */}
      {open && (
        <div className="divide-y" style={{ borderColor: "var(--border-subtle)" }}>
          {trace.map((step, i) => {
            const cfg = STATUS_CONFIG[step.status]
            const prefix = STEP_PREFIXES[step.step] ?? "···"
            const isExpanded = expandedStep === `${i}`
            const hasData = !!step.data

            return (
              <div key={i}>
                <div
                  className="flex items-start gap-2.5 px-3 py-2 transition-colors duration-100"
                  style={{ cursor: hasData ? "pointer" : "default" }}
                  onClick={() => hasData && setExpandedStep(isExpanded ? null : `${i}`)}
                  onMouseEnter={(e) => {
                    if (hasData) e.currentTarget.style.background = "rgba(255,255,255,0.025)"
                  }}
                  onMouseLeave={(e) => (e.currentTarget.style.background = "transparent")}
                >
                  {/* Step index */}
                  <span className="text-xs shrink-0 w-4 text-right" style={{ color: "var(--text-muted)", marginTop: 1 }}>
                    {String(i + 1).padStart(2, "0")}
                  </span>

                  {/* Prefix tag */}
                  <span
                    className="text-xs shrink-0 px-1 rounded"
                    style={{
                      color: cfg.color,
                      background: cfg.bg,
                      border: `1px solid ${cfg.border}`,
                      fontSize: 9,
                      letterSpacing: "0.1em",
                      marginTop: 1,
                    }}
                  >
                    {prefix}
                  </span>

                  {/* Status icon */}
                  <span className="shrink-0 mt-0.5" style={{ color: cfg.color }}>
                    {cfg.icon}
                  </span>

                  {/* Detail */}
                  <div className="flex-1 min-w-0">
                    <div className="flex items-baseline gap-2">
                      <span className="text-xs font-medium" style={{ color: "var(--text-primary)" }}>
                        {step.label}
                      </span>
                    </div>
                    <p className="text-xs mt-0.5 leading-relaxed" style={{ color: "var(--text-secondary)", fontSize: 10 }}>
                      {step.detail}
                    </p>
                  </div>

                  {/* Expand indicator */}
                  {hasData && (
                    <span className="text-xs shrink-0" style={{ color: "var(--text-muted)", fontSize: 9 }}>
                      {isExpanded ? "▲" : "▼"}
                    </span>
                  )}
                </div>

                {/* Expanded data panel */}
                {isExpanded && step.data && (
                  <div
                    className="px-3 pb-3"
                    style={{ borderTop: "1px solid var(--border-subtle)" }}
                  >
                    <pre
                      className="text-xs leading-relaxed overflow-x-auto custom-scroll mt-2 p-2.5 rounded"
                      style={{
                        color: "var(--accent-emerald)",
                        background: "rgba(0,229,116,0.04)",
                        border: "1px solid rgba(0,229,116,0.12)",
                        fontSize: 10,
                        whiteSpace: "pre-wrap",
                        wordBreak: "break-word",
                        maxHeight: "240px",
                        overflowY: "auto",
                      }}
                    >
                      {step.data}
                    </pre>
                  </div>
                )}
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
