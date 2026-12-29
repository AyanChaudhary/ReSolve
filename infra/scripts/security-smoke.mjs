import assert from "node:assert/strict";
import { request } from "node:http";

function visit(path, options = {}) {
  return new Promise((resolve, reject) => {
    const req = request(
      "http://127.0.0.1:10000" + path,
      {
        method: options.method || "GET",
        headers: { host: "localhost:3000", ...options.headers },
      },
      (res) => {
        let text = "";
        res.on("data", (data) => (text += data));
        res.on("end", () =>
          resolve({ status: res.statusCode, headers: res.headers, text }),
        );
      },
    );
    req.on("error", reject);
    req.end();
  });
}
for (const path of [
  "/",
  "/settings/profile",
  "/settings/delete",
  "/onboarding/preferences",
  "/deletion-status",
  "/today",
  "/mastery/practice",
  "/plan",
  "/reviews",
  "/progress",
  "/reviews/upcoming",
  "/reviews/history",
  "/library",
  "/library/new",
  "/imports",
  "/imports/new",
  "/settings/connections",
  "/library/11111111-1111-4111-8111-111111111111/approaches",
]) {
  const page = await visit(path);
  const visible = ["/","/today","/reviews","/settings/connections","/deletion-status","/mastery/practice"].includes(path);
  assert.equal(page.status, visible ? 200 : 307);
  if (!visible) assert.equal(page.headers.location, "/today");
  assert.match(page.headers["cache-control"], /no-store/);
  assert.match(
    page.headers["content-security-policy"],
    /frame-ancestors 'none'/,
  );
  assert.doesNotMatch(page.text, /same@example.org|dsa_session|status_receipt/);
}
for (const route of [
  "plans/today",
  "dashboard",
  "progress/reviews",
  "reviews/due",
  "reviews/history",
  "reviews/upcoming",
  "problems",
  "profiles",
  "imports",
  "platforms",
  "jobs/11111111-1111-4111-8111-111111111111",
]) {
  assert.equal((await visit("/api/v1/" + route)).status, 401);
}
const me = await visit("/api/v1/me");
assert.equal(me.status, 401);
assert.match(me.headers["cache-control"], /no-store/);
assert.equal(JSON.parse(me.text).code, "SESSION_REQUIRED");
const login = await visit("/api/v1/auth/login");
assert.equal(login.status, 302);
assert.equal(new URL(login.headers.location).origin, "https://test.invalid");
assert.match(login.headers["set-cookie"][0], /HttpOnly.*SameSite=lax.*Secure/i);
assert.equal(
  (
    await visit("/api/v1/auth/logout", {
      method: "POST",
      headers: { origin: "https://foreign.invalid" },
    })
  ).status,
  403,
);
assert.equal(
  (await visit("/api/v1/auth/login", { headers: { host: "foreign.invalid" } }))
    .status,
  403,
);
console.log("SSR, gateway, session, origin and cookie checks passed");
const callback = await visit("/api/v1/auth/callback?error=access_denied");
assert.equal(callback.status, 400);
assert.match(callback.headers["set-cookie"][0], /Max-Age=0/);
const htmlError = await visit("/api/v1/auth/callback?error=access_denied", {
  headers: { accept: "text/html" },
});
assert.equal(htmlError.status, 303);
assert.match(htmlError.headers.location, /\/auth-result$/);
