import { timingSafeEqual } from "node:crypto";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";
export const maxDuration = 180;

function authorized(request: Request, secret: string | undefined) {
  if (!secret) return false;
  const expected = Buffer.from(`Bearer ${secret}`);
  const received = Buffer.from(request.headers.get("authorization") ?? "");
  return expected.length === received.length && timingSafeEqual(expected, received);
}

export async function GET(request: Request) {
  if (!authorized(request, process.env.CRON_SECRET)) {
    return new Response("Unauthorized", { status: 401 });
  }

  const backend = process.env.API_INTERNAL_ORIGIN;
  const origin = process.env.APP_ORIGIN;
  const gateway = process.env.API_GATEWAY_SECRET;
  if (!backend || !origin || !gateway || !backend.startsWith("https://")) {
    return Response.json({ ok: false }, { status: 503 });
  }

  try {
    // The Render service may need to wake up before accepting the job.
    const response = await fetch(new URL("/api/v1/internal/jobs/run", backend), {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "x-dsa-gateway": gateway,
        Origin: origin,
      },
      body: "{}",
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(150_000),
    });

    // The job queue accepts work asynchronously. Never return backend secrets
    // or private study data in the scheduler response.
    return Response.json(
      { ok: response.status === 202 },
      { status: response.status === 202 ? 200 : 502 },
    );
  } catch {
    return Response.json({ ok: false }, { status: 502 });
  }
}
