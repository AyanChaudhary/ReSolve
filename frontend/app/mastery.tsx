"use client";
import { HiddenValue } from "./hidden-value";
import { useState, useEffect, type FormEvent } from "react";
import type { components } from "@/api/generated/schema";
type S = components["schemas"];
type Summary = S["LearningSummary"];
type Skill = S["LearningSkill"];
type Tools = {
  section: string;
  api: <T>(url: string, body?: object, version?: number) => Promise<T>;
  run: (work: () => Promise<void>) => void;
};
const sections = [
  ["", "Overview"],
  ["practice", "Practice"],
  ["library", "Library skills"],
  ["graph", "Skill graph"],
  ["journal", "Mistakes"],
  ["interview", "Interview"],
  ["insights", "Weekly report"],
  ["history", "Attempts"],
  ["coach", "AI coach"],
];
const sectionDescriptions: Record<string, string> = {
  "": "See how well you understand each skill and where to practice next.",
  practice:
    "Revisit solved Codeforces problems and practise similar questions by topic.",
  library: "Match your existing problems to the skills they exercise.",
  graph:
    "Explore the prerequisite skills and related problems for each concept.",
  journal:
    "Keep track of mistakes, what you learned and how to avoid repeating them.",
  interview:
    "Set a target date and focus your practice on the skills you need.",
  insights:
    "Understand your weekly progress, review schedule and practice habits.",
  history:
    "Revisit the results and reasoning behind your previous skill assessments.",
  coach:
    "Get feedback on your own solution or discover related skills using local AI.",
};
const dimensions: Record<string, string> = {
  I: "Independent solving",
  R: "Recall",
  U: "Unseen transfer",
  E: "Efficiency",
  T: "Active time",
};
const submit =
  (fn: (data: FormData) => void) => (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    fn(new FormData(e.currentTarget));
  };
const rate = (a = 0, b = 0) =>
  b ? Math.round((a * 100) / b) + "% (" + a + "/" + b + ")" : "No evidence";
function Metric({ name, value }: { name: string; value: string | number }) {
  return (
    <div className="metric">
      <small>{name}</small>
      <strong>{value}</strong>
    </div>
  );
}

