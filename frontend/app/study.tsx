"use client";
import {
  useEffect,
  useState,
  useRef,
  type FormEvent,
  type ReactNode,
} from "react";
import type { components } from "@/api/generated/schema";
import { DailyLimit, MinimumRating, Tuning } from "./review-settings";
type S = components["schemas"];
type Page<T> = { items: T[]; next_cursor: string | null };
type Action = (work: () => Promise<void>) => void;
type Tools = {
  action: Action;
  send: <T>(
    url: string,
    body?: unknown,
    method?: string,
    version?: number,
  ) => Promise<T>;
};
const platforms = ["codeforces", "leetcode", "codechef"],
  statuses = ["solved", "attempted", "unsolved"];
const words = (v: string) => v.replaceAll("_", " ");
const when = (v?: string | null) =>
  v ? new Date(v).toLocaleString() : "Unknown";
const value = (f: FormData, k: string) => String(f.get(k) ?? "").trim();
const fields = (f: FormData) =>
  Object.fromEntries([...f].filter(([, v]) => v !== ""));
const form = (fn: (f: FormData) => void) => (e: FormEvent<HTMLFormElement>) => {
  e.preventDefault();
  fn(new FormData(e.currentTarget));
};
function Select({
  name,
  values,
  blank,
  initial,
  label,
}: {
  name: string;
  values: string[];
  blank?: string;
  initial?: string;
  label?: string;
}) {
  return (
    <label>
      {label || words(name)}
      <select name={name} defaultValue={initial}>
        {blank && <option value="">{blank}</option>}
        {values.map((v) => (
          <option key={v} value={v}>
            {words(v)}
          </option>
        ))}
      </select>
    </label>
  );
}
function Input({
  name,
  initial,
  label,
  required = false,
  type = "text",
}: {
  name: string;
  initial?: string | null;
  label?: string;
  required?: boolean;
  type?: string;
}) {
  return (
    <label>
      {label || words(name)}
      <input
        name={name}
        type={type}
        required={required}
        defaultValue={initial || ""}
      />
    </label>
  );
}
class StaleEdit extends Error {}
async function request<T>(url: string, init: RequestInit = {}): Promise<T> {
  const res = await fetch("/api/v1" + url, { cache: "no-store", ...init });
  if (res.status === 401) location.replace("/sign-in");
  if (res.status === 204) return undefined as T;
  const data = await res.json();
  if (!res.ok) {
    if (data.survivor_id) location.replace("/library/" + data.survivor_id);
    if (res.status === 412)
      throw new StaleEdit(
        "This record changed. Review the latest version before saving.",
      );
    throw Error(
      words(data.code || "Request failed") +
        (data.retry_after_seconds
          ? " · Try again in " + data.retry_after_seconds + " seconds."
          : ""),
    );
  }
  return data;
}
function Resource<T>({
  url,
  children,
  poll,
}: {
  url: string;
  children: (data: T) => ReactNode;
  poll?: (data: T) => number | null;
}) {
  const [data, set] = useState<T>(),
    [error, fail] = useState("");
  const polling = useRef(poll);
  polling.current = poll;
  useEffect(() => {
    const ctrl = new AbortController();
    let timer: number;
    set(undefined);
    fail("");
    async function load() {
      try {
        const result = await request<T>(url, { signal: ctrl.signal });
        if (ctrl.signal.aborted) return;
        set(result);
        const wait = polling.current?.(result);
        if (wait) timer = window.setTimeout(load, Math.min(60, wait) * 1000);
      } catch (e) {
        if (!ctrl.signal.aborted) fail(String(e));
      }
    }
    load();
    return () => {
      ctrl.abort();
      clearTimeout(timer);
    };
  }, [url]);
  return error ? (
    <p role="alert">
      {error} <a href="">Reload</a>
    </p>
  ) : data ? (
    children(data)
  ) : (
    <p className="page-loading" role="status">Loading…</p>
  );
}
function List<T>({
  url,
  children,
  empty = "Nothing recorded yet.",
}: {
  url: string;
  children: (item: T) => ReactNode;
  empty?: string;
}) {
  const [stack, set] = useState<string[]>([]);
  const last = stack.at(-1);
  return (
    <Resource<Page<T>>
      url={
        url +
        (last
          ? (url.includes("?") ? "&" : "?") +
            "cursor=" +
            encodeURIComponent(last)
          : "")
      }
    >
      {(page) => (
        <>
          {page.items.length ? (
            page.items.map((item, i) => (
              <article key={i}>{children(item)}</article>
            ))
          ) : (
            <p>{empty}</p>
          )}
          {stack.length > 0 && (
            <button className="plain" onClick={() => set(stack.slice(0, -1))}>
              Previous
            </button>
          )}
          {page.next_cursor && (
            <button onClick={() => set([...stack, page.next_cursor!])}>
              Next page
            </button>
          )}
        </>
      )}
    </Resource>
  );
}
function Library() {
  const q = new URLSearchParams(location.search);
  const filters = [
    "q",
    "platform",
    "status",
    "topic",
    "pattern",
    "verification",
    "sort",
    "difficulty_band",
    "due",
  ];
  for (const [k, v] of [...q]) if (!filters.includes(k) || !v) q.delete(k);
  return (
    <>
      <small>Practice history</small>
      <h1>Problem library</h1>
      <p className="page-intro">
        All the problems you have solved or attempted, with notes and review
        history.
      </p>
      <nav>
        <a className="primary" href="/library/new">
          Add problem
        </a>
        <a href="/imports/new">Import file</a>
        <a href="/settings/connections">Connect profile</a>
      </nav>
      <form action="/library" className="filter-card">
        <Input
          name="q"
          label="Search by title, ID or tag"
          initial={q.get("q")}
        />
        <div className="grid">
          {Object.entries({
            platform: platforms,
            status: statuses,
            sort: ["updated", "title", "due"],
          }).map(([k, vs]) => (
            <Select
              key={k}
              name={k}
              values={vs}
              blank={k === "sort" ? undefined : "All"}
              initial={q.get(k) || undefined}
            />
          ))}
        </div>
        <details open={filters.slice(3).some((k) => k !== "sort" && q.has(k))}>
          <summary>More filters</summary>
          <div className="grid">
            <Input name="topic" initial={q.get("topic")} />
            <Input name="pattern" initial={q.get("pattern")} />
            <Select
              name="difficulty_band"
              values={["easy", "medium", "hard"]}
              blank="All"
              initial={q.get("difficulty_band") || ""}
            />
            <Select
              name="verification"
              values={[
                "user_asserted",
                "source_confirmed",
                "conflicting",
                "unknown",
              ]}
              blank="All"
              initial={q.get("verification") || ""}
            />
            <Select
              name="due"
              values={["true", "false"]}
              blank="All"
              initial={q.get("due") || ""}
            />
          </div>
        </details>
        <button>Apply filters</button>
        <a href="/library">Clear</a>
      </form>
      <List<S["ProblemSummary"]>
        url={"/problems?" + q}
        empty="No matching problems. Add a record or change the filters."
      >
        {(p) => (
          <div className="record library-record">
            <div>
              <small>
                {p.platform} · {p.external_id || "Needs linking"}
              </small>
              <br />
              <a href={"/library/" + p.id}>
                {p.title.value || p.external_id || "Untitled"}
              </a>
              <div>
                {[...(p.topics.value || []), ...(p.patterns.value || [])].map(
                  (t, i) => (
                    <span key={i} className="tag">
                      {t}
                    </span>
                  ),
                )}
              </div>
            </div>
            <div>
              <span className={"status-pill status-" + p.status}>
                {p.status}
              </span>
              <span className="verification-label">
                {words(p.verification)}
              </span>
              <p>
                {p.difficulty.value?.source_value || "Unrated"}{" "}
                {p.due_at && " · Due " + when(p.due_at)}
              </p>
            </div>
          </div>
        )}
      </List>
    </>
  );
}
function ProblemForm({ p, tools }: { p?: S["ProblemDetail"]; tools: Tools }) {
  return (
    <form
      onSubmit={form((f) =>
        tools.action(async () => {
          const body: Record<string, unknown> = fields(f);
          for (const k of ["topics", "patterns"])
            if (body[k])
              body[k] = value(f, k)
                .split(",")
                .map((x) => x.trim())
                .filter(Boolean);
          if (body.difficulty)
            body.difficulty = {
              source_scale: "manual",
              source_value: body.difficulty,
              band: body.difficulty,
            };
          let payload = body;
          if (p) {
            const overrides: Record<string, unknown> = {};
            for (const k of [
              "topics",
              "patterns",
              "difficulty",
              "title",
              "url",
            ] as const) {
              const current = p[k].value;
              if (f.has("reset_" + k)) overrides[k] = null;
              else if (
                k === "difficulty"
                  ? value(f, k) !== (p.difficulty.value?.band || "")
                  : JSON.stringify(body[k] ?? null) !== JSON.stringify(current)
              )
                overrides[k] = { value: body[k] ?? null };
            }
            payload = { overrides };
            if (body.status === "clear") payload.clear_status_override = true;
            else if (body.status !== p.status) payload.status = body.status;
            if (body.solved_at || body.erase_date)
              payload.solved_at = body.erase_date ? null : body.solved_at;
          }
          const result = await tools.send<S["ProblemDetail"]>(
            p ? "/problems/" + p.id : "/problems",
            payload,
            p ? "PATCH" : "POST",
            p?.version,
          );
          location.replace("/library/" + result.id);
        }),
      )}
    >
      {!p && (
        <>
          <p>
            Enter a platform ID, problem link or title. Title-only records can
            be linked later.
          </p>
          <Select name="platform" values={platforms} />
          <Input
            name="external_id"
            label="Platform ID · 1899:A, two-sum or FLOW001"
          />
        </>
      )}
      <Input name="title" initial={p?.title.value} />
      <Input name="url" label="Problem URL" type="url" initial={p?.url.value} />
      <div className="grid">
        <Select
          name="status"
          values={p ? [...statuses, "clear"] : statuses}
          initial={p?.status}
        />
        <Input
          name="solved_at"
          label={p ? "Replace solve date" : "Solve date, if known"}
          type="date"
        />
        <Select
          name="difficulty"
          values={["easy", "medium", "hard"]}
          blank="Unknown"
          initial={p?.difficulty.value?.band || ""}
        />
      </div>
      <Input
        name="topics"
        label="Topics, comma separated"
        initial={p?.topics.value?.join(", ")}
      />
      <Input
        name="patterns"
        label="Patterns, comma separated"
        initial={p?.patterns.value?.join(", ")}
      />
      {p && (
        <details>
          <summary>Restore recorded fields</summary>
          <p>Choose clear in Status to use the evidence again.</p>
          {(["title", "url", "topics", "patterns", "difficulty"] as const).map(
            (k) =>
              p[k].origin === "override" && (
                <label key={k}>
                  <input type="checkbox" name={"reset_" + k} /> Restore {k}
                </label>
              ),
          )}
          <label>
            <input type="checkbox" name="erase_date" /> Mark solve date unknown
          </label>
        </details>
      )}
      <button>{p ? "Save changes" : "Add to library"}</button>
    </form>
  );
}
function Notebook({
  tools,
  url,
  a,
}: {
  tools: Tools;
  url: string;
  a?: S["Approach"];
}) {
  const [latest, compare] = useState<S["Approach"]>();
  const [choices, choose] = useState<Record<string, string>>({});
  const [draft, retain] = useState<Record<string, FormDataEntryValue | null>>(
    {},
  );
  const changes = Object.keys(draft).filter(
    (k) => latest && latest[k as keyof S["Approach"]] !== draft[k],
  );
  return (
    <details>
      <summary>
        {a ? a.label + " · " + a.kind : "Add a solution or notes"}
      </summary>
      <form
        onSubmit={form((f) =>
          tools.action(async () => {
            const body = Object.fromEntries(
              [...f].map(([k, v]) => [k, v || null]),
            );
            if (latest)
              for (const k of changes) {
                if (!choices[k])
                  throw Error("Choose which changes to keep first.");
                if (choices[k] === "saved") delete body[k];
              }
            if (!Object.keys(body).length) {
              location.reload();
              return;
            }
            try {
              await tools.send(
                url + (a ? "/" + a.id : ""),
                body,
                a ? "PATCH" : "POST",
                latest?.version ?? a?.version,
              );
            } catch (e) {
              if (!(e instanceof StaleEdit) || !a) throw e;
              retain(body);
              choose({});
              compare(await request<S["Approach"]>(url + "/" + a.id));
              throw Error(
                "This approach changed. Compare the saved values with your draft below.",
              );
            }
            location.reload();
          }),
        )}
      >
        <Select
          name="kind"
          values={["original", "alternative"]}
          initial={a?.kind}
        />
        <Input name="label" required initial={a?.label} />
        {(
          [
            "explanation",
            "language",
            "code",
            "time_complexity",
            "space_complexity",
            "observations",
            "mistakes",
            "edge_cases",
          ] as const
        ).map((k) => (
          <label key={k}>
            {words(k)}
            <textarea
              name={k}
              defaultValue={a?.[k] || ""}
              rows={k === "code" ? 8 : 2}
            />
          </label>
        ))}
        {latest && (
          <section>
            <h3>Compare changes · version {latest.version}</h3>
            {changes.map((k) => (
              <label key={k}>
                {words(k)}
                <pre>
                  Saved · {String(latest[k as keyof S["Approach"]] ?? "Empty")}
                </pre>
                <select
                  value={choices[k] || ""}
                  required
                  onChange={(e) => choose({ ...choices, [k]: e.target.value })}
                >
                  <option value="">Choose what to keep</option>
                  <option value="draft">My draft above</option>
                  <option value="saved">Saved value</option>
                </select>
              </label>
            ))}
          </section>
        )}
        <button>Save approach</button>
        {a && (
          <button
            className="plain"
            type="button"
            onClick={() => {
              if (confirm("Delete this approach and its notes?"))
                tools.action(async () => {
                  await tools.send(
                    url + "/" + a.id,
                    undefined,
                    "DELETE",
                    a.version,
                  );
                  location.reload();
                });
            }}
          >
            Delete
          </button>
        )}
      </form>
    </details>
  );
}
function Reconcile({ url, tools }: { url: string; tools: Tools }) {
  const [id, set] = useState("");
  return (
    <>
      <form onSubmit={form((f) => set(value(f, "external_id")))}>
        <Input name="external_id" required />
        <button>Preview match</button>
      </form>
      {id && (
        <Resource<S["ReconciliationPreview"]>
          key={id}
          url={url + "?external_id=" + encodeURIComponent(id)}
        >
          {(r) => (
            <form
              onSubmit={form((f) =>
                tools.action(async () => {
                  const result = await tools.send<S["ProblemDetail"]>(
                    url,
                    {
                      external_id: id,
                      candidate_version: r.candidate_version || undefined,
                      original_approach_id: f.get("original") || undefined,
                      chosen_schedule_problem_id:
                        f.get("schedule") || undefined,
                      field_choices: Object.fromEntries(
                        r.conflicts.map((c) => [
                          c.field,
                          c.choices[Number(f.get(c.field))],
                        ]),
                      ),
                    },
                    "POST",
                    r.version,
                  );
                  location.replace("/library/" + result.id);
                }),
              )}
            >
              <p>
                {r.candidate_id
                  ? "A matching record exists. Both histories will remain available. Choose what to keep on the combined record."
                  : "This will attach the platform ID to your record."}
              </p>
              {r.candidate_id && (
                <a
                  target="_blank"
                  rel="noopener"
                  href={"/library/" + r.candidate_id}
                >
                  Inspect existing record
                </a>
              )}
              {r.conflicts.map((c) => (
                <label key={c.field}>
                  {c.field}
                  <select name={c.field} required defaultValue="">
                    <option value="">Choose a value</option>
                    {c.choices.map((v, i) => (
                      <option key={i} value={i}>
                        {JSON.stringify(v)}
                      </option>
                    ))}
                  </select>
                </label>
              ))}
              {r.requires_schedule_choice && (
                <label>
                  Keep schedule
                  <select required name="schedule" defaultValue="">
                    <option value="">Choose</option>
                    {r.schedule_candidates.map((s) => (
                      <option key={s.problem_id} value={s.problem_id}>
                        {s.problem_id === r.provisional_id
                          ? "This"
                          : "Existing"}{" "}
                        · {s.graded_count} grades · {when(s.due_at)}
                      </option>
                    ))}
                  </select>
                </label>
              )}
              {r.original_approach_choices.length === 2 && (
                <label>
                  Original solution
                  <select name="original" defaultValue="" required>
                    <option value="">Choose</option>
                    {r.original_approach_choices.map((id, i) => (
                      <option key={id} value={id}>
                        {i ? "Existing record" : "This record"}
                      </option>
                    ))}
                  </select>
                </label>
              )}
              <button>
                {r.candidate_id ? "Merge records" : "Link record"}
              </button>
            </form>
          )}
        </Resource>
      )}
    </>
  );
}
function Detail({
  id,
  tab,
  tools,
}: {
  id: string;
  tab?: string;
  tools: Tools;
}) {
  const url = "/problems/" + id,
    base = "/library/" + id;
  return (
    <Resource<S["ProblemDetail"]> url={url}>
      {(p) => (
        <>
          <small>
            {p.platform} · {p.external_id || "Provisional"}
          </small>
          <h1>{p.title.value || p.external_id || "Untitled"}</h1>
          <p>
            {p.status} · {words(p.verification)} ·{" "}
            {p.difficulty.value?.source_value || "Unrated"}
          </p>
          <nav>
            {[
              "",
              "approaches",
              "submissions",
              "sources",
              ...(!p.external_id ? ["reconcile"] : []),
            ].map((t) => (
              <a
                key={t}
                aria-current={(tab || "") === t ? "page" : undefined}
                href={base + (t ? "/" + t : "")}
              >
                {t || "Overview"}
              </a>
            ))}
          </nav>
          {!tab && (
            <>
              {p.url.value && (
                <a href={p.url.value} target="_blank" rel="noopener noreferrer">
                  Open problem ↗
                </a>
              )}
              <p>
                First recorded solve · {when(p.first_solved_at)}{" "}
                {p.solve_date_precision === "date" && "(date only)"}
                <br />
                Review · {p.due_at ? "Due " + when(p.due_at) : "Inactive"}{" "}
                {p.initialization}
              </p>
              <p>
                {p.approach_count} approaches · {p.submission_count} submissions
                · {p.coverage.reason}
              </p>
              {(
                ["title", "url", "difficulty", "topics", "patterns"] as const
              ).map((k) => (
                <div className="fact" key={k}>
                  {k} ·{" "}
                  {k === "difficulty"
                    ? p.difficulty.value?.source_value || "Unknown"
                    : String(p[k].value ?? "Unknown")}{" "}
                  <small>{p[k].origin}</small>
                </div>
              ))}
              {p.field_conflicts.map((f) => (
                <details key={f.field}>
                  <summary>Different recorded values for {f.field}</summary>
                  {f.values.map((v, i) => (
                    <p key={i}>
                      {f.origins[i]} · {JSON.stringify(v)}
                    </p>
                  ))}
                </details>
              ))}
              <details>
                <summary>Edit record</summary>
                <ProblemForm p={p} tools={tools} />
              </details>
              {p.status === "solved" && (
                <nav>
                  <a href={"/reviews?problem=" + p.id}>Review this problem</a>
                  <a href={"/library/" + p.id + "/history"}>Review history</a>
                </nav>
              )}
            </>
          )}
          {tab === "reconcile" && (
            <Reconcile url={url + "/reconciliation"} tools={tools} />
          )}
          {tab === "approaches" && (
            <>
              <Notebook tools={tools} url={url + "/approaches"} />
              <List<S["Approach"]> url={url + "/approaches"}>
                {(a) => (
                  <Notebook
                    a={a}
                    key={a.id}
                    tools={tools}
                    url={url + "/approaches"}
                  />
                )}
              </List>
            </>
          )}
          {tab === "sources" && (
            <List<S["SourceRecord"]> url={url + "/sources"}>
              {(s) => (
                <>
                  <small>
                    {s.origin} · {s.contract_version}
                  </small>
                  <p>Observed {when(s.observed_at)}</p>
                  {Object.entries(s.facts).map(([k, v]) => (
                    <div key={k}>
                      {words(k)} · {JSON.stringify(v.value)} ·{" "}
                      {words(v.verification || v.availability)}
                    </div>
                  ))}
                </>
              )}
            </List>
          )}
          {tab === "submissions" && (
            <>
              <details>
                <summary>Record a submission</summary>
                <form
                  onSubmit={form((f) =>
                    tools.action(async () => {
                      const body = fields(f);
                      if (body.submitted_at)
                        body.submitted_at = new Date(
                          String(body.submitted_at),
                        ).toISOString();
                      await tools.send(url + "/submissions", body);
                      location.reload();
                    }),
                  )}
                >
                  <Input name="external_submission_id" />
                  <Input name="verdict" />
                  <Input name="language" />
                  <Input
                    name="submitted_at"
                    type="datetime-local"
                    label="Submitted at, local time"
                  />
                  <label>
                    Private code
                    <textarea name="source_code" rows={8} />
                  </label>
                  <button>Save submission</button>
                </form>
              </details>
              <List<S["Submission"]> url={url + "/submissions"}>
                {(s) => (
                  <>
                    <small>
                      {s.origin} · {words(s.verification)}
                    </small>
                    <h3>
                      {s.verdict || "Unknown verdict"} ·{" "}
                      {s.language || "Unknown language"}
                    </h3>
                    {s.external_submission_id} · {when(s.submitted_at)}
                    {s.source_code ? (
                      <details>
                        <summary>View code</summary>
                        <pre>{s.source_code}</pre>
                      </details>
                    ) : (
                      <p>Code unavailable</p>
                    )}
                  </>
                )}
              </List>
            </>
          )}
        </>
      )}
    </Resource>
  );
}

