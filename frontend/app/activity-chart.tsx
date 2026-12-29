import { useEffect, useState, useRef } from "react";

type ActivityDay = {
  date: string;
  recorded_solves: number;
  graded_reviews: number;
};

export function ActivityChart({ days }: { days: ActivityDay[] }) {
  const { events, tooltip } = useDayTooltip();
  const peak = Math.max(
    1,
    ...days.flatMap((day) => [day.recorded_solves, day.graded_reviews]),
  );
  return (
    <div className="activity-chart">
      {tooltip}
      <div className="chart-legend">
        <span>
          <i className="solves-key" /> Problems solved
        </span>
        <span>
          <i className="reviews-key" /> Reviews completed
        </span>
      </div>
      <div className="chart-scroll">
        <div
          className="chart-columns"
          role="group"
          aria-label="Recorded daily activity"
        >
          {days.map((day) => (
            <div
              className="chart-column"
              key={day.date}
              tabIndex={0}
              {...events(day)}
            >
              <div className="chart-bars" aria-hidden="true">
                <span
                  className="chart-bar solves-key"
                  style={{ height: (day.recorded_solves / peak) * 100 + "%" }}
                />
                <span
                  className="chart-bar reviews-key"
                  style={{ height: (day.graded_reviews / peak) * 100 + "%" }}
                />
              </div>
              <small>
                {new Date(day.date + "T12:00:00").toLocaleDateString(
                  undefined,
                  { month: "short", day: "numeric" },
                )}
              </small>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export function TopicBars({
  topics,
}: {
  topics: { topic: string; recorded_solved_count: number }[];
}) {
  const peak = Math.max(
    1,
    ...topics.map((topic) => topic.recorded_solved_count),
  );
  return (
    <div className="topic-bars">
      {[...topics]
        .sort((a, b) => b.recorded_solved_count - a.recorded_solved_count)
        .map((topic) => (
          <div className="topic-row" key={topic.topic}>
            <span>{topic.topic}</span>
            <meter
              min={0}
              max={peak}
              value={topic.recorded_solved_count}
              aria-label={topic.topic + " solved problems"}
            />
            <strong>{topic.recorded_solved_count}</strong>
          </div>
        ))}
    </div>
  );
}

const dateLabel = new Intl.DateTimeFormat(undefined, {
  weekday: "short",
  month: "short",
  day: "numeric",
  year: "numeric",
  timeZone: "UTC",
});

function useDayTooltip() {
  const [tip, setTip] = useState<{
    day: ActivityDay;
    left: number;
    top: number;
  } | null>(null);
  useEffect(() => {
    if (!tip) return;
    const close = () => setTip(null);
    const escape = (e: KeyboardEvent) => {
      if (e.key === "Escape") close();
    };
    window.addEventListener("scroll", close, true);
    window.addEventListener("resize", close);
    window.addEventListener("keydown", escape);
    window.addEventListener("pointerdown", close);
    return () => {
      window.removeEventListener("scroll", close, true);
      window.removeEventListener("resize", close);
      window.removeEventListener("keydown", escape);
      window.removeEventListener("pointerdown", close);
    };
  }, [tip]);
  function events(day: ActivityDay) {
    function show(e: React.SyntheticEvent<HTMLElement>) {
      const r = e.currentTarget.getBoundingClientRect();
      setTip({
        day,
        left: Math.max(110, Math.min(innerWidth - 110, r.left + r.width / 2)),
        top: r.top > 90 ? r.top - 80 : r.top + 28,
      });
    }
    return {
      "aria-label":
        dateLabel.format(new Date(day.date)) +
        ", " +
        day.recorded_solves +
        " solved, " +
        day.graded_reviews +
        " reviews",
      onMouseEnter: show,
      onClick: show,
      onFocus: show,
      onBlur: () => setTip(null),
      onMouseLeave: () => setTip(null),
    };
  }
  return {
    events,
    tooltip: tip && (
      <div
        className="activity-tip"
        aria-hidden="true"
        style={{ top: tip.top, left: tip.left }}
      >
        <strong>{dateLabel.format(new Date(tip.day.date))}</strong>
        <div>
          <span>{tip.day.recorded_solves} solved</span>
          <span>{tip.day.graded_reviews} reviewed</span>
        </div>
      </div>
    ),
  };
}

function level(d: ActivityDay) {
  const n = d.recorded_solves + d.graded_reviews;
  return n === 0 ? 0 : n <= 2 ? 1 : n <= 5 ? 2 : n <= 9 ? 3 : 4;
}

export function ActivityHeatmap({
  visible,
  today,
  timezone,
  api,
}: {
  today: string;
  visible: boolean;
  timezone: string;
  api: <T>(path: string) => Promise<T>;
}) {
  const [days, setDays] = useState<ActivityDay[]>([]);
  const [failed, setFailed] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const [active, setActive] = useState(364);
  const scroll = useRef<HTMLDivElement>(null);
  const { events, tooltip } = useDayTooltip();
  useEffect(() => {
    let cancelled = false;
    const offset = (n: number) =>
      new Date(Date.parse(today) + n * 86400000).toISOString().slice(0, 10);
    async function load() {
      setFailed(false);
      const history: ActivityDay[] = [];
      // Activity ranges are inclusive and limited to 90 days per request.
      for (let start = -364; start <= 0; start += 90) {
        const end = Math.min(0, start + 89);
        const page = await api<{ buckets: ActivityDay[] }>(
          "/progress/activity?from=" + offset(start) + "&to=" + offset(end),
        );
        if (cancelled) return;
        history.push(...page.buckets);
      }
      setDays(history);
    }
    load().catch(() => {
      if (!cancelled) setFailed(true);
    });
    return () => {
      cancelled = true;
    };
  }, [today, timezone, attempt]);
  useEffect(() => {
    if (visible && scroll.current) scroll.current.scrollLeft = scroll.current.scrollWidth;
  }, [days, visible]);
  const pad = days.length ? (new Date(days[0].date).getUTCDay() + 6) % 7 : 0;
  const columns = Math.ceil((days.length + pad) / 7);
  return (
    <div className="heatmap">
      {tooltip}
      {failed ? (
        <p>
          Activity unavailable.{" "}
          <button
            type="button"
            className="plain"
            onClick={() => setAttempt((x) => x + 1)}
          >
            Retry
          </button>
        </p>
      ) : !days.length ? (
        <p>Loading activity…</p>
      ) : (
        <>
          <p>
            {days.reduce((n, d) => n + d.recorded_solves, 0)} first solves ·{" "}
            {days.reduce((n, d) => n + d.graded_reviews, 0)} reviews ·{" "}
            {days.filter((d) => level(d) > 0).length} active days
          </p>
          <div className="heat-layout">
            <div className="weekday-labels" aria-hidden="true">
              <span>Mon</span>
              <span>Wed</span>
              <span>Fri</span>
              <span>Sun</span>
            </div>
            <div className="heat-scroll" ref={scroll}>
              <div
                className="heat-grid"
                role="group"
                aria-label="Daily activity. Use arrow keys to explore."
                style={{ gridTemplateColumns: "repeat(" + columns + ",1fr)" }}
              >
                {days.map((d, i) => {
                  const col = Math.floor((i + pad) / 7) + 1;
                  const date = new Date(d.date);
                  return (
                    <div key={d.date} style={{ display: "contents" }}>
                      {date.getUTCDate() === 1 && col <= columns - 2 && (
                        <span
                          className="month-label"
                          style={{ gridColumn: col + " / span 3", gridRow: 1 }}
                        >
                          {date.toLocaleDateString(undefined, {
                            month: "short",
                            timeZone: "UTC",
                          })}
                        </span>
                      )}
                      <button
                        type="button"
                        className="heat-day"
                        data-level={level(d)}
                        style={{
                          gridColumn: col,
                          gridRow: 2 + ((i + pad) % 7),
                        }}
                        tabIndex={active === i ? 0 : -1}
                        {...events(d)}
                        onKeyDown={(e) => {
                          const delta: Record<string, number> = {
                            ArrowUp: -1,
                            ArrowDown: 1,
                            ArrowLeft: -7,
                            ArrowRight: 7,
                          };
                          if (!(e.key in delta)) return;
                          e.preventDefault();
                          const next = i + delta[e.key];
                          const target =
                            scroll.current?.querySelectorAll<HTMLButtonElement>(
                              ".heat-day",
                            )[next];
                          if (target) {
                            setActive(next);
                            target.focus();
                          }
                        }}
                      />
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
          <div className="heat-footer">
            <span>First solves + graded reviews · {timezone}</span>
            <div
              className="heat-key"
              aria-label="Daily activity levels: 0, 1–2, 3–5, 6–9, 10 or more"
            >
              Less{" "}
              {[0, 1, 2, 3, 4].map((n) => (
                <i key={n} data-level={n} />
              ))}{" "}
              More
            </div>
          </div>
        </>
      )}
    </div>
  );
}
