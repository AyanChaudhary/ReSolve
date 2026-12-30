# ReSolve

**Turn coding practice into lasting problem-solving skills.**

ReSolve is a full-stack DSA learning workspace that turns your competitive programming history into a personalized revision queue. It combines spaced repetition, explainable backlog prioritization, daily planning and evidence-based skill mastery to help you retain what you learn and apply it to unfamiliar problems.

![Python · FastAPI](https://img.shields.io/badge/Python-FastAPI-009688?logo=fastapi&logoColor=white) ![TypeScript · Next.js](https://img.shields.io/badge/TypeScript-Next.js-000000?logo=nextdotjs&logoColor=white) ![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-4169E1?logo=postgresql&logoColor=white) ![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)

## Application screenshots

Screenshots from the running application using a fictional Codeforces history and a local demo account.

### Today dashboard

![Today dashboard showing the daily review target, revision coverage and weekly activity](docs/screenshots/dashboard.png)

### Adaptive review queue

![Review queue with recent solves, scheduled FSRS reviews, backlog coverage and priority explanations](docs/screenshots/review-queue.png)

### Focused recall and grading

![Focused review with recall prompt, private scratchpad, optional hints and grading controls](docs/screenshots/focused-review.png)

### Practice by topic

![Topic-based practice with an anchor problem and related solves](docs/screenshots/practice.png)

<details>
<summary>Review settings</summary>

![Codeforces connection, daily cap, rating threshold and backlog settings](docs/screenshots/settings.png)

</details>

<details>
<summary>Mobile workspace</summary>

<img src="docs/screenshots/mobile-dashboard.png" width="320" alt="ReSolve dashboard on a mobile screen">

</details>

## Features

- **Codeforces synchronization** — connect an authorized handle and fetch public submissions, retain accepted solves, and identify questions worth revisiting.
- **Adaptive revision queue** — use FSRS to schedule future reviews and balance due reviews, recent solves and older backlog questions within a configurable daily limit and minimum rating.
- **Focused review sessions** — choose quick recall, deep recall or full implementation, then grade how well you recalled the solution. Eligible new Codeforces acceptances can also update previously reviewed cards automatically.
- **Practice by topic** — select a skill or Codeforces tag, revisit a solved problem and discover related problems ranked by topic overlap and rating proximity.
- **Progress dashboard** — visualize daily review slots, backlog coverage, weekly study activity and yearly activity history.
- **Review settings** — adjust the weights for struggle, topic importance and relative difficulty, the minimum problem rating and the daily review cap.

The repository also contains the broader learning system: a unified multi-platform library, CSV/JSON import jobs, time-budgeted study planning, evidence-based concept mastery, skill graph, original practice assessments, mistake journal and an optional local Ollama coach. These components remain implemented in the codebase. The current streamlined web navigation exposes Today, Review queue, Practice and Settings.

## How it works

```mermaid
flowchart TD
    A[Codeforces sync / CSV / JSON / manual entry] --> B[Normalize and reconcile problem records]
    B --> C[Personal problem library]
    C --> D[FSRS schedule and backlog ranking]
    D --> E[Daily review queue and study plan]
    E --> F[Recall or implementation session]
    F --> G[Grade and record review evidence]
    G --> D
    G --> H[Concept mastery projection]
    C --> H
    I[Independent practice and unseen variations] --> H
    H --> J[Skill recommendations and practice]
    J --> I
```

### 1. Ingest practice history

The backend normalizes imported records around platform-specific problem identifiers and preserves the provenance of solve dates, metadata and submissions. Imports are previewed before a background job applies valid rows. Duplicate records can be reconciled without losing their review history.

### 2. Decide what to revisit

The [FSRS scheduler](backend/app/retention.py) tracks each eligible problem's memory state and next due date. The default desired retention is 90%. After each Again, Hard, Good or Easy grade, it uses the FSRS card state to compute the next review interval. Imported solves use estimated initial states until the learner supplies recall evidence.

The daily queue currently selects eligible accepted submissions from actively linked public Codeforces accounts. For backlog problems, [the ranking engine](backend/app/backlog.py) combines three configurable components.

| Component | Signal |
| --- | --- |
| Struggle | Judged failures before first accepted submission |
| Topic importance | Core DSA topics and the learner's smoothed retry rate for that topic |
| Difficulty | Problem rating relative to the learner's median solved rating |

Waiting time adds a small priority bonus. A configurable minimum rating and daily slot limit constrain the queue. The selector balances urgent scheduled reviews, recently accepted problems, priority-ranked older problems and coverage of the oldest unreviewed problems. When synchronization detects an eligible new acceptance for an already-reviewed problem, it records a Good grade for a clean solve or Hard if there were judged failures since the previous review.

### 3. Plan and review

The optional, broader [planning engine](backend/app/planning.py) fits work into the learner's study budget using estimated durations. Review mode adapts to past grades and problem difficulty.

| Review mode | Task | Estimated duration |
| --- | --- | --- |
| Quick recall | Recall the approach and complexity | 2–3 min |
| Deep recall | Derive the invariant, algorithm and edge cases | 5–10 min |
| Full implementation | Reimplement and test from scratch | 15–30 min |

Hints and notes are hidden until the learner chooses to reveal them. Grading atomically persists the review, updates the schedule and completes the corresponding planned item.

### 4. Measure mastery and recommend practice

The [mastery engine](backend/app/mastery.py) projects a score from five weighted evidence components.

| Evidence | Weight |
| --- | ---: |
| Independent solving | 30% |
| Delayed recall | 25% |
| Unseen transfer | 25% |
| Efficiency | 10% |
| Active time | 10% |

Evidence decays with age, repeated samples from the same problem family are capped, and confidence reflects diversity and coverage. A skill needs recent independent work, recall and evidence from at least three distinct problem families before a mastery level is assigned. Skill gaps, prerequisites and goals inform practice recommendations.

The curated assessment bank contains 48 original prompts across 12 skills. Assessments are self-reported, and revealing help affects independent credit. The optional AI coach provides suggestions using local Qwen and MiniLM models.

## Architecture

```mermaid
flowchart LR
    U[Browser / PWA] --> N[Next.js frontend and API gateway]
    N --> F[FastAPI API]
    N --> V[Protected sync endpoint]
    V --> F
    F --> P[(PostgreSQL)]
    F --> A[Auth0 / local login]
    F --> O[Optional local Ollama]
    W[Background workers] --> P
    W --> C[Codeforces API]
    W --> S[Artifact storage]
```

| Layer | Technology |
| --- | --- |
| Frontend | Next.js, React, TypeScript, PWA |
| API | FastAPI, Python, OpenAPI and generated TypeScript client |
| Database | PostgreSQL, SQLAlchemy, Alembic migrations, row-level security |
| Scheduling | Py-FSRS, deterministic review planning and backlog ranking |
| Identity | Auth0, server-side sessions, CSRF and tenant isolation |
| Background jobs | PostgreSQL-backed import, synchronization, export and deletion workers |
| Infrastructure | Docker Compose locally, hosted backend entrypoint, protected scheduled sync |
| Optional AI | Ollama, Qwen 3 4B, all-MiniLM |

## Run locally

Install Docker with Compose v2.24+ and OpenSSL. From the repository root, initialize secrets once and start the containers.

```bash
sh infra/scripts/local-env.sh
docker compose --env-file .env.local up -d --build --wait
curl -fsS http://localhost:3000/health/ready
```

Open [http://localhost:3000](http://localhost:3000). For a fresh local checkout without Auth0, enable `LOCAL_DEMO_LOGIN=true` in the ignored `.env.local`, then restart Compose. Choose **Open local demo account** for example data. To create a private local workspace, run `sh infra/scripts/personal-key.sh` before starting Compose and use your generated `.env.personal-key` at sign-in. Keep these files private.

On macOS with Colima, you can also run `sh "Start ReSolve.command"` to start the dedicated local stack. If you use that profile directly, set `DOCKER_CONTEXT=colima-dsa` first.

### Connect practice history

Open **Settings** and connect your authorized Codeforces handle to fill the current review queue. The repository also includes CSV templates for the underlying bulk import API.

| Platform | Example | Identity |
| --- | --- | --- |
| Codeforces | [CSV](examples/codeforces.csv) | Contest ID and problem index, e.g. `100:A` |
| LeetCode | [CSV](examples/leetcode.csv) | Problem slug |
| CodeChef | [CSV](examples/codechef.csv) | Problem code |

Imports support one platform per UTF-8 CSV or version 1 JSON file, up to 10 MiB and 10,000 rows. Replace the examples with your own permitted practice records.

### Verification

```bash
sh infra/scripts/verify.sh
npm --prefix frontend ci
npm --prefix frontend run generate -- --check
npm --prefix frontend run typecheck
```

The optional [browser suite](infra/scripts/browser-check.sh) requires Playwright, WebKit and axe-core. The [CI workflow](.github/workflows/verify.yml) documents the test dependencies. The [OpenAPI contract](api/openapi.json) defines the API and the [migration history](backend/migrations/README.md) describes the database evolution.

## Repository structure

```text
frontend/       Next.js application, PWA, API gateway and generated client
backend/        FastAPI services, learning engines, migrations and tests
api/            Canonical OpenAPI specification
infra/          Docker verification, deployment configuration and operations
examples/       Sample practice history files
docs/           Application screenshots
```

## Further reading

- [Product requirements](PRD.md) and [system architecture](HLD.md)
- [Retention engine](RETENTION_ENGINE.md), [daily planning design](DAILY_PLANNING_ENGINE.md) and [concept mastery design](CONCEPT_MASTERY_ENGINE.md)
- [Platform integrations](PLATFORM_INTEGRATIONS.md) and [database/API design](DATABASE_API_DESIGN.md)
- [Local development report](LOCAL_DEVELOPMENT.md) and [operations runbook](infra/OPERATIONS.md)
- [Historical public beta readiness assessment](MVP_PRODUCTION_READINESS.md)

ReSolve is under active development. The public beta readiness assessment records outstanding validation and operational gates for a broader release.
