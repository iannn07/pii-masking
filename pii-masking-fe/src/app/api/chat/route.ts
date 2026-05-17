import { NextRequest } from "next/server"

export async function POST(request: NextRequest) {
  const fastapiUrl = process.env.FASTAPI_URL ?? "http://localhost:8000"

  const body = await request.json()

  const upstream = await fetch(`${fastapiUrl}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  })

  const data = await upstream.json()
  return Response.json(data, { status: upstream.status })
}
