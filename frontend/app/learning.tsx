"use client";
import { useState, useEffect, useRef } from "react";
import type { components } from "@/api/generated/schema";
type S = components["schemas"];
type Mode = S["ReviewStart"]["mode"];
const modes = ["quick", "deep", "full"] as const;
const minutes = (n: number) => Math.round(n / 6) / 10 + " min";
const pct = (n: number | null) =>
  n === null ? "No observations" : Math.round(n * 100) + "%";
const stamp = (d: string) => new Date(d).toLocaleString();
import { Coverage } from "./review-settings";
import { HiddenValue } from "./hidden-value";
import { replacePage } from "./single-history";
import Mastery from "./mastery";
import { ActivityChart, ActivityHeatmap, TopicBars } from "./activity-chart";
const grades = {
  again: "I couldn’t reconstruct the idea.",
  hard: "I got there with effort or help.",
  good: "I recalled it independently.",
  easy: "I recalled it immediately.",
};
function ReviewStats({ reason }: { reason: string }) {
  // The explanation also contains the raw topic and rating. Only render known statistics.
  const stats = reason
    .split(" · ")
    .filter((part) =>
      /^(retries on \d+ of \d+ solves|your median [\d.]+|\d+ failed before first acceptance|Priority [\d.]+ \+ [\d.]+ for time waiting)$/.test(
        part,
      ),
    )
    .map((part) => (part.startsWith("retries on") ? "Topic " + part : part));
  return stats.length ? <p>{stats.join(" · ")}</p> : null;
}