function Connections({
  tools,
  prefs,
  onPreferencesChange,
}: {
  tools: Tools;
  prefs: S["Preferences"];
  onPreferencesChange: (prefs: S["Preferences"]) => void;
}) {
  const [saved, setSaved] = useState(false);
  function savePreferences(changes: S["PreferencesPatch"]) {
    tools.action(async () => {
      setSaved(false);
      const next = await tools.send<S["Preferences"]>(
        "/preferences",
        changes,
        "PATCH",
        prefs.version,
      );
      onPreferencesChange(next);
      setSaved(true);
    });
  }
  const [profiles, setProfiles] = useState<S["Profile"][]>();
  const [job, setJob] = useState<S["Job"]>();
  const [revisions, setRevisions] = useState<S["ReviewEvent"][]>([]);
  const [error, setError] = useState("");
  useEffect(() => {
    let stop = false,
      timer: number;
    async function load() {
      try {
        const page = await request<Page<S["Profile"]>>(
          "/profiles?platform=codeforces&status=active",
        );
        const active = page.items.filter((p) => p.access_mode === "public_api");
        if (stop) return;
        setProfiles(active);
        const id = active.find((p) => p.sync_id)?.sync_id;
        if (id) {
          setJob(await request<S["Job"]>("/jobs/" + id));
          if (!stop) timer = window.setTimeout(load, 3500);
        } else {
          if (job && !job.finished_at)
            setJob(await request<S["Job"]>("/jobs/" + job.id));
          const history = await request<S["ReviewEventPage"]>(
            "/reviews/history?source=codeforces&limit=5",
          );
          if (!stop) setRevisions(history.items);
        }
      } catch {
        if (!stop) setError("Unable to check sync status. Reload to retry.");
      }
    }
    void load();
    return () => {
      stop = true;
      clearTimeout(timer);
    };
  }, [job?.id, job?.status]);
  const pending = job && !job.finished_at;
  return (
    <>
      <h1>Settings</h1>
      <p className="page-intro">
        Manage your Codeforces connection and how reviews are recommended.
      </p>
      <section className="dashboard-card">
        <h2>Codeforces connection</h2>
        <p>
          Sync public submissions to update your review queue and topic
          practice.
        </p>
        {error && <p role="alert">{error}</p>}
        {profiles?.length === 0 && (
          <form
            className="panel"
            onSubmit={form((f) =>
              tools.action(async () => {
                const p = await tools.send<S["Profile"]>("/profiles", {
                  platform: "codeforces",
                  access_mode: "public_api",
                  handle: String(f.get("handle")).trim(),
                });
                setProfiles([p]);
                setJob(p.initial_sync_job ?? undefined);
              }),
            )}
          >
            <label>
              Codeforces handle
              <input name="handle" required maxLength={64} />
            </label>
            <button>Connect Codeforces</button>
          </form>
        )}
        {profiles?.map((p) => (
          <article key={p.id} className="record">
            <div>
              <h3>@{p.handle}</h3>
              <p>
                {p.rating !== null ? "Rating " + p.rating + " · " : ""}
                {p.last_success_at
                  ? "Last synced " + when(p.last_success_at)
                  : "Waiting for first sync"}
              </p>
              {["PROFILE_NOT_FOUND", "PROFILE_CHANGED"].includes(
                p.coverage.reason || "",
              ) && <p>Check your handle. Disconnect to correct it.</p>}
            </div>
            <div>
              <button
                disabled={!!pending}
                onClick={() =>
                  tools.action(async () =>
                    setJob(
                      await tools.send<S["Job"]>(
                        "/profiles/" + p.id + "/refresh",
                      ),
                    ),
                  )
                }
              >
                {pending ? "Syncing…" : "Fetch latest data"}
              </button>
              <button
                className="plain"
                onClick={() => {
                  if (
                    confirm(
                      "Disconnect this handle? Saved history will remain.",
                    )
                  )
                    tools.action(async () => {
                      await tools.send(
                        "/profiles/" + p.id,
                        undefined,
                        "DELETE",
                        p.version,
                      );
                      location.reload();
                    });
                }}
              >
                Disconnect
              </button>
            </div>
          </article>
        ))}
        {job && (
          <p role="status">
            {pending
              ? "Checking Codeforces submissions…"
              : job.status === "succeeded"
                ? "Sync complete. Your recommendations are up to date."
                : words(job.error?.code || job.status)}
          </p>
        )}
      </section>
      <DailyLimit
        key={prefs.daily_review_limit}
        value={prefs.daily_review_limit}
        save={(limit) => savePreferences({ daily_review_limit: limit })}
      />
      <MinimumRating
        key={prefs.minimum_problem_rating}
        value={prefs.minimum_problem_rating}
        save={(rating) => savePreferences({ minimum_problem_rating: rating })}
      />
      <Tuning prefs={prefs} save={savePreferences} />
      {saved && (
        <p role="status">
          Settings saved. Your review queue will reflect the changes.
        </p>
      )}
      <section className="dashboard-card">
        <h2>Automatic revisions</h2>
        <p>
          Re-solving a reviewed problem on Codeforces updates FSRS during sync.
          Grades are estimated from submission results.
        </p>
        {!revisions.length && <p>No automatic revisions recorded yet.</p>}
        {revisions.map((event) => (
          <article key={event.id} className="record">
            <div>
              <h3>{event.problem_title || "Codeforces problem"}</h3>
              <p>
                {when(event.reviewed_at)} · {words(event.grade)} (estimated) ·{" "}
                {event.failed_attempts ?? 0} failed attempts
              </p>
              <p>Next review {when(event.resulting_due_at)}</p>
            </div>
            <a href={"/review/" + event.session_id + "/result"}>
              View revision →
            </a>
          </article>
        ))}
      </section>
      <a href="/reviews">View today’s reviews →</a>
    </>
  );
}

