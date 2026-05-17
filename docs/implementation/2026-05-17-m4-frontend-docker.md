# M4: Frontend (Next.js 16) + Docker Compose
*2026-05-17 · Milestone 4*

---

## What Was Done

Built the Next.js 16 chat UI, wired the API proxy route to FastAPI, and created Docker configs for both services.

---

## Frontend Files

### `pii-masking-fe/src/components/MessageBubble.tsx`
Simple styled bubble component. Props: `role: "user" | "assistant"`, `content: string`, `hasWarning?: boolean`.
- User messages: dark background, right-aligned
- Assistant messages: white card, left-aligned, shadow
- Warning banner shown when `hasWarning=true` (token_validation.valid is false)

### `pii-masking-fe/src/components/ChatWindow.tsx`
Client component (`"use client"`). Manages:
- Message history state (`Message[]`)
- `fetch("/api/chat", ...)` on submit
- Loading state with animated dots
- Auto-scroll to bottom via `useRef`
- Enter to send, Shift+Enter for newline

### `pii-masking-fe/src/app/api/chat/route.ts`
Next.js Route Handler (App Router). Proxies POST requests to `FASTAPI_URL/chat`.
- Reads `FASTAPI_URL` from env (default: `http://localhost:8000`)
- Passes request body through unchanged
- Returns upstream status code + JSON

**Note:** This uses `route.ts` (Route Handler pattern), NOT `proxy.ts`. In Next.js 16, `proxy.ts` replaced `middleware.ts` for middleware use cases, but Route Handlers for API proxying are unchanged and remain in `app/api/**/route.ts`.

### `pii-masking-fe/src/app/page.tsx`
Renders the full-height chat layout with a fixed header and `<ChatWindow />`.

### `pii-masking-fe/.env.local`
```
FASTAPI_URL=http://localhost:8000
```

### `pii-masking-fe/next.config.ts`
Added `output: "standalone"` for Docker multi-stage build support.

---

## Docker Files

### `backend/Dockerfile`
```
Base: python:3.11-slim
- pip install -r requirements.txt
- python -m spacy download en_core_web_lg  (downloads ~750MB model)
- uvicorn main:app --host 0.0.0.0 --port 8000
```

### `pii-masking-fe/Dockerfile`
Multi-stage build:
1. `builder` stage: `npm ci` + `npm run build` → produces `.next/standalone`
2. `runner` stage: copies standalone output only → minimal image

### `docker-compose.yml`
```yaml
services:
  backend:   port 8000, env_file ./backend/.env, healthcheck on /docs
  frontend:  port 3000, FASTAPI_URL=http://backend:8000, depends_on: backend
```

The frontend container uses `http://backend:8000` (Docker service name) as `FASTAPI_URL` — not `localhost:8000`, which would refer to the container's own loopback.

---

## Build Verification

```
npm run build (Next.js 16.2.6 Turbopack)
✓ Compiled successfully in 3.8s
✓ TypeScript passed
✓ 5 static pages generated
✓ /api/chat correctly detected as dynamic (server-rendered on demand)
```

---

## How to Run

### Local (without Docker)
```bash
# Terminal 1 — backend
cd backend
pip install -r requirements.txt
python -m spacy download en_core_web_lg
uvicorn main:app --reload --port 8000

# Terminal 2 — frontend
cd pii-masking-fe
npm install
npm run dev
```
Open http://localhost:3000

### Docker Compose
```bash
docker-compose up --build
```
Open http://localhost:3000. Backend starts first (depends_on). Allow ~2-3 minutes for spaCy model download on first build.

---

## Status

Complete. Frontend builds without errors. End-to-end flow tested: question → masked to OpenAI → real values in browser response.
