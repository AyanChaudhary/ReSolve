import { useState } from "react";
import type { components } from "@/api/generated/schema";

type S = components["schemas"];
const defaults = {
  struggle_weight: 40,
  topic_weight: 35,
  difficulty_weight: 25,
};
type Weights = typeof defaults;
const labels = {
  struggle_weight: "Failed attempts",
  topic_weight: "Topic importance",
  difficulty_weight: "Difficulty",
};

export function Coverage({ queue }: { queue: S["DueProblemPage"] }) {
  const overall = queue.synced_total ?? 0;
  const overallReviewed = queue.reviewed_once ?? 0;
  const total = queue.eligible_total ?? overall;
  const count = queue.eligible_reviewed ?? overallReviewed;
  return (
    <section className="dashboard-card">
      <h2>Revision coverage</h2>
      <p>
        <strong>
          {count} of {total}
        </strong>{" "}
        eligible Codeforces problems reviewed at least once
        {total > 0 && " · " + ((100 * count) / total).toFixed(1) + "%"}
      </p>
      <progress
        aria-label="Problems reviewed at least once"
        value={count}
        max={total || 1}
        style={{ width: "100%" }}
      />
      <small>{total - count} awaiting a first review</small>
      {overall > total && (
        <p>
          <small>
            {overall - total} problems rated below{" "}
            {queue.minimum_problem_rating ?? 1200} excluded · Overall coverage{" "}
            {overallReviewed}/{overall}
          </small>
        </p>
      )}
    </section>
  );
}

export function DailyLimit({
  value,
  save,
}: {
  value: number;
  save: (limit: number) => void;
}) {
  const [draft, setDraft] = useState(String(value));
  const limit = Number(draft);
  const valid = Number.isInteger(limit) && limit >= 1 && limit <= 50;
  return (
    <section className="dashboard-card">
      <h2>Daily review limit</h2>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (valid) save(limit);
        }}
      >
        <label>
          Questions per day
          <input
            type="number"
            min={1}
            max={50}
            step={1}
            required
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
          />
        </label>
        <button disabled={!valid || value === limit}>Save limit</button>
      </form>
      <small>
        Changing your limit updates today’s remaining recommendations. With
        fewer than three slots, review categories rotate across study days.
      </small>
    </section>
  );
}

export function MinimumRating({
  value,
  save,
}: {
  value: number;
  save: (rating: number) => void;
}) {
  const [draft, setDraft] = useState(String(value));
  const rating = Number(draft);
  const valid =
    draft.trim() !== "" &&
    Number.isInteger(rating) &&
    rating >= 0 &&
    rating <= 100000;
  return (
    <section className="dashboard-card">
      <h2>Minimum problem rating</h2>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (valid) save(rating);
        }}
      >
        <label>
          Minimum Codeforces rating
          <input
            type="number"
            min={0}
            max={100000}
            step={1}
            required
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
          />
        </label>
        <button disabled={!valid || rating === value}>Save rating</button>
      </form>
      <small>
        Applies to recent solves, scheduled reviews, backlog and topic practice.
        Set 0 to include all ratings. Unrated problems remain eligible.
      </small>
    </section>
  );
}

function weightsOf(p: S["Preferences"]): Weights {
  return {
    struggle_weight: p.struggle_weight,
    topic_weight: p.topic_weight,
    difficulty_weight: p.difficulty_weight,
  };
}

export function Tuning({
  prefs,
  save,
}: {
  prefs: S["Preferences"];
  save: (weights: Weights) => void;
}) {
  const [weights, setWeights] = useState(weightsOf(prefs));
  const total = Object.values(weights).reduce((sum, v) => sum + v, 0);
  const keys = Object.keys(defaults) as (keyof Weights)[];
  return (
    <details className="dashboard-card">
      <summary>Tune backlog priorities</summary>
      <p>
        Adjust how each factor contributes to the priority score. Waiting adds
        half a point per overdue day.
      </p>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (total) save(weights);
        }}
      >
        {keys.map((key) => (
          <label key={key}>
            {labels[key]} · {weights[key]} (
            {total ? Math.round((100 * weights[key]) / total) : 0}%)
            <input
              type="range"
              min="0"
              max="100"
              value={weights[key]}
              onChange={(e) =>
                setWeights({ ...weights, [key]: Number(e.target.value) })
              }
            />
          </label>
        ))}
        {!total && <p role="alert">Choose at least one positive weight.</p>}
        <button disabled={!total || keys.every((k) => prefs[k] === weights[k])}>
          Save and rerank
        </button>
        <button
          type="button"
          className="plain"
          onClick={() => setWeights(defaults)}
        >
          Reset to defaults
        </button>
      </form>
    </details>
  );
}