function Coverage({ c }: { c: S["Coverage"] }) {
  return (
    <details>
      <summary>
        Data coverage ·{" "}
        {c.history_scope === "none"
          ? "No source history observed"
          : words(c.history_scope)}
      </summary>
      <p>
        Observed {when(c.observed_at)}
        <br />
        Recorded range · {when(c.history_from)} – {when(c.history_to)}
      </p>
      {Object.entries(c.fields).map(([k, v]) => (
        <span key={k} className="tag">
          {words(k)} · {v}
        </span>
      ))}
    </details>
  );
}
function Row({ row }: { row: S["ImportRow"] }) {
  return (
    <div className="fact">
      {row.row_number ? "Row " + row.row_number : "Observation"} ·{" "}
      {words(row.outcome)}{" "}
      {row.error && (
        <p>
          {words(row.error.code)} · {row.error.message}
        </p>
      )}{" "}
      {row.user_problem_id && (
        <a href={"/library/" + row.user_problem_id}>Open record →</a>
      )}
    </div>
  );
}
function Upload({ tools }: { tools: Tools }) {
  const [preview, set] = useState<S["ImportPreview"]>();
  return (
    <>
      <h1>Import practice history</h1>
      <p className="page-intro">
        Choose a file of your own submissions, preview the records, then import
        them.
      </p>
      <p>
        Choose a UTF-8 CSV or version 1 JSON file for one platform. Up to 10 MiB
        and 10,000 rows. Include only your own records. Never upload
        credentials.
      </p>
      <details>
        <summary>File examples</summary>
        <pre>
          {
            'external_id,title,status,topics\ntwo-sum,Two Sum,solved,"[""arrays""]"'
          }
        </pre>
        <pre>
          {JSON.stringify(
            {
              schema_version: 1,
              platform: "codechef",
              rows: [{ external_id: "FLOW001", status: "attempted" }],
            },
            null,
            2,
          )}
        </pre>
        <p>
          Use solved, attempted or unsolved. Supply an external ID, problem URL
          or title. Optional fields include solved_at, patterns, submission_id,
          submission_verdict, submission_time, language, source_code,
          approach_explanation and approach_code.
        </p>
      </details>
      <form
        onChange={() => set(undefined)}
        onSubmit={form((f) =>
          tools.action(async () => {
            const file = f.get("file") as File;
            if (file.size > 10485760)
              throw Error("Choose a file under 10 MiB.");
            const result = await tools.send<S["ImportPreview"]>(
              "/imports/preview",
              f,
            );
            set(result);
            history.replaceState(
              null,
              "",
              "/imports/preview/" + result.upload_id,
            );
          }),
        )}
      >
        <div className="grid">
          <Select name="platform" values={platforms} />
          <Select name="format" values={["csv", "json"]} />
        </div>
        <label>
          History file
          <input type="file" name="file" required accept=".csv,.json" />
        </label>
        <button>Preview file</button>
      </form>
      {preview ? (
        <section>
          <h2>Preview · {preview.platform}</h2>
          <p>Expires {when(preview.expires_at)}. Nothing has been added yet.</p>
          <p>
            {preview.totals.valid} valid of {preview.totals.rows} ·{" "}
            {preview.totals.invalid} invalid. Valid rows include{" "}
            {preview.totals.duplicates} duplicates and{" "}
            {preview.totals.needs_reconciliation} needing a link.
          </p>
          {preview.warnings.map((w) => (
            <p key={w}>{w}</p>
          ))}
          <button
            disabled={!preview.totals.valid}
            onClick={() =>
              tools.action(async () => {
                const j = await tools.send<S["Job"]>("/imports", {
                  upload_id: preview.upload_id,
                  apply_valid_rows: true,
                });
                location.replace("/imports/" + j.id);
              })
            }
          >
            Apply valid rows
          </button>
          <p>
            First {preview.sample_rows.length} rows · Applied means ready to
            import.
          </p>
          {preview.sample_rows.map((r) => (
            <Row key={r.row_key} row={r} />
          ))}
        </section>
      ) : (
        location.pathname.includes("/preview/") && (
          <p>For privacy, select the file again to rebuild this preview.</p>
        )
      )}
    </>
  );
}
function Run({
  r,
  tools,
  detail = false,
}: {
  r: S["ImportRun"];
  tools: Tools;
  detail?: boolean;
}) {
  const j = r.job,
    p = r.progress;
  const [outcome, set] = useState("");
  const command = (name: string) =>
    tools.action(async () => {
      await tools.send("/jobs/" + j.id + "/" + name);
      location.reload();
    });
  return (
    <>
      <small>
        {r.platform} · {words(r.input_kind)}
      </small>
      <h2>{words(j.status)}</h2>
      <p>
        {p.seen} seen · {p.applied} applied · {p.duplicates} duplicates ·{" "}
        {p.rejected} rejected · {p.seen - p.applied - p.duplicates - p.rejected}{" "}
        need linking
      </p>
      {j.error && (
        <p>
          {words(j.error.code)} · {j.error.message}
        </p>
      )}
      {j.status === "retry_wait" && (
        <p>Next attempt · {when(j.available_at)}</p>
      )}
      <Coverage c={r.coverage} />
      {detail ? (
        <>
          {j.poll_after_seconds && !j.cancel_requested_at && (
            <button onClick={() => command("cancel")}>Cancel job</button>
          )}
          {j.cancel_requested_at && !j.finished_at && (
            <p>Cancellation requested</p>
          )}
          {j.finished_at &&
            [
              "RETRY_LIMIT",
              "INTERNAL_TRANSIENT",
              "PROVIDER_UNAVAILABLE",
              "PROVIDER_RESPONSE_INVALID",
              "HISTORY_GAP",
            ].includes(j.error?.code || "") && (
              <button onClick={() => command("retry")}>Retry job</button>
            )}
          <a href="/library">View library →</a>
          <label>
            Row outcome
            <select value={outcome} onChange={(e) => set(e.target.value)}>
              <option value="">All</option>
              {["applied", "duplicate", "rejected", "needs_reconciliation"].map(
                (o) => (
                  <option key={o} value={o}>
                    {words(o)}
                  </option>
                ),
              )}
            </select>
          </label>
          <List<S["ImportRow"]>
            key={p.seen + outcome}
            url={
              "/imports/" +
              j.id +
              "/rows" +
              (outcome ? "?outcome=" + outcome : "")
            }
          >
            {(row) => <Row row={row} />}
          </List>
        </>
      ) : (
        <a href={"/imports/" + j.id}>View job and row results →</a>
      )}
    </>
  );
}
export default function Study({
  path,
  token,
  prefs,
  onPreferencesChange,
}: {
  path: string;
  token: string;
  prefs: S["Preferences"];
  onPreferencesChange: (prefs: S["Preferences"]) => void;
}) {
  const [error, fail] = useState(""),
    [busy, set] = useState(false);
  const key = useRef("");
  const tools: Tools = {
    action: async (work) => {
      if (busy) return;
      fail("");
      set(true);
      try {
        await work();
        key.current = "";
      } catch (e) {
        fail(String(e));
      } finally {
        set(false);
      }
    },
    send: async <T,>(
      url: string,
      body?: unknown,
      method = "POST",
      version?: number,
    ) => {
      const file = body instanceof FormData;
      const headers: Record<string, string> = { "X-CSRF-Token": token };
      if (!file) headers["Content-Type"] = "application/json";
      if (version) headers["If-Match"] = '"' + version + '"';
      if (method === "POST")
        headers["Idempotency-Key"] = key.current ||= crypto.randomUUID();
      try {
        return await request<T>(url, {
          method,
          headers,
          body: file ? body : JSON.stringify(body),
        });
      } catch (e) {
        if (!(e instanceof TypeError || e instanceof SyntaxError))
          key.current = "";
        throw e;
      }
    },
  };
  const [, area, id, tab] = path.split("/");
  return (
    <section className="study">
      {error && (
        <p className="warning" role="alert">
          {error}
        </p>
      )}
      <fieldset disabled={busy} onChange={() => (key.current = "")}>
        {area === "settings" ? (
          <Connections
            tools={tools}
            prefs={prefs}
            onPreferencesChange={onPreferencesChange}
          />
        ) : area === "library" ? (
          !id ? (
            <Library />
          ) : id === "new" ? (
            <>
              <h1>Add problem</h1>
              <ProblemForm tools={tools} />
            </>
          ) : (
            <Detail id={id} tab={tab} tools={tools} />
          )
        ) : !id ? (
          <>
            <small>Sources</small>
            <h1>Import history</h1>
            <p className="page-intro">
              Track the status of automatic syncs and uploaded history files.
            </p>
            <a className="primary" href="/imports/new">
              New import
            </a>
            <List<S["ImportRun"]> url="/imports">
              {(r) => <Run r={r} tools={tools} />}
            </List>
          </>
        ) : id === "new" || id === "preview" ? (
          <Upload tools={tools} />
        ) : (
          <>
            <h1>Import results</h1>
            <p className="page-intro">
              See what was added, skipped or needs attention.
            </p>
            <Resource<S["ImportRun"]>
              url={"/imports/" + id}
              poll={(r) => r.job.poll_after_seconds}
            >
              {(r) => <Run r={r} tools={tools} detail />}
            </Resource>
          </>
        )}
      </fieldset>
      {busy && <p role="status">Saving…</p>}
    </section>
  );
}
