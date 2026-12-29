export async function isReady(): Promise<boolean> {
  const origin = process.env.API_INTERNAL_ORIGIN;
  if (!origin) return false;
  try {
    const url = new URL(origin);
    if (url.origin !== origin || !["http:", "https:"].includes(url.protocol)) return false;
    const response = await fetch(new URL("/health/ready", url), {
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(4000),
    });
    return response.status === 200 && (await response.json()).status === "ok";
  } catch {
    return false;
  }
}

export function health(available: boolean) {
  return Response.json(
    { status: available ? "ok" : "unavailable" },
    { status: available ? 200 : 503, headers: { "Cache-Control": "no-store" } },
  );
}