function Metric({ name, value }: { name: string; value: string | number }) {
  return (
    <div className="metric">
      <small>{name}</small>
      <strong>{value}</strong>
    </div>
  );
}
export default function Learning({
  path,
  token,
}: {
  path: string;
  token: string;
}) {
  const [, area, id, part] = path.split("/");
  const [dash, setDash] = useState<S["Dashboard"]>(),
    [plan, setPlan] = useState<S["Plan"]>(),
    [session, setSession] = useState<S["ReviewSession"]>(),
    [queue, setQueue] = useState<S["DueProblemPage"]>(),
    [history, setHistory] = useState<S["ReviewEventPage"]>(),
    [future, setFuture] = useState<S["Upcoming"]>(),
    [stats, setStats] = useState<S["RecallSummary"]>(),
    [notes, setNotes] = useState<S["Approach"][]>();
  const [activityView, setActivityView] = useState<"initial" | "week" | "year">(
    "initial",
  );
  const yearly = activityView === "year";
  const [mix, setMix] = useState<S["LearningSummary"]>();
  const [names, setNames] = useState<Record<string, string>>({});
  const [loaded, setLoaded] = useState(false);
  const [busy, setBusy] = useState(true),
    [error, setError] = useState(""),
    [offline, setOffline] = useState(false),
    [paused, setPaused] = useState(false);
  const retry = useRef<(() => Promise<void>) | null>(null),
    keys = useRef(new Map<string, string>()),
    elapsed = useRef(0);
  const sessionPath = "/review-sessions/" + id;
  const planPath = "/plans/" + plan?.local_date;
  async function api<T>(
    url: string,
    body?: object,
    version?: number,
    method = "POST",
  ): Promise<T> {
    const headers: Record<string, string> = {};
    const signature = url + JSON.stringify(body) + version;
    if (body) {
      if (!keys.current.has(signature))
        keys.current.set(signature, crypto.randomUUID());
      headers["Content-Type"] = "application/json";
      headers["X-CSRF-Token"] = token;
      headers["Idempotency-Key"] = keys.current.get(signature)!;
      if (version) headers["If-Match"] = '"' + version + '"';
    }
    const res = await fetch("/api/v1" + url, {
      method: body ? method : "GET",
      cache: "no-store",
      headers,
      body: JSON.stringify(body),
    });
    if (res.status === 401) {
      location.replace("/sign-in");
      throw Error("Sign in again.");
    }
    if (!res.ok) {
      const problem = await res.json().catch(() => ({}));
      throw Error(
        res.status === 412
          ? "Your settings changed. Reload before editing."
          : problem.code?.replaceAll("_", " ").toLowerCase() ||
              "Request unavailable",
      );
    }
    const result = await res.json();
    keys.current.delete(signature);
    return result;
  }
  async function run(work: () => Promise<void>) {
    setBusy(true);
    setError("");
    retry.current = null;
    try {
      await work();
    } catch (e) {
      retry.current = work;
      setError(
        e instanceof TypeError
          ? "Connection interrupted. Check the saved result or retry."
          : (e as Error).message,
      );
    } finally {
      setLoaded(true);
      setBusy(false);
    }
  }
  function start(
    problem_id: string,
    mode?: Mode,
    plan_item_id?: string,
    backlog_slot?: S["ReviewStart"]["backlog_slot"],
  ) {
    run(async () => {
      const s = await api<S["ReviewSession"]>("/review-sessions", {
        problem_id,
        mode,
        plan_item_id,
        backlog_slot,
      });
      replacePage("/review/" + s.id);
    });
  }
  async function loadPlan(pl: S["Plan"]) {
    setPlan(pl);
    if (!id) setMix(await api<S["LearningSummary"]>("/mastery/summary"));
    const missing = pl.items.filter((i) => !names[i.problem_id]);
    if (!missing.length) return;
    const titles: Record<string, string> = {};
    let cursor: string | null = null;
    do {
      const page: S["ProblemSummaryPage"] = await api(
        "/problems?limit=100" +
          (cursor ? "&cursor=" + encodeURIComponent(cursor) : ""),
      );
      for (const x of page.items)
        titles[x.id] = x.title.value || x.external_id || x.platform;
      cursor = page.next_cursor;
    } while (cursor && missing.some((i) => !titles[i.problem_id]));
    setNames(titles);
  }
  useEffect(() => {
    const update = () => setOffline(!navigator.onLine);
    update();
    window.addEventListener("online", update);
    window.addEventListener("offline", update);
    run(async () => {
      if (area === "mastery") return;
      const query = new URLSearchParams(location.search);
      if (area === "review") {
        setSession(await api<S["ReviewSession"]>(sessionPath));
        return;
      }
      if (area === "reviews" && id === "upcoming") {
        setFuture(await api<S["Upcoming"]>("/reviews/upcoming"));
        return;
      }
      if (id === "history" || area === "library") {
        if (area === "library") query.set("problem_id", id);
        setHistory(
          await api<S["ReviewEventPage"]>("/reviews/history?" + query),
        );
        return;
      }
      if (area === "reviews" || part === "overflow") {
        const pid = query.get("problem");
        if (pid) {
          if (!/^[0-9a-f-]{36}$/.test(pid)) throw Error("Invalid problem");
          const x = await api<S["ProblemDetail"]>("/problems/" + pid);
          setNames({ [pid]: x.title.value || x.external_id || x.platform });
          return;
        }
        if (part === "overflow") setPlan(await api<S["Plan"]>("/plans/" + id));
        setQueue(await api<S["DueProblemPage"]>("/reviews/due?daily=true"));
        return;
      }
      if (area === "today")
        setQueue(await api<S["DueProblemPage"]>("/reviews/due?daily=true"));
      const d = await api<S["Dashboard"]>("/dashboard");
      setDash(d);
      if (area === "plan" && (id || d.today_plan_summary))
        await loadPlan(await api<S["Plan"]>("/plans/" + (id || "today")));
      if (area === "progress") {
        if (!query.has("from")) {
          query.set("from", d.weekly_activity.from);
          query.set("to", d.weekly_activity.to);
        }
        setStats(await api<S["RecallSummary"]>("/progress/reviews?" + query));
        setDash({
          ...d,
          weekly_activity: await api<S["Activity"]>(
            "/progress/activity?" + query,
          ),
        });
      }
    });
    return () => {
      window.removeEventListener("online", update);
      window.removeEventListener("offline", update);
    };
  }, [path]);
  useEffect(() => {
    if (paused || busy || session?.status !== "open") return;
    const timer = setInterval(() => {
      if (!document.hidden) elapsed.current++;
    }, 1000);
    return () => clearInterval(timer);
  }, [paused, busy, session?.status]);
  function change(body: S["PlanPatch"]) {
    run(async () =>
      loadPlan(await api<S["Plan"]>(planPath, body, plan!.version, "PATCH")),
    );
  }
  function assist(kind: S["AssistanceInput"]["kind"]) {
    run(async () => {
      const a = await api<S["AssistanceResult"]>(sessionPath + "/assistance", {
        kind,
      });
      setSession({
        ...session!,
        hint_used: a.hint_used,
        notes_revealed: a.notes_revealed,
      });
      if (a.approaches) setNotes(a.approaches);
    });
  }
  function finish(grade?: S["ReviewGrade"]["grade"]) {
    const active_seconds = elapsed.current;
    const independent_recall = grade !== "again" && !assisted;
    run(async () => {
      await api(
        sessionPath + (grade ? "/complete" : "/skip"),
        grade
          ? { grade, active_seconds, independent_recall }
          : { active_seconds },
      );
      replacePage(grade ? "/review/" + id + "/result" : "/reviews");
    });
  }
  const assisted = !!(session?.hint_used || session?.notes_revealed);
  const summary = dash?.today_plan_summary,
    week = dash?.weekly_activity;
  const today =
    week &&
    new Intl.DateTimeFormat("sv-SE", {
      timeZone: week.timezone,
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
    }).format(new Date());
  const historical =
    !!plan &&
    plan.local_date !== dash?.today_plan_summary?.local_date &&
    plan.local_date !== today;
  const used = queue?.used_today ?? 0;
  const limit = queue?.daily_limit ?? 8;
  const percent = Math.min(100, Math.round((100 * used) / limit));
  const next = queue?.next_cursor || history?.next_cursor;
  return (
    <section className="study learning">
      {area === "review" && (
        <a className="review-home" href="/today">
          <span aria-hidden="true">←</span> Back to home
        </a>
      )}
      {offline && (
        <p role="status">
          Offline. Your draft stays here while this tab remains open. Reconnect
          before saving.
        </p>
      )}
      {busy && (
        <p className="page-loading" role="status">
          Updating workspace…
        </p>
      )}
      {error && (
        <div className="warning" role="alert">
          {error}{" "}
          <button onClick={() => retry.current && run(retry.current)}>
            Retry
          </button>{" "}
          <a href={path}>Reload saved state</a>
        </div>
      )}
      <fieldset
        className={loaded ? "page-ready" : undefined}
        disabled={busy || offline}
      >
        {area === "mastery" && (
          <Mastery section={id || ""} api={api} run={run} />
        )}

        {area === "progress" && (
          <a href="/mastery/insights">Weekly trends and transfer results →</a>
        )}
        {area === "today" && dash && (
          <>
            <section className="session-banner">
              <div>
                <small>
                  Today &nbsp; / &nbsp; {today} · {week?.timezone}
                </small>
                <h1>
                  {queue?.items.length
                    ? `${queue.items.length} ${queue.items.length === 1 ? "review" : "reviews"} remaining`
                    : "No reviews due today"}
                </h1>
                <a
                  className="primary"
                  href={
                    queue?.items.length ? "/reviews" : "/settings/connections"
                  }
                >
                  {queue?.items.length
                    ? "Open review queue"
                    : "Check Codeforces"}{" "}
                  <span aria-hidden="true">→</span>
                </a>
                <a href="/settings/connections">Manage sync</a>
              </div>
              <div className="daily-ring">
                <svg viewBox="0 0 180 180" aria-hidden="true">
                  {Array.from({ length: 80 }, (_, i) => (
                    <path
                      key={i}
                      d="M90 6v18"
                      transform={`rotate(${i * 4.5} 90 90)`}
                      stroke={
                        i < Math.round((80 * percent) / 100)
                          ? "var(--accent)"
                          : "var(--track)"
                      }
                      strokeWidth="3"
                    />
                  ))}
                </svg>
                <strong>{percent}%</strong>
                <span>
                  {used}/{limit} slots used
                </span>
              </div>
            </section>
            <div className="overview">
              <section>
                <h2>Daily overview</h2>
                <div className="metrics dashboard-metrics">
                  <Metric name="Due today" value={queue?.items.length ?? 0} />
                  <Metric
                    name="Recent first reviews"
                    value={
                      queue?.items.filter(
                        (x) => x.priority_reason === "recent_solve",
                      ).length ?? 0
                    }
                  />
                  <Metric
                    name="Codeforces solves"
                    value={
                      dash.source_coverage.find(
                        (x) => x.platform === "codeforces",
                      )?.stored_solved_count ?? 0
                    }
                  />
                </div>
              </section>
              {queue && <Coverage queue={queue} />}
            </div>
            <div className="practice-row">
              <span>Practice new skills</span>
              <a href="/mastery/practice">Explore practice →</a>
            </div>
            <section className="dashboard-card">
              <div className="activity-heading">
                <h2>Activity</h2>
                <div
                  className="activity-switch"
                  role="group"
                  aria-label="Activity period"
                >
                  <button
                    type="button"
                    aria-pressed={!yearly}
                    onClick={() =>
                      setActivityView(
                        activityView === "initial" ? "initial" : "week",
                      )
                    }
                  >
                    This week
                  </button>
                  <button
                    type="button"
                    aria-pressed={yearly}
                    onClick={() => setActivityView("year")}
                  >
                    Last year
                  </button>
                </div>
              </div>
              <div hidden={yearly}>
                {week && <ActivityChart days={week.buckets} />}
                <details>
                  <summary>Activity details</summary>
                  {week?.buckets.map((day) => (
                    <article key={day.date}>
                      {day.date} · {day.recorded_solves} solves ·{" "}
                      {day.graded_reviews} reviews
                    </article>
                  ))}
                </details>
              </div>
              {activityView !== "initial" && today && week && (
                <div hidden={!yearly}>
                  <ActivityHeatmap
                    visible={yearly}
                    today={today}
                    timezone={week.timezone}
                    api={api}
                  />
                </div>
              )}
            </section>
            <details className="dashboard-card">
              <summary>Topic breakdown</summary>
              <TopicBars topics={dash.topic_distribution} />
              <p>{dash.untagged_count} untagged</p>
            </details>
          </>
        )}
        {area === "reviews" &&
          Object.entries(names).map(([pid, title]) => (
            <div key={pid}>
              <h1>{title}</h1>
              <p>Reviewing early updates your schedule.</p>
              {modes.map((m) => (
                <button key={m} onClick={() => start(pid, m)}>
                  Start {m}
                </button>
              ))}
            </div>
          ))}
        {area === "reviews" && queue && (
          <>
            <h1>Review queue</h1>
            <p className="page-intro">
              {queue.items.length} remaining today · {queue.used_today ?? 0}{" "}
              completed or skipped · {queue.daily_limit ?? 8} daily slots
            </p>
            <div className="metrics dashboard-metrics">
              <Metric
                name="Recent first reviews"
                value={
                  queue.items.filter(
                    (x) => x.priority_reason === "recent_solve",
                  ).length
                }
              />
              <Metric
                name="Scheduled FSRS reviews"
                value={
                  queue.items.filter((x) => x.backlog_slot === "urgency").length
                }
              />
              <Metric
                name="Older backlog"
                value={
                  queue.items.filter(
                    (x) =>
                      x.backlog_slot === "priority" ||
                      x.backlog_slot === "coverage",
                  ).length
                }
              />
            </div>
            <p>
              Slots adapt to demand. An older first review is reserved when
              available, and scheduled reviews receive priority over spare
              first-review slots.
            </p>
            <Coverage queue={queue} />
            {!queue.items.length && (
              <p>
                Nothing else due today.{" "}
                <a href="/mastery/practice">Practice by topic →</a>
              </p>
            )}
            {queue.items.map((x) => (
              <article key={x.id} className="record">
                <div>
                  <h2>
                    {x.title.value || x.external_id || "Untitled problem"}
                  </h2>
                  <div className="review-card-meta">
                    <span>
                      Last submitted{" "}
                      <strong>
                        {x.last_submitted_at
                          ? new Date(x.last_submitted_at).toLocaleDateString(
                              undefined,
                              {
                                day: "numeric",
                                month: "short",
                                year: "numeric",
                              },
                            )
                          : "Unknown"}
                      </strong>
                    </span>
                    <span>
                      Priority points{" "}
                      <strong>{x.priority_points?.toFixed(1) ?? "—"}</strong>
                    </span>
                  </div>
                  <div className="review-facts">
                    <div className="review-clues">
                      <span>
                        Topics{" "}
                        {x.topics.value?.length ? (
                          <HiddenValue
                            label="topics"
                            value={x.topics.value.join(", ")}
                          />
                        ) : (
                          "Unknown"
                        )}
                      </span>
                      <span>
                        Rating{" "}
                        {x.difficulty.value?.source_value ? (
                          <HiddenValue
                            label="rating"
                            value={String(x.difficulty.value.source_value)}
                          />
                        ) : (
                          "Unrated"
                        )}
                      </span>
                    </div>
                    <p>
                      {x.priority_reason === "recent_solve"
                        ? "Recent solve · Selected by latest acceptance"
                        : x.backlog_slot === "urgency"
                          ? "Scheduled FSRS review · Selected by urgency"
                          : x.backlog_slot === "coverage"
                            ? "Coverage · Oldest unreviewed backlog question"
                            : "Backlog · Weighted priority"}
                    </p>
                    {x.backlog_reason && (
                      <ReviewStats reason={x.backlog_reason} />
                    )}
                    <p>
                      {x.recommended_mode} · {minutes(x.estimated_seconds)} ·
                      due {stamp(x.due_at!)}
                    </p>
                    <p>
                      Applied target{" "}
                      {pct(x.revision_state.applied_target_retention)} · Current{" "}
                      {pct(x.revision_state.current_target_retention)}
                      {x.revision_state.estimated_recall_probability !== null &&
                        " · Estimated recall " +
                          pct(x.revision_state.estimated_recall_probability)}
                    </p>
                  </div>
                </div>
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    start(
                      x.id,
                      new FormData(e.currentTarget).get("mode") as Mode,
                      undefined,
                      x.backlog_slot,
                    );
                  }}
                >
                  <select
                    aria-label="Review mode"
                    name="mode"
                    defaultValue={x.recommended_mode}
                  >
                    {modes.map((m) => (
                      <option key={m} value={m}>
                        {m === "quick"
                          ? "Quick recall"
                          : m === "deep"
                            ? "Deep recall"
                            : "Full implementation"}
                      </option>
                    ))}
                  </select>
                  <button>Start review</button>
                  {part &&
                    plan &&
                    !plan.items.some((i) => i.problem_id === x.id) && (
                      <button
                        type="button"
                        className="plain"
                        onClick={(e) => {
                          const actual_mode = new FormData(
                            e.currentTarget.form!,
                          ).get("mode") as Mode;
                          run(async () => {
                            await api(
                              "/plans/" + id,
                              {
                                item_changes: [
                                  {
                                    action: "add",
                                    problem_id: x.id,
                                    actual_mode,
                                  },
                                ],
                              },
                              plan.version,
                              "PATCH",
                            );
                            location.replace("/plan");
                          });
                        }}
                      >
                        Add to plan
                      </button>
                    )}
                </form>
              </article>
            ))}
          </>
        )}
        {history && (
          <>
            <h1>Review history</h1>
            {!history.items.length && <p>No graded reviews yet.</p>}
            {history.items.map((e) => (
              <article key={e.id}>
                <a href={"/review/" + e.session_id + "/result"}>
                  {stamp(e.reviewed_at)}
                </a>{" "}
                · {e.grade} · {e.actual_mode} ·{" "}
                {e.eligible_due ? "due" : "early"}
                <p>Next due after review · {stamp(e.resulting_due_at)}</p>
              </article>
            ))}
          </>
        )}
        {next && (
          <button
            onClick={() => {
              const u = new URL(location.href);
              u.searchParams.set("cursor", next);
              replacePage(u.href);
            }}
          >
            Next page
          </button>
        )}
        {future && (
          <>
            <h1>Upcoming reviews</h1>
            <p>
              {future.timezone} · {future.overdue_count} overdue before today
            </p>
            {future.buckets.map((b) => (
              <article key={b.date}>
                {b.date} · {b.count} reviews · {minutes(b.estimated_seconds)}
                <meter
                  aria-label={b.date}
                  value={b.count}
                  max={Math.max(1, ...future.buckets.map((x) => x.count))}
                />
              </article>
            ))}
          </>
        )}
        {session && (
          <>
            <small>
              {session.actual_mode} recall · {session.status}
            </small>
            <h1>{session.prompt.title || "Recall the solution"}</h1>
            {session.result ? (
              <>
                <h2>Review saved</h2>
                {session.result.event.source === "codeforces" && (
                  <p>
                    Automatically graded from Codeforces submissions ·{" "}
                    {session.result.event.failed_attempts ?? 0} failed attempts
                    before acceptance
                  </p>
                )}
                <p>
                  {session.result.event.grade} · Next due{" "}
                  {stamp(session.result.event.resulting_due_at)}
                </p>
                <a href="/reviews">Continue reviewing</a>
              </>
            ) : session.status !== "open" ? (
              <a href="/reviews">Return to queue</a>
            ) : (
              <>
                <p>{session.prompt.instructions}</p>
                {session.prompt.url && (
                  <a
                    target="_blank"
                    rel="noopener noreferrer"
                    href={session.prompt.url}
                  >
                    Open problem statement ↗
                  </a>
                )}
                <label>
                  Private scratchpad · cleared when you leave
                  <textarea rows={7} spellCheck={false} disabled={paused} />
                </label>
                <button className="plain" onClick={() => setPaused(!paused)}>
                  {paused ? "Resume" : "Pause"}
                </button>
                <button className="plain" onClick={() => finish()}>
                  Skip through tomorrow
                </button>
                <fieldset disabled={paused}>
                  <p>Using help limits your grade to Again or Hard.</p>
                  <button
                    className="plain"
                    disabled={session.hint_used}
                    onClick={() => assist("hint")}
                  >
                    {session.hint_used ? "Hint recorded" : "I used a hint"}
                  </button>
                  <button
                    className="plain"
                    onClick={() => assist("notes_reveal")}
                  >
                    Reveal my notes
                  </button>
                  {notes?.length === 0 && <p>No notes saved.</p>}
                  {notes?.map((n) => (
                    <article key={n.id}>
                      <h2>{n.label}</h2>
                      <p>{n.explanation}</p>
                      <pre>{n.code}</pre>
                      <p>
                        {[
                          n.time_complexity,
                          n.space_complexity,
                          n.mistakes,
                          n.edge_cases,
                          n.observations,
                        ]
                          .filter(Boolean)
                          .join(" · ")}
                      </p>
                    </article>
                  ))}
                  <h2>How did recall go?</h2>
                  <p>
                    {assisted
                      ? "Assisted attempt recorded."
                      : "Hard, Good and Easy record independent recall. Report outside help first."}
                  </p>
                  <div className="grades">
                    {(Object.keys(grades) as (keyof typeof grades)[]).map(
                      (g) => (
                        <button
                          key={g}
                          disabled={assisted && ["good", "easy"].includes(g)}
                          onClick={() => finish(g)}
                        >
                          {g}
                          <span>{grades[g]}</span>
                        </button>
                      ),
                    )}
                  </div>
                </fieldset>
              </>
            )}
          </>
        )}
        {area === "plan" && !part && dash && (
          <>
            <h1>Daily planner</h1>
            <p className="page-intro">
              Set how much time you have and let the app arrange your priority
              reviews and practice.
            </p>
            <label>
              View plan by date
              <input
                type="date"
                defaultValue={id || today}
                onChange={(e) => {
                  if (e.target.value)
                    location.replace("/plan/" + e.target.value);
                }}
              />
            </label>
            {!plan ? (
              <button
                onClick={() =>
                  run(async () => loadPlan(await api<S["Plan"]>("/plans", {})))
                }
              >
                Generate daily plan
              </button>
            ) : (
              <>
                <small>
                  {plan.local_date} · {plan.timezone}
                </small>
                <div className="metrics">
                  <Metric name="Budget" value={minutes(plan.budget_seconds)} />
                  <Metric
                    name="Pending"
                    value={minutes(plan.pending_estimated_seconds)}
                  />
                  <Metric
                    name="Measured completed"
                    value={minutes(plan.actual_completed_seconds)}
                  />
                </div>
                <p>
                  Untimed attempts add no measured time.{" "}
                  {minutes(plan.completed_estimated_seconds)} completed by
                  estimate.
                </p>
                {!historical && mix && (
                  <section className="panel">
                    <small>Mastery practice</small>
                    <p>
                      {minutes(mix.plan.spent)} recorded ·{" "}
                      {minutes(mix.plan.left)} unallocated
                    </p>
                    {mix.plan.skills.map((s) => (
                      <article key={s}>
                        <strong>
                          {s} ·{" "}
                          {minutes(
                            mix.skills.find((n) => n.slug === s)!.duration,
                          )}
                        </strong>
                        <p>
                          {mix.skills
                            .find((n) => n.slug === s)!
                            .why.join(" · ")}
                        </p>
                      </article>
                    ))}
                    <a href="/mastery/practice">
                      Start or customize practice →
                    </a>
                  </section>
                )}
                {!historical && (
                  <>
                    <form
                      onSubmit={(e) => {
                        e.preventDefault();
                        const budget_seconds = Math.round(
                          Number(new FormData(e.currentTarget).get("budget")) *
                            60,
                        );
                        run(async () =>
                          loadPlan(
                            await api<S["Plan"]>(
                              planPath + "/regenerate",
                              { budget_seconds },
                              plan.version,
                            ),
                          ),
                        );
                      }}
                    >
                      <label>
                        Daily study time (minutes)
                        <input
                          name="budget"
                          type="number"
                          min={1}
                          max={1440}
                          step="any"
                          defaultValue={plan.budget_seconds / 60}
                          required
                        />
                      </label>
                      <button>Regenerate plan</button>
                    </form>
                    <a href={"/plan/" + plan.local_date + "/overflow"}>
                      {plan.overflow.count} outside plan ·{" "}
                      {minutes(plan.overflow.estimated_seconds)}
                    </a>
                  </>
                )}
                {plan.items.map((i) => (
                  <article key={i.id}>
                    <small>
                      {i.status} · {minutes(i.estimated_seconds)} ·{" "}
                      {i.actual_mode}
                    </small>
                    <h2>{names[i.problem_id] || "Library problem"}</h2>
                    <p>
                      Recommended {i.recommended_mode} ·{" "}
                      {i.reason?.replaceAll("_", " ")}
                    </p>
                    {!historical && i.status === "pending" ? (
                      <>
                        <button
                          onClick={() =>
                            start(i.problem_id, i.actual_mode, i.id)
                          }
                        >
                          Start planned review
                        </button>
                        <details>
                          <summary>Adjust task</summary>
                          <form
                            onSubmit={(e) => {
                              e.preventDefault();
                              const f = new FormData(e.currentTarget);
                              change({
                                item_changes: [
                                  {
                                    item_id: i.id,
                                    actual_mode: f.get("mode") as Mode,
                                    position: Number(f.get("position")) - 1,
                                    ...(f.get("estimate")
                                      ? {
                                          estimated_seconds: Number(
                                            f.get("estimate"),
                                          ),
                                        }
                                      : {}),
                                  },
                                ],
                              });
                            }}
                          >
                            <div className="grid">
                              <label>
                                Mode
                                <select
                                  name="mode"
                                  defaultValue={i.actual_mode}
                                >
                                  {modes.map((m) => (
                                    <option key={m} value={m}>
                                      {m === "quick"
                                        ? "Quick recall"
                                        : m === "deep"
                                          ? "Deep recall"
                                          : "Full implementation"}
                                    </option>
                                  ))}
                                </select>
                              </label>
                              <label>
                                Position
                                <input
                                  type="number"
                                  name="position"
                                  min={1}
                                  max={plan.items.length}
                                  defaultValue={i.position + 1}
                                />
                              </label>
                              <label>
                                Override seconds
                                <input name="estimate" type="number" min={1} />
                              </label>
                            </div>
                            <button>Apply changes</button>
                          </form>
                          {(["defer", "skip"] as const).map((action) => (
                            <button
                              className="plain"
                              key={action}
                              onClick={() =>
                                change({
                                  item_changes: [{ item_id: i.id, action }],
                                })
                              }
                            >
                              {action}
                            </button>
                          ))}
                        </details>
                      </>
                    ) : (
                      !historical &&
                      ["deferred", "skipped"].includes(i.status) && (
                        <button
                          onClick={() =>
                            change({
                              item_changes: [
                                { item_id: i.id, action: "restore" },
                              ],
                            })
                          }
                        >
                          Restore
                        </button>
                      )
                    )}
                  </article>
                ))}
              </>
            )}
          </>
        )}
        {area === "progress" && stats && week && dash && (
          <>
            <h1>Learning progress</h1>
            <p className="page-intro">
              See how much you practice and how reliably you remember solutions.
            </p>
            <form>
              <div className="grid">
                <label>
                  From
                  <input
                    type="date"
                    name="from"
                    required
                    defaultValue={week.from}
                  />
                </label>
                <label>
                  Through
                  <input
                    type="date"
                    name="to"
                    required
                    defaultValue={week.to}
                  />
                </label>
              </div>
              <button>Update dates</button>
            </form>
            <div className="metrics">
              <Metric
                name="Independent recall"
                value={pct(stats.independent_recall_rate)}
              />
              <Metric
                name="Reviews with feedback"
                value={pct(stats.response_coverage)}
              />
              <Metric name="Graded attempts" value={stats.graded_count} />
            </div>
            <p>
              {stats.independent_success_count} independent successes across{" "}
              {stats.eligible_graded_count} due grades. Unanswered observations
              stay in the denominator.
            </p>
            {stats.mode_breakdown.map((m) => (
              <p key={m.mode}>
                {m.mode} · {m.eligible_graded_count} due grades ·{" "}
                {pct(m.independent_recall_rate)}
              </p>
            ))}
            <section className="dashboard-card">
              <h2>Recorded activity</h2>
              <ActivityChart days={week.buckets} />
              <p>
                {week.unknown_solve_date_count} solves without dates. Provider
                history may be incomplete.
              </p>
              <details>
                <summary>Daily activity details</summary>
                {week.buckets.map((x) => (
                  <article key={x.date}>
                    {x.date} · {x.recorded_solves} solves (
                    {x.source_confirmed_solves} confirmed) · {x.graded_reviews}{" "}
                    reviews · {x.skips} skips
                  </article>
                ))}
              </details>
            </section>
            <section className="dashboard-card">
              <h2>Topics in your library</h2>
              <TopicBars topics={dash.topic_distribution} />
              <p>{dash.untagged_count} untagged</p>
            </section>
          </>
        )}
      </fieldset>
    </section>
  );
}
