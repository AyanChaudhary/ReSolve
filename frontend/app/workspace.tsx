"use client";
import { useEffect, useRef, useState, type FormEvent } from "react";
import type { components } from "@/api/generated/schema";
type Schema = components["schemas"];
const base = "/api/v1";
import Learning from "./learning";
import Study from "./study";
import { workspaceLinks, workspaceArea } from "./navigation";
const sections = ["Profile", "Preferences", "Privacy", "Exports", "Delete"];
const login = base + "/auth/login";

export default function Workspace({
  path: initialPath,
  localDemo = false,
}: {
  path: string;
  localDemo?: boolean;
}) {
  const [page, setPage] = useState({ path: initialPath, visit: 0 });
  const { path, visit } = page;
  useEffect(() => {
    function navigate() {
      setPage((previous) => ({
        path: location.pathname,
        visit: previous.visit + 1,
      }));
      setMessage("");
    }
    window.addEventListener("workspace-navigation", navigate);
    return () => window.removeEventListener("workspace-navigation", navigate);
  }, []);
  const [user, setUser] = useState<Schema["User"]>();
  const [prefs, setPrefs] = useState<Schema["Preferences"]>();
  const [exports, setExports] = useState<Schema["Export"][]>([]);
  const [message, setMessage] = useState("");
  const [ready, setReady] = useState(false);
  const [busy, setBusy] = useState(false);
  const [appearance, setAppearance] = useState("system");
  useEffect(() => {
    if ("serviceWorker" in navigator)
      navigator.serviceWorker.register("/sw.js").catch(() => {});
    const saved = localStorage.getItem("appearance") || "dark";
    document.documentElement.dataset.theme = saved;
    setAppearance(saved);
  }, []);
  const [receipt, setReceipt] = useState("");
  const [status, setStatus] = useState("");
  const token = useRef("");
  const controller = useRef(new AbortController());
  const channel = useRef<BroadcastChannel | null>(null);
  const requestKey = useRef("");
  const learning =
    /^\/(mastery|today|plan|progress|review)/.test(path) ||
    (path.startsWith("/library/") && path.endsWith("/history"));
  const setup = path.startsWith("/onboarding/");
  const section =
    path === "/settings" || path === "/" ? "profile" : path.split("/").at(-1);
  const receiptPage = path === "/deletion-status" || !!receipt;

  function reset() {
    controller.current.abort();
    token.current = "";
    setUser(undefined);
    setPrefs(undefined);
    setExports([]);
    setMessage("");
  }

  useEffect(() => {
    if (initialPath === "/deletion-status" || initialPath === "/auth-result") {
      setReady(true);
      return;
    }
    const ac = new AbortController();
    controller.current = ac;
    const options = { signal: ac.signal, cache: "no-store" as const };
    const bus = new BroadcastChannel("dsa-session");
    channel.current = bus;
    bus.onmessage = () => {
      reset();
      location.replace("/sign-in");
    };
    function hide() {
      document.body.hidden = true;
    }
    function show(e: PageTransitionEvent) {
      if (e.persisted) location.reload();
    }
    async function check() {
      if (document.hidden || !token.current || ac.signal.aborted) return;
      try {
        const res = await fetch(base + "/me", options);
        if (!res.ok || res.headers.get("x-csrf-token") !== token.current)
          throw Error();
      } catch {
        if (!ac.signal.aborted) {
          reset();
          location.reload();
        }
      }
    }
    window.addEventListener("pagehide", hide);
    window.addEventListener("pageshow", show);
    document.addEventListener("visibilitychange", check);
    const interval = window.setTimeout(
      () => {
        if (token.current) {
          reset();
          location.reload();
        }
      },
      24 * 60 * 60 * 1000,
    );
    async function load() {
      const res = await fetch(base + "/me", options);
      if (res.status === 401) return;
      if (!res.ok) throw Error();
      token.current = res.headers.get("x-csrf-token")!;
      const profile = await res.json();
      const pref = await fetch(base + "/preferences", options);
      if (!pref.ok) throw Error();
      const values = await pref.json();
      if (ac.signal.aborted) return;
      if (initialPath === "/") {
        location.replace("/today");
        return;
      }
      setPrefs(values);
      setUser(profile);
      if (initialPath === "/settings/exports") await refresh();
    }
    load()
      .catch(() => {
        if (!ac.signal.aborted)
          setMessage(
            "Could not load your account. Please reload to try again.",
          );
      })
      .finally(() => {
        if (!ac.signal.aborted) setReady(true);
      });
    return () => {
      clearTimeout(interval);
      ac.abort();
      bus.close();
      window.removeEventListener("pagehide", hide);
      window.removeEventListener("pageshow", show);
      document.removeEventListener("visibilitychange", check);
    };
  }, [initialPath]);

  async function refresh() {
    const res = await fetch(base + "/exports", {
      cache: "no-store",
      signal: controller.current.signal,
    });
    if (!res.ok) throw Error();
    setExports((await res.json()).items);
  }
  async function run(action: () => Promise<void>) {
    setBusy(true);
    setMessage("");
    try {
      await action();
    } catch {
      setMessage("Request interrupted. Check your connection and retry.");
    } finally {
      setBusy(false);
    }
  }
  async function change(route: string, body?: object, version?: number) {
    const headers: Record<string, string> = { "X-CSRF-Token": token.current };
    if (body) headers["Content-Type"] = "application/json";
    if (version) headers["If-Match"] = '"' + version + '"';
    if (route === "/account" || route === "/exports")
      headers["Idempotency-Key"] = requestKey.current ||= crypto.randomUUID();
    const result = await fetch(base + route, {
      method: version ? "PATCH" : route === "/account" ? "DELETE" : "POST",
      headers,
      body: JSON.stringify(body),
      signal: controller.current.signal,
      cache: "no-store",
    });
    if (result.status === 401) {
      reset();
      location.replace("/sign-in");
      return;
    }
    if (!result.ok) {
      setMessage(
        result.status === 412
          ? "Your settings changed in another tab. Reload before saving."
          : result.status === 403
            ? "Sign in again before continuing."
            : result.status === 422
              ? "Check the values and try again."
              : result.status === 429
                ? "Too many requests. Try again later."
                : "Request failed. Please retry.",
      );
      return;
    }
    requestKey.current = "";
    if (route === "/auth/logout" || route === "/account") {
      const data = route === "/account" ? await result.json() : null;
      channel.current?.postMessage("signed-out");
      reset();
      if (data) {
        history.replaceState(null, "", "/deletion-status");
        setReceipt(data.status_receipt);
        setStatus("accepted");
      } else location.replace("/sign-in");
      return;
    }
    if (route === "/exports") {
      await refresh();
      setMessage("Export requested. Refresh to check progress.");
      return;
    }
    const saved = await result.json();
    if (route === "/me") setUser(saved);
    else setPrefs(saved);
    if (setup) location.replace("/onboarding/history");
    else setMessage("Changes saved.");
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    void run(async () => {
      if (receiptPage) {
        const result = await fetch(base + "/account/deletion-status", {
          credentials: "omit",
          cache: "no-store",
          headers: {
            Authorization: "Bearer " + String(data.get("receipt")).trim(),
          },
        });
        setStatus(
          result.ok
            ? (await result.json()).status
            : "Receipt unavailable or expired",
        );
      } else if (section === "profile")
        await change(
          "/me",
          { display_name: String(data.get("name")).trim() || null },
          user?.version,
        );
      else if (section === "preferences")
        await change(
          "/preferences",
          {
            timezone: data.get("zone"),
            study_budget_seconds: Math.round(Number(data.get("minutes")) * 60),
            target_retention:
              Math.round(Number(data.get("target")) * 100) / 10000,
          },
          prefs?.version,
        );
      else if (section === "privacy")
        await change(
          "/preferences",
          { beta_metrics_enabled: data.has("metrics") },
          prefs?.version,
        );
      else if (section === "delete" && data.has("confirm"))
        await change("/account", { confirm: true });
    });
  }

  const welcome = (
    <>
      <small>Study workspace</small>
      <h1>Build a practice habit that lasts.</h1>
      <p>Keep your solved problems together and plan when to review them.</p>
      {localDemo && (
        <form
          onSubmit={async (e) => {
            e.preventDefault();
            const key = String(new FormData(e.currentTarget).get("key")).trim();
            setMessage("Opening private workspace…");
            try {
              const res = await fetch(base + "/auth/private", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ key }),
              });
              if (res.ok && res.redirected) {
                location.replace("/today");
                return;
              }
            } catch {}
            setMessage(
              "Could not unlock. Check your personal key and local server.",
            );
          }}
        >
          <label>
            Personal workspace key
            <input
              type="password"
              required
              name="key"
              autoComplete="current-password"
            />
          </label>
          <button>Open private workspace</button>
          <p>
            For your own history, use the key from .env.personal-key in the
            project folder.
          </p>
        </form>
      )}
      <a className={localDemo ? "" : "primary"} href={login}>
        {localDemo
          ? "Open local demo account →"
          : "Sign in or create an account →"}
      </a>
      <p>
        {localDemo
          ? "Use this test account with sample data on your Mac. No registration is needed."
          : "Use Auth0 to sign up, verify your email or recover access."}
      </p>
      <a href="/deletion-status">Check a deletion request</a>
    </>
  );
  const save = (
    <button disabled={busy}>
      {setup ? "Save and continue" : "Save changes"}
    </button>
  );
  const shell =
    ready &&
    !!user &&
    !!prefs &&
    !setup &&
    !receiptPage &&
    !path.startsWith("/review/");
  const area = workspaceArea(path);
  return (
    <main
      className={
        shell
          ? "app-shell"
          : path.startsWith("/review/") && user
            ? "focus-shell"
            : "auth-shell"
      }
    >
      <header>
        <a href="/">
          <svg aria-hidden="true" width="26" height="26" viewBox="0 0 26 26">
            <path
              d="M4 22v-7m9 7V10m9 12V4"
              stroke="var(--accent)"
              strokeWidth="5"
              strokeLinecap="round"
            />
          </svg>{" "}
          DSA Mastery
        </a>
        {shell && (
          <nav aria-label="Study workspace">
            {workspaceLinks.map(([url, label, icon]) => (
              <a
                key={url}
                href={url}
                aria-current={area === url ? "page" : undefined}
              >
                <span aria-hidden="true" className="nav-icon">
                  {icon}
                </span>
                {label}
              </a>
            ))}
          </nav>
        )}
        {user && (
          <button
            className="plain"
            disabled={busy}
            onClick={() => run(() => change("/auth/logout"))}
          >
            Sign out
          </button>
        )}
      </header>
      <div className="app-content">
        {!ready ? (
          <p role="status">Opening workspace…</p>
        ) : receiptPage ? (
          <form onSubmit={submit}>
            <h1>Deletion status</h1>
            <p>
              Keep this private receipt somewhere safe. It won’t be saved in
              your browser.
            </p>
            <label>
              Receipt
              <input
                name="receipt"
                required
                autoComplete="off"
                defaultValue={receipt}
              />
            </label>
            <button disabled={busy}>Check status</button>
            <p role="status">{status}</p>
          </form>
        ) : path === "/auth-result" ? (
          <>
            <h1>Sign-in interrupted</h1>
            <p>
              {localDemo
                ? "Your local demo account is ready. Try again to open your workspace."
                : "Check that your email is verified. If sign-in is unavailable, try again later."}
            </p>
            <a className="primary" href={login}>
              Try again
            </a>
          </>
        ) : !user || !prefs ? (
          welcome
        ) : (
          <>
            {learning && (
              <Learning key={visit} path={path} token={token.current} />
            )}
            {setup && (
              <small>
                Getting started · Step{" "}
                {section === "preferences" ? 1 : section === "history" ? 2 : 3}{" "}
                of 3
              </small>
            )}
            {section === "profile" && (
              <form onSubmit={submit}>
                <h1>Your profile</h1>
                <p>Manage the name displayed in your study workspace.</p>
                <p>{user.email}</p>
                <label>
                  Display name
                  <input
                    name="name"
                    maxLength={120}
                    defaultValue={user.display_name ?? ""}
                  />
                </label>
                {save}
                <a href="/onboarding/preferences">Review your study setup →</a>
              </form>
            )}
            {section === "preferences" && (
              <form onSubmit={submit}>
                <h1>Study preferences</h1>
                <p>
                  Choose your preferred study time, appearance and review
                  target.
                </p>
                {!setup && (
                  <label>
                    Appearance on this device
                    <select
                      value={appearance}
                      onChange={(e) => {
                        const theme = e.target.value;
                        setAppearance(theme);
                        document.documentElement.dataset.theme = theme;
                        localStorage.setItem("appearance", theme);
                      }}
                    >
                      <option value="system">System</option>
                      <option value="light">Light</option>
                      <option value="dark">Dark</option>
                    </select>
                  </label>
                )}
                <label>
                  Time zone
                  <input
                    name="zone"
                    required
                    list="zones"
                    defaultValue={
                      setup && prefs.version === 1
                        ? Intl.DateTimeFormat().resolvedOptions().timeZone
                        : prefs.timezone
                    }
                  />
                </label>
                <datalist id="zones">
                  {["UTC", ...Intl.supportedValuesOf("timeZone")].map((z) => (
                    <option key={z}>{z}</option>
                  ))}
                </datalist>
                <label>
                  Daily study time (minutes)
                  <input
                    type="number"
                    name="minutes"
                    min="1"
                    max="1440"
                    step="any"
                    required
                    defaultValue={prefs.study_budget_seconds / 60}
                  />
                </label>
                <label>
                  Desired recall (%)
                  <input
                    type="number"
                    name="target"
                    min="0.01"
                    max="99.99"
                    step="0.01"
                    required
                    defaultValue={Number(
                      (prefs.target_retention * 100).toFixed(2),
                    )}
                  />
                </label>
                <p>
                  90% is the default recall target. Higher targets usually mean
                  more frequent reviews. Changes apply at the next graded review
                  and leave current due dates intact.
                </p>
                {save}
                {setup && (
                  <a href="/onboarding/history">Keep current preferences</a>
                )}
              </form>
            )}
            {(/^\/(library|imports)(\/|$)/.test(path) ||
              path === "/settings/connections") &&
              !learning && (
                <Study
                  key={visit}
                  path={path}
                  token={token.current}
                  prefs={prefs}
                  onPreferencesChange={setPrefs}
                />
              )}
            {setup && section === "history" && (
              <>
                <h1>Bring your practice history</h1>
                <p>
                  Add one solve to start, or bring in earlier practice from
                  Codeforces, LeetCode or CodeChef.
                </p>
                <nav>
                  <a href="/library/new">Add a problem</a>
                  <a href="/imports/new">Import a file</a>
                  <a href="/settings/connections">Connect a profile</a>
                </nav>
                <a className="primary" href="/onboarding/first-review">
                  Continue without history
                </a>
              </>
            )}
            {section === "first-review" && (
              <>
                <h1>Your first review</h1>
                <p>
                  Once you record a solve, try it again from memory. Your first
                  graded review activates your study history. Choose a problem
                  and try Quick recall.
                </p>
                <a className="primary" href="/reviews">
                  Start a review
                </a>
              </>
            )}
            {section === "privacy" && (
              <form onSubmit={submit}>
                <h1>Privacy</h1>
                <label>
                  <input
                    type="checkbox"
                    name="metrics"
                    defaultChecked={prefs.beta_metrics_enabled}
                  />{" "}
                  Enable optional beta usage metrics
                </label>
                <p>
                  See your 28-day beta measures in the weekly report. They stay
                  on this Mac. You can opt out at any time.
                </p>
                {save}
                <a href="/settings/delete">Delete account</a>
              </form>
            )}
            {section === "exports" && (
              <>
                <h1>Export your data</h1>
                <p>
                  Download a private JSON snapshot. Files expire 24 hours after
                  preparation.
                </p>
                <button
                  disabled={busy}
                  onClick={() =>
                    run(() => change("/exports", { format: "json_v1" }))
                  }
                >
                  Request export
                </button>
                <button
                  className="plain"
                  disabled={busy}
                  onClick={() => run(refresh)}
                >
                  Refresh
                </button>
                {exports.map((item) => (
                  <p key={item.id}>
                    {item.id.slice(0, 8)} · {item.status}{" "}
                    {item.download_url && (
                      <a href={item.download_url}>Download JSON</a>
                    )}
                  </p>
                ))}
              </>
            )}
            {section === "delete" && (
              <form onSubmit={submit}>
                <h1>Delete account</h1>
                <p>
                  This signs you out everywhere and permanently removes your
                  data and login. Backups may retain data for up to 30 days.
                  Download your export first.
                </p>
                {localDemo && user.email === "private@local-demo.invalid" ? (
                  <p>
                    For a fresh session, sign out and unlock your private
                    workspace again within 10 minutes of deleting it.
                  </p>
                ) : (
                  <a href={login + "?return_to=/settings/delete"}>
                    Sign in again within 10 minutes of deletion
                  </a>
                )}
                <label>
                  <input type="checkbox" required name="confirm" /> I understand
                  this cannot be undone.
                </label>
                <button className="danger" disabled={busy}>
                  Permanently delete my account
                </button>
              </form>
            )}
            {setup && <a href="/settings/profile">Set up later</a>}
          </>
        )}
        <div role="status">{message}</div>
      </div>
    </main>
  );
}