function Components({ values }: { values: Record<string, number> }) {
  return (
    <div>
      {Object.entries(dimensions).map(([key, label]) => (
        <span className="tag" key={key}>
          {label} · {values[key] ?? "—"}
        </span>
      ))}
    </div>
  );
}
export default function Mastery({ section, api, run }: Tools) {
  const [data, set] = useState<Summary>(),
    [topic, setTopic] = useState(""),
    [selection, select] = useState(""),
    [search, filter] = useState(""),
    [limit, expand] = useState(25),
    [msg, tell] = useState(""),
    [result, show] = useState<S["LocalFeedback"]>(),
    [purpose, choose] = useState("analysis"),
    [consented, consent] = useState(false);
  async function load() {
    const next = await api<Summary>("/mastery/summary");
    set(next);
    if (section === "library" && location.hash) {
      const entry = next.library.find((x) => x.id === location.hash.slice(1));
      if (entry) filter(entry.title);
    }
  }
  useEffect(() => {
    run(load);
  }, []);
  const active = data?.active;
  if (!data) return null;
  const { skills, history, library, plan, goal, weeks, mistakes } = data;
  const node = (s: string) => skills.find((x) => x.slug === s)!;
  const focus =
    skills.find((x) => x.slug === selection) ||
    node(data.ranked[0]) ||
    skills[0];
  const save = (action: string, body: object, go?: string) =>
    run(async () => {
      tell("");
      await api("/mastery/" + action, body, data.version);
      if (go) {
        location.replace("/mastery/" + go);
        return;
      }
      await load();
      tell("Saved. Your progress is up to date.");
    });
  const test = (n: Skill) =>
    active ? (
      <a href="/mastery/practice">Resume assessment →</a>
    ) : n.remaining ? (
      <button onClick={() => save("start", { skill: n.slug }, "practice")}>
        Test {n.slug}
      </button>
    ) : (
      <p>All available variations seen.</p>
    );
  const options = skills.map((n) => <option key={n.slug}>{n.slug}</option>);
  const picker = (
    <label>
      Focus skill
      <select value={focus.slug} onChange={(e) => select(e.target.value)}>
        {options}
      </select>
    </label>
  );
  const checks = (selected: string[]) => (
    <div className="skillChecks">
      {skills.map((n) => (
        <label key={n.slug}>
          <input
            name="skills"
            value={n.slug}
            type="checkbox"
            defaultChecked={selected.includes(n.slug)}
          />
          {n.slug}
        </label>
      ))}
    </div>
  );
  const details = (n: Skill) => (
    <>
      <small>
        {n.domain} · {n.level}
      </small>
      <h2>{n.slug}</h2>
      <p>{n.objective}</p>
      <div className="metrics">
        <Metric name="Mastery" value={n.score ?? "Pending"} />
        <Metric name="Confidence" value={n.confidence + "%"} />
        <Metric name="Different problem types" value={n.families} />
      </div>
      <Components values={n.components} />
      <p>
        {n.coverage}% assessment coverage · {n.exposure} related library records
        · {n.transfer} successful unfamiliar assessments
      </p>
      {n.gaps.length > 0 && <p>Still needed · {n.gaps.join(" · ")}</p>}
      {n.level === "Advanced" && (
        <p>
          Mastered requires at least 90 points, 75% confidence, recent
          independent transfer across two families and sufficient breadth.
        </p>
      )}
      {test(n)}
    </>
  );
  const problemName = (pid: string) =>
    library.find((p) => p.id === pid)?.title || "Library problem";
  const solved = library.filter(
    (x) =>
      x.synced &&
      x.status === "solved" &&
      x.due_at &&
      x.recommendable !== false,
  );
  const tags = [...new Set(solved.flatMap((x) => x.tags ?? []))].sort();
  const matches = (x: (typeof library)[number], skill: string) =>
    x.skill === skill ||
    x.tags?.some(
      (t) =>
        t.toLowerCase() === skill.toLowerCase() ||
        (skill === "Dynamic programming" && t === "dp"),
    );
  const suggested =
    data.ranked.find((s) => solved.some((x) => matches(x, s))) ||
    solved.find((x) => x.skill)?.skill ||
    "";
  const chosen =
    topic ||
    (suggested
      ? "skill:" + suggested
      : tags.length
        ? "tag:" + tags[0]
        : "skill:" + focus.slug);
  const label = chosen.slice(chosen.indexOf(":") + 1);
  const pool = solved.filter((x) =>
    chosen.startsWith("tag:") ? x.tags?.includes(label) : matches(x, label),
  );
  const due = (x: (typeof library)[number]) =>
    Date.parse(x.due_at || "") <= Date.now();
  pool.sort(
    (a, b) =>
      Number(due(b)) - Number(due(a)) ||
      (b.solved_at || "").localeCompare(a.solved_at || ""),
  );
  const anchor = pool[0];
  const overlap = (x: typeof anchor) =>
    x.tags?.filter((t) => anchor.tags?.includes(t)) ?? [];
  const gap = (x: typeof anchor) =>
    x.rating && anchor.rating
      ? Math.abs(Number(x.rating) - Number(anchor.rating))
      : Infinity;
  const similar = pool
    .slice(1)
    .sort(
      (a, b) =>
        overlap(b).length - overlap(a).length ||
        gap(a) - gap(b) ||
        Number(due(b)) - Number(due(a)),
    )
    .slice(0, 3);
  const problemCard = (x: typeof anchor) => (
    <article className="record" key={x.id}>
      <div>
        <strong>{x.title}</strong>
        <p>
          {x.rating ? (
            <>
              Rating{" "}
              <HiddenValue
                key={chosen}
                label="rating"
                value={String(x.rating)}
              />
              {" · "}
            </>
          ) : null}
          {x === anchor
            ? due(x)
              ? "Due for recall"
              : "Early practice"
            : "Shared topics · " + overlap(x).join(", ")}
        </p>
      </div>
      <a href={"/reviews?problem=" + x.id}>Practice →</a>
    </article>
  );
  const latest = weeks[0];
  const open = mistakes.filter((m) => !m.resolved);
  return (
    <div className="mastery">
      <small>Mastery · {data.today}</small>
      <h1>{sections.find((x) => x[0] === section)?.[1]}</h1>
      <p className="page-intro">{sectionDescriptions[section]}</p>
      {msg && <p role="status">{msg}</p>}
      {active && section !== "practice" && (
        <a href="/mastery/practice">Continue your open assessment →</a>
      )}
      {section === "" && (
        <>
          <div className="metrics">
            <Metric
              name="Skills assessed"
              value={
                skills.filter((x) => x.score !== null).length +
                " / " +
                skills.length
              }
            />
            <Metric name="Open mistakes" value={open.length} />
            <Metric
              name="This week"
              value={(latest.attempts || 0) + " attempts"}
            />
          </div>
          {goal && (
            <a href="/mastery/interview">
              {goal.role} ·{" "}
              {goal.days < 0 ? "Date passed" : goal.days + " days left"}
            </a>
          )}
          <p>
            Solves show experience. Independent attempts, recall and unfamiliar
            variations provide evidence of mastery.
          </p>
          <a href="/mastery/library">
            Review mappings for {library.length} library problems →
          </a>
          <section className="panel skill-focus">
            <h2>Explore a skill</h2>
            {picker}
            {details(focus)}
          </section>
          <h2>Domains</h2>
          <p>
            Domain scores average the skills once every skill in that domain has
            been assessed.
          </p>
          <div className="domain-grid">
            {data.domains.map((d) => (
              <article key={d.name}>
                <strong>{d.name}</strong> · {d.assessed}/{d.total} assessed ·{" "}
                {d.score ?? "Pending"}
              </article>
            ))}
          </div>
          <h2>Skill coverage</h2>
          <div className="skill-grid">
            {skills.map((n) => (
              <article key={n.slug}>
                <div className="record">
                  <strong>{n.slug}</strong>
                  <span>
                    {n.level} · {n.score ?? "—"}
                  </span>
                </div>
                <meter
                  aria-label={n.slug + " evidence coverage"}
                  min={0}
                  max={100}
                  value={n.coverage}
                />
                <small>{n.coverage}% evidence coverage</small>
              </article>
            ))}
          </div>
        </>
      )}
      {section === "practice" && (
        <section className="panel">
          <label>
            Skill or Codeforces topic
            <select value={chosen} onChange={(e) => setTopic(e.target.value)}>
              <optgroup label="Skills">
                {skills.map((n) => (
                  <option key={n.slug} value={"skill:" + n.slug}>
                    {n.slug}
                  </option>
                ))}
              </optgroup>
              <optgroup label="Codeforces topics">
                {tags.map((t) => (
                  <option key={t} value={"tag:" + t}>
                    {t}
                  </option>
                ))}
              </optgroup>
            </select>
          </label>
          {anchor ? (
            <>
              <h2>Revisit a solve</h2>
              <p>
                Due problems come first, starting with your most recent solve in{" "}
                {label}.
              </p>
              {problemCard(anchor)}
              {!!similar.length && (
                <>
                  <h2>Similar solves</h2>
                  <p>
                    Ranked by shared topics, then by how close their ratings are
                    to {anchor.title}.
                  </p>
                  {similar.map(problemCard)}
                </>
              )}
            </>
          ) : (
            <p>
              No eligible synced solves for this skill yet.{" "}
              <a href="/settings/connections">Check Codeforces</a>
            </p>
          )}
        </section>
      )}
      {section === "library" && (
        <>
          <p>
            Check the approach you actually used. Mapping a problem includes its
            recall history. Record only a new independent derivation as
            practice.
          </p>
          <a href="/imports">Import your history →</a>
          <label>
            Find a problem
            <input value={search} onChange={(e) => filter(e.target.value)} />
          </label>
          {library
            .filter((x) => x.title.toLowerCase().includes(search.toLowerCase()))
            .slice(0, limit)
            .map((x) => (
              <article id={x.id} key={x.id}>
                <small>
                  {x.platform} · {x.status}
                </small>
                <h2>
                  <a href={"/library/" + x.id}>{x.title}</a>
                </h2>
                <form
                  onSubmit={submit((f) =>
                    save("map", { problem: x.id, skill: f.get("skill") }),
                  )}
                >
                  <label>
                    {x.confirmed ? "Confirmed" : "Suggested"} skill
                    <select name="skill" defaultValue={x.skill || ""} required>
                      <option value="">Choose a skill</option>
                      {options}
                    </select>
                  </label>
                  <button>Save mapping</button>
                </form>
                {x.skill && (
                  <details>
                    <summary>Record independent practice</summary>
                    <form
                      key={data.version}
                      onSubmit={submit((f) =>
                        save(
                          "practice",
                          {
                            problem: x.id,
                            skill: x.skill,
                            note: f.get("note"),
                            independent: Number(f.get("independent")),
                          },
                          "history",
                        ),
                      )}
                    >
                      <label>
                        First attempt before help
                        <select name="independent" required defaultValue="">
                          <option value="">Select outcome</option>
                          <option value="1">Solved independently</option>
                          <option value=".6">
                            Correct reasoning, incomplete code
                          </option>
                          <option value=".25">Partial reasoning</option>
                          <option value="0">Unable to solve</option>
                        </select>
                      </label>
                      <label>
                        Reasoning
                        <textarea required name="note" maxLength={2000} />
                      </label>
                      <button>Record attempt</button>
                    </form>
                  </details>
                )}
              </article>
            ))}
        </>
      )}
      {section === "library" &&
        library.filter((x) =>
          x.title.toLowerCase().includes(search.toLowerCase()),
        ).length > limit && (
          <button onClick={() => expand(limit + 25)}>Show more problems</button>
        )}
      {section === "graph" && (
        <>
          {picker}
          <div className="graph">
            {focus.prerequisite && (
              <>
                <button onClick={() => select(focus.prerequisite!)}>
                  {focus.prerequisite}
                </button>
                <small>↓ prerequisite for</small>
              </>
            )}
            <div className="panel">{details(focus)}</div>
            {skills.some((x) => x.prerequisite === focus.slug) && (
              <small>↓ unlocks</small>
            )}
            <div>
              {skills
                .filter((x) => x.prerequisite === focus.slug)
                .map((n) => (
                  <button key={n.slug} onClick={() => select(n.slug)}>
                    {n.slug} · {n.level}
                  </button>
                ))}
            </div>
          </div>
          <h2>Related library problems</h2>
          {library
            .filter((x) => x.skill === focus.slug)
            .map((p) => (
              <div key={p.id}>
                <a href={"/library/" + p.id}>{p.title}</a>
              </div>
            ))}
          <a href="/mastery/library">Map a problem →</a>
        </>
      )}
      {section === "journal" && (
        <>
          <div className="panel">
            <h2>Log a mistake</h2>
            <form
              key={data.version}
              onSubmit={submit((f) =>
                save(
                  "mistake",
                  Object.fromEntries([...f].filter(([, v]) => v)),
                ),
              )}
            >
              <label>
                Problem (optional)
                <select name="problem">
                  <option value="">General observation</option>
                  {library.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.title}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Skill
                <select name="skill" defaultValue={focus.slug}>
                  {options}
                </select>
              </label>
              <label>
                Category
                <select name="category">
                  {[
                    "Reasoning",
                    "Implementation",
                    "Complexity",
                    "Edge case",
                    "Time management",
                  ].map((x) => (
                    <option key={x}>{x}</option>
                  ))}
                </select>
              </label>
              <label>
                What went wrong?
                <textarea name="note" required maxLength={2000} />
              </label>
              <label>
                What will you check next time?
                <textarea name="fix" required maxLength={2000} />
              </label>
              <button>Log mistake</button>
            </form>
          </div>
          <h2>Patterns to revisit</h2>
          {[...new Set(open.map((m) => m.category))].map((s) => (
            <span className="tag" key={s}>
              {s} · {open.filter((m) => m.category === s).length}
            </span>
          ))}
          {mistakes.map((m) => (
            <article key={m.id}>
              <small>
                {m.date} · {m.skill} · {m.category}
              </small>
              {m.problem && (
                <div>
                  <a href={"/library/" + m.problem}>{problemName(m.problem)}</a>
                </div>
              )}
              <p>{m.note}</p>
              <strong>{m.fix}</strong>
              <div>
                {m.resolved ? (
                  "Resolved"
                ) : (
                  <button onClick={() => save("resolve", { id: m.id })}>
                    Mark resolved
                  </button>
                )}
              </div>
            </article>
          ))}
        </>
      )}
      {section === "interview" && (
        <>
          {goal && (
            <section className="panel">
              <small>{goal.role}</small>
              <h2>
                {goal.days >= 0
                  ? goal.days + " days left"
                  : "Interview date passed"}
              </h2>
              <p>
                {latest.attempts || 0} of {goal.weekly} weekly attempts ·{" "}
                {goal.deadline}
              </p>
              {goal.skills.map((s) => (
                <article key={s}>
                  <strong>
                    {s} · {node(s).level}
                  </strong>
                  <p>{node(s).gaps.join(" · ")}</p>
                  {test(node(s))}
                </article>
              ))}
            </section>
          )}
          <form
            onSubmit={submit((f) =>
              save("goal", {
                role: f.get("role"),
                deadline: f.get("deadline"),
                weekly: Number(f.get("weekly")),
                skills: f.getAll("skills"),
              }),
            )}
          >
            <label>
              Target role
              <input
                name="role"
                maxLength={80}
                required
                defaultValue={goal?.role}
              />
            </label>
            <label>
              Interview date
              <input
                type="date"
                required
                min={data.today}
                name="deadline"
                defaultValue={goal?.deadline}
              />
            </label>
            <label>
              Weekly attempt target
              <input
                type="number"
                name="weekly"
                min={1}
                max={100}
                required
                defaultValue={goal?.weekly || 3}
              />
            </label>
            <h2>Target skills</h2>
            {checks(goal?.skills || [focus.slug])}
            <button>Save interview goal</button>
          </form>
        </>
      )}
      {section === "insights" && (
        <>
          <h2>Next seven days</h2>
          <p>
            Scheduled reviews including the backlog today. Future grades will
            change these counts.
          </p>
          <div className="forecast">
            {data.forecast.map((d) => (
              <div key={d.date}>
                <small>{d.date.slice(5)}</small>
                <strong>{d.count}</strong>
                {Math.floor(d.budget / 60)} min
              </div>
            ))}
          </div>
          <h2>Mastery changes</h2>
          {skills
            .filter((x) => x.score !== null || x.previous !== null)
            .map((x) => (
              <p key={x.slug}>
                {x.slug} · {x.previous ?? "Pending"} → {x.score ?? "Pending"}
              </p>
            ))}
          <p>
            Compared with seven days ago using current mappings. Pending skills
            need more evidence.
          </p>
          {data.metrics && (
            <section className="panel">
              <h2>Optional beta metrics</h2>
              <p>
                First 24 hours ·{" "}
                {data.metrics.activated
                  ? "Activated"
                  : "No graded review recorded"}{" "}
                · Week four ·{" "}
                {data.metrics.retained === null
                  ? "Window still open"
                  : data.metrics.retained
                    ? "Returned"
                    : "No reviews"}
              </p>
              <p>
                Last 28 days · independent due recall{" "}
                {rate(data.metrics.recalled, data.metrics.eligible)} · feedback
                coverage {rate(data.metrics.responded, data.metrics.eligible)} ·{" "}
                {data.metrics.hints} assisted
              </p>
              <p>
                Median time for independent recall ·{" "}
                {data.metrics.median === null
                  ? "No timing"
                  : data.metrics.median + " seconds"}
              </p>
              <p>
                Successful syncs ·{" "}
                {rate(data.metrics.successful, data.metrics.syncs)}
              </p>
              <a href="/settings/privacy">Manage optional metrics</a>
            </section>
          )}
          <h2>Last 12 weeks</h2>
          <p>
            Recorded history only. Provider coverage may be incomplete.{" "}
            {data.unknownDates} solves have no date. Weeks begin Monday.
          </p>
          <p>
            Coverage · {skills.filter((s) => s.score !== null).length} of{" "}
            {skills.length} skills assessed.
          </p>
          {data.ranked[0] && (
            <a href="/mastery/practice">
              Next · {data.ranked[0]} — {node(data.ranked[0]).why[0]} →
            </a>
          )}
          {weeks.map((w) => (
            <article key={w.start}>
              <small>Week of {w.start}</small>
              <h3>
                {w.reviews || 0} reviews · {w.attempts || 0} attempts ·{" "}
                {Math.round((w.seconds || 0) / 60)} min logged
              </h3>
              <p>
                {w.solves || 0} new solves · {w.confirmed || 0} source-confirmed
                · {w.skips || 0} reviews skipped
              </p>
              <p>Independent due recall · {rate(w.recalled, w.due)}</p>
              <p>Unseen transfer · {rate(w.passed, w.novel)}</p>
            </article>
          ))}
        </>
      )}
      {section === "history" && (
        <>
          {!history.length && (
            <a href="/mastery/practice">Try an assessment →</a>
          )}
          {history.map((h) => (
            <article key={h.id}>
              <small>
                {h.date} · {h.skill} ·{" "}
                {h.withdrawn
                  ? "Withdrawn"
                  : h.assisted
                    ? "Assisted"
                    : h.kind === "skip"
                      ? "Skipped"
                      : "Self-reported"}
              </small>
              <h2>{h.title}</h2>
              {h.why && <p>Why this task · {h.why.join(" · ")}</p>}
              <pre>{h.note}</pre>
              {h.answer && <p>Reference strategy · {h.answer}</p>}
              <Components
                values={Object.fromEntries(
                  Object.entries(h.values).map(([k, v]) => [
                    k,
                    Math.round(v * 100),
                  ]),
                )}
              />
              {h.kind !== "skip" && !h.withdrawn && (
                <button
                  className="plain"
                  onClick={() => save("withdraw", { id: h.id })}
                >
                  Exclude from mastery
                </button>
              )}
            </article>
          ))}
        </>
      )}
      {section === "coach" && !active && (
        <>
          <p>
            Use local models on this Mac. Only the text below goes to Ollama.
            Exclude credentials and personal data. Responses are temporary and
            never change grades.
          </p>
          <form
            key={purpose}
            onSubmit={submit((f) =>
              run(async () => {
                consent(false);
                show(undefined);
                show(
                  await api<S["LocalFeedback"]>("/intelligence", {
                    purpose,
                    text: f.get("text"),
                    consent: f.has("consent"),
                  }),
                );
              }),
            )}
          >
            <label>
              Task
              <select
                value={purpose}
                onChange={(e) => {
                  consent(false);
                  choose(e.target.value);
                  show(undefined);
                }}
              >
                <option value="analysis">Analyze my solution · Qwen3 4B</option>
                <option value="similarity">Find related skills · MiniLM</option>
              </select>
            </label>
            <label>
              {purpose === "analysis"
                ? "Your own code and intended behavior"
                : "Describe the technique or problem"}
              <textarea
                name="text"
                rows={8}
                maxLength={purpose === "analysis" ? 4000 : 500}
                required
              />
            </label>
            <label>
              <input
                type="checkbox"
                name="consent"
                checked={consented}
                onChange={(e) => consent(e.target.checked)}
                required
              />{" "}
              Allow this local analysis once.
            </label>
            <button>Run local model</button>
          </form>
          {result && (
            <section className="panel">
              <small>{result.model} · Verify suggestions yourself</small>
              {Object.entries(result.feedback).map(([k, v]) => (
                <article key={k}>
                  <strong>{k.replaceAll("_", " ")}</strong>
                  <p>{v}</p>
                </article>
              ))}
              {result.model.startsWith("qwen") && library.length > 0 && (
                <details>
                  <summary>Correct and save to my notebook</summary>
                  <form
                    onSubmit={submit((f) =>
                      run(async () => {
                        const pid = f.get("problem");
                        await api("/problems/" + pid + "/approaches", {
                          label: "Reviewed analysis",
                          kind: "alternative",
                          explanation: f.get("explanation"),
                        });
                        location.replace("/library/" + pid + "/approaches");
                      }),
                    )}
                  >
                    <label>
                      Problem
                      <select name="problem" required defaultValue="">
                        <option value="">Choose problem</option>
                        {library.map((p) => (
                          <option key={p.id} value={p.id}>
                            {p.title}
                          </option>
                        ))}
                      </select>
                    </label>
                    <label>
                      My reviewed notes
                      <textarea
                        rows={10}
                        name="explanation"
                        required
                        defaultValue={Object.entries(result.feedback)
                          .map(([k, v]) => k + " — " + v)
                          .join("\n")}
                      />
                    </label>
                    <button>Save reviewed notes</button>
                  </form>
                </details>
              )}
              {result.matches.map((m) => (
                <article key={m.skill}>
                  <strong>
                    {m.skill} · similarity {m.similarity}
                  </strong>
                  <p>{node(m.skill).objective}</p>
                  <p>{node(m.skill).why.join(" · ")}</p>
                  {data.suggestions
                    .filter(
                      (id) =>
                        library.find((p) => p.id === id)?.skill === m.skill,
                    )
                    .map((id) => (
                      <div key={id}>
                        <a href={"/library/" + id}>{problemName(id)}</a>
                      </div>
                    ))}
                  {test(node(m.skill))}
                </article>
              ))}
              <button className="plain" onClick={() => show(undefined)}>
                Clear results
              </button>
            </section>
          )}
        </>
      )}
    </div>
  );
}
