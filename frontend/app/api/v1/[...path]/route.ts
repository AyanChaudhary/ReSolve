import { Readable } from "node:stream";
import { request as http } from "node:http";
import { request as https } from "node:https";
import type { NextRequest } from "next/server";

export const dynamic = "force-dynamic";
const routes =
  /^\/(?:intelligence|mastery\/(?:summary|calendar|goal|map|practice|start|finish|help|skip|mistake|resolve|withdraw|dismiss|schedule)|auth\/(?:private|login|callback|logout)|reviews\/(?:due|history|upcoming)|review-sessions(?:\/[a-f0-9-]{36}(?:\/(?:complete|skip|assistance))?)?|plans(?:\/(?:today|\d{4}-\d\d-\d\d(?:\/(?:regenerate|overflow))?))?|progress\/(?:activity|reviews)|dashboard|platforms|profiles(?:\/[a-f0-9-]{36}(?:\/refresh)?)?|imports(?:\/preview|\/[a-f0-9-]{36}(?:\/rows)?)?|jobs\/[a-f0-9-]{36}(?:\/(?:retry|cancel))?|problems(?:\/[a-f0-9-]{36}(?:\/(?:submissions|sources|reconciliation|approaches(?:\/[a-f0-9-]{36})?))?)?|me|preferences|exports(?:\/[a-f0-9-]{36}(?:\/download)?)?|account(?:\/deletion-status)?)$/i;

function error(status: number) {
  return Response.json(
    {
      type: "urn:dsa:error:gateway",
      title: "Request unavailable",
      status,
      code: "GATEWAY",
      request_id: crypto.randomUUID(),
    },
    {
      status,
      headers: {
        "Cache-Control": "no-store",
        "Content-Type": "application/problem+json",
      },
    },
  );
}

async function forward(req: NextRequest) {
  const origin = new URL(process.env.APP_ORIGIN!);
  const target = new URL(process.env.API_INTERNAL_ORIGIN!);
  const path = req.nextUrl.pathname.slice("/api/v1".length);
  if (req.headers.get("host") !== origin.host) return error(403);
  if (!routes.test(path)) return error(404);
  if (req.method !== "GET" && req.headers.get("origin") !== origin.origin)
    return error(403);
  const headers = new Headers({
    host: process.env.APP_ENV === "personal" ? target.host : origin.host,
  });
  if (process.env.APP_ENV !== "local") {
    const secret = process.env.API_GATEWAY_SECRET;
    if (!secret || secret.length < 32 || target.protocol !== "https:")
      return error(503);
    headers.set("x-dsa-gateway", secret);
  }
  for (const key of [
    "origin",
    "content-type",
    "if-match",
    "idempotency-key",
    "x-csrf-token",
  ]) {
    const value = req.headers.get(key);
    if (value) headers.set(key, value);
  }
  if (path === "/account/deletion-status") {
    headers.set("authorization", req.headers.get("authorization") ?? "");
  } else {
    if (req.headers.has("authorization")) return error(401);
    headers.set(
      "cookie",
      req.cookies
        .getAll()
        .filter((c) =>
          ["dsa_session", "dsa_recent", "dsa_oidc"].includes(c.name),
        )
        .map((c) => c.name + "=" + encodeURIComponent(c.value))
        .join("; "),
    );
  }
  // Enable only behind an ingress that overwrites client-supplied forwarding headers.
  const peer = req.headers.get("x-forwarded-for")?.split(",").at(-1)?.trim();
  if (
    process.env.TRUST_INGRESS_CLIENT_IP === "true" &&
    peer &&
    /^[a-fA-F0-9:.]{1,45}$/.test(peer)
  )
    headers.set("x-dsa-client", peer);
  const chunks: Uint8Array[] = [];
  let size = 0;
  if (req.body) {
    const reader = req.body.getReader();
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      size += value.length;
      if (
        size >
        (path === "/imports/preview"
          ? 10551296
          : path.startsWith("/problems")
            ? 1048576
            : 16384)
      ) {
        await reader.cancel();
        return error(
          path === "/imports/preview" || path.startsWith("/problems")
            ? 413
            : 400,
        );
      }
      chunks.push(value);
    }
  }
  target.pathname = "/api/v1" + path;
  target.search = req.nextUrl.search;
  return new Promise<Response>((resolve, reject) => {
    const send = target.protocol === "https:" ? https : http;
    const outgoing = send(
      target,
      {
        // The HTTP Host is public. Verify TLS against the private origin.
        ...(target.protocol === "https:"
          ? { servername: target.hostname }
          : {}),
        method: req.method,
        headers: Object.fromEntries(headers),
        signal: req.signal,
      },
      (incoming) => {
        const status = incoming.statusCode ?? 503;
        const out = new Headers({
          "Cache-Control": "no-store",
          "Referrer-Policy": "no-referrer",
          "X-Content-Type-Options": "nosniff",
        });
        for (const key of [
          "content-type",
          "content-disposition",
          "location",
          "etag",
          "x-csrf-token",
          "x-request-id",
          "retry-after",
          "clear-site-data",
          "content-security-policy",
        ]) {
          const value = incoming.headers[key];
          if (typeof value === "string") out.set(key, value);
        }
        for (const value of incoming.headers["set-cookie"] ?? [])
          out.append("set-cookie", value);
        if (
          (path === "/auth/callback" || path === "/auth/login") &&
          status >= 400 &&
          req.headers.get("accept")?.includes("text/html")
        ) {
          incoming.resume();
          out.set("location", "/auth-result");
          resolve(new Response(null, { status: 303, headers: out }));
          return;
        }
        if (status === 204) incoming.resume();
        const stream = Readable.toWeb(incoming) as ReadableStream<Uint8Array>;
        resolve(
          new Response(status === 204 ? null : stream, {
            status,
            headers: out,
          }),
        );
      },
    );
    outgoing.on("error", reject);
    outgoing.setTimeout(path === "/intelligence" ? 65000 : 15000, () => outgoing.destroy());
    outgoing.end(Buffer.concat(chunks));
  }).catch(() => error(503));
}
export { forward as GET, forward as POST, forward as DELETE, forward as PATCH };
