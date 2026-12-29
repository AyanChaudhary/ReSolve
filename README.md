# DSA Mastery Platform

The local MVP includes account controls, a unified library, imports and workers, Py-FSRS reviews, time-budgeted plans, progress and the Study Workspace PWA. **Public beta is blocked.** See [production readiness](MVP_PRODUCTION_READINESS.md), [operations](infra/OPERATIONS.md) and the [security](SECURITY_M2.md), [integration](CHAT_13_HANDOFF.md), [retention](CHAT_14_HANDOFF.md), [planner](CHAT_15_HANDOFF.md), [frontend](CHAT_16_HANDOFF.md), [verification](CHAT_17_HANDOFF.md) and [deployment](CHAT_18_HANDOFF.md) handoffs. The current local revision is `007_mastery`. The [local development report](LOCAL_DEVELOPMENT.md) supersedes the earlier handoffs for the local stack.

## Personal use on this Mac

Open [the sign-in page](http://localhost:3000/sign-in). Use **Open private workspace** for personal imports. From this project folder, copy your generated key with `pbcopy < .env.personal-key`, then paste it into the password field. Keep that file private. **Open local demo account** is shared by anyone using the same local app. Use sample data there.

Double-click [Start DSA.command](Start%20DSA.command) after a restart or run `sh "Start DSA.command"`. It starts the dedicated Colima profile if needed, uses the existing database volume, starts a loopback Ollama server when available and checks the app. It does not fetch model weights. Use `docker compose --env-file .env.local up -d --build --wait` after source edits.

### Bring your own practice history

Use [New import](http://localhost:3000/imports/new) for your authorized records. Choose one platform and UTF-8 CSV or v1 JSON. Preview before applying. The upload limit is 10 MiB and 10,000 rows per file. Use your own downloaded or manually compiled records in the [documented layout](PLATFORM_INTEGRATIONS.md#6-manual-and-bulk-import-contract-v1). The importer does not assume every provider archive already has that layout.

| Source | CSV example | Identity to use |
|---|---|---|
| LeetCode | [Template](examples/leetcode.csv) | Problem slug, not the numeric display ID |
| Codeforces | [Template](examples/codeforces.csv) | Contest number and index such as `100:A` |
| CodeChef | [Template](examples/codechef.csv) | Problem code |

Replace the example rows before importing. You can omit a date that you do not know. Leave credentials, cookies and third-party source code out. Public Codeforces sync is a separate explicit connection for authorized handles only. No LeetCode or CodeChef credential or scraping workflow is needed. Manual imports are learner assertions.

1. Set [timezone and daily budget](http://localhost:3000/settings/preferences) before importing date-only solves. Review [problem mappings](http://localhost:3000/mastery/library) after import.
2. [Plan your day](http://localhost:3000/plan), grade a due recall, and open [Practice](http://localhost:3000/mastery/practice) for a fresh variation. The weekly calendar sets defaults for new days. Zero minutes marks a rest day.
3. Use [Mastery](http://localhost:3000/mastery) to check evidence coverage. A score needs independent work and recall, enough support and three distinct families. Imported solve status alone is insufficient. Tests are self-assessed. Run your own code separately. Mark familiar variants or help accurately. Revealing a strategy locks out later independent credit.
4. Log a [mistake](http://localhost:3000/mastery/journal), set an [interview goal](http://localhost:3000/mastery/interview), and inspect the [skill graph](http://localhost:3000/mastery/graph), [attempts](http://localhost:3000/mastery/history) and [weekly report](http://localhost:3000/mastery/insights).
5. [AI coach](http://localhost:3000/mastery/coach) uses Ollama on this Mac via Colima. The selected models are `qwen3:4b` and `all-minilm`. No cloud API key is used. With Ollama running, `ollama list` checks availability. On a fresh Mac download those two models using `ollama pull qwen3:4b` and `ollama pull all-minilm`. Send only code you own or have permission to process. Suggestions are temporary unless you review and save notes. Never rely on the model to certify correctness.

## Run locally

Use Docker with Compose v2.24+ and OpenSSL. Run commands from the repository root. On this Mac, start the dedicated Colima profile if stopped with `colima start --profile dsa --activate=false` and select it for this terminal with `export DOCKER_CONTEXT=colima-dsa`.

```sh
sh infra/scripts/local-env.sh
docker compose --env-file .env.local up --build -d --wait
curl -fsS http://localhost:3000/health/ready
```

For an existing Chat 11 checkout, substitute `sh infra/scripts/upgrade-local-keys.sh` for the first command. Configure the development Auth0 tenant as described in the handoff for interactive login. With no issuer, local login is disabled unless the optional demo mode below is enabled. Verification uses a synthetic issuer in a separate project. Run the first command once per fresh checkout. It creates a private, ignored `.env.local` from [.env.example](.env.example) with random hex passwords and refuses to overwrite it. Keep it paired with the PostgreSQL volume. Provisioning creates missing logins and preserves existing passwords. Use synthetic data in the shared demo.

For a personal local demo without an Auth0 tenant, add `LOCAL_DEMO_LOGIN=true` to the ignored `.env.local` and restart Compose. Choose **Open local demo account** to use a shared synthetic learner on this Mac. This option is off by default and requires the exact localhost origin, local environment and no configured Auth0 issuer. The normal session, CSRF and tenant checks still apply. Run `sh infra/scripts/personal-key.sh` once before starting Compose to generate the separate private key on a new checkout. Hosted registration and recovery require Auth0. Disable the demo before configuring a real identity provider. The local key grants access to one personal account. Store it securely.

Open [the workspace](http://localhost:3000), [library](http://localhost:3000/library), [imports](http://localhost:3000/imports) or [connections](http://localhost:3000/settings/connections). Public Codeforces connections in the development stack make real API calls. Use only authorized test handles. Manual profiles and imports make no outbound provider requests. Only the web service and PostgreSQL (127.0.0.1 port 5433) bind to the host. The provision and migrate containers exit successfully before the API starts. The migration owner runs the [existing Alembic chain](backend/migrations/README.md) and grants the API group read access to the revision table. Runtime logins inherit one service group each.

```sh
docker compose --env-file .env.local ps -a
docker compose --env-file .env.local down
```

The named database volume persists across restarts. Repeat the up command after changes.

## Verify

After the initial build, run `sh infra/scripts/verify.sh`. It uses a separate Compose project with no published ports, starts at revision 004 with synthetic data, upgrades through 005 and 006 to 007, runs the rollback-only RLS and review checks, signed OIDC, session, account, gateway and worker tests including mocked Codeforces transport, lease recovery, import replay and tenant isolation, repeats migration and exercises outage recovery. Cleanup removes the test project's volume.

Use Node 24.24.0 for local frontend development. Regenerate from [the canonical OpenAPI document](api/openapi.json) with `npm --prefix frontend run generate`. These commands check the generated types and strict TypeScript.

```sh
npm --prefix frontend ci
npm --prefix frontend run generate -- --check
npm --prefix frontend run typecheck
```

The backend image uses Python 3.13.18 and installs [locked packages](backend/requirements.lock) with hash verification. To update the lock after editing [pyproject.toml](backend/pyproject.toml), run the uv command recorded at the top of the lockfile.

The optional [browser suite](infra/scripts/browser-check.sh) uses a separate test project, a short-lived local TLS certificate, Playwright 1.66.1 with WebKit and axe-core 4.11.1 and loopback ports 3313 and 3314. Set `NODE_PATH` to the directory containing Playwright when installed separately. Run `sh infra/scripts/browser-check.sh` after building both images. The suite uses the signed synthetic issuer fixture and exercises the real bulk worker.

## Learning flow and extended verification

After sign-in, add a solved problem or import an authorized file. Open [Today](http://localhost:3000/today), generate a plan, review an item and grade it. Open [progress](http://localhost:3000/progress) or [history](http://localhost:3000/reviews/history) to check the outcome. The [queue](http://localhost:3000/reviews) also supports ad hoc work. Early practice changes future scheduling. An early start is excluded from eligible due recall. Manual edits and regeneration leave FSRS timestamps unchanged. Only the generic offline page enters Cache Storage.

Run these from the repository root with the local Docker context after building. Each database script creates its own project. The load test creates half a million synthetic records and takes several minutes.

```sh
sh infra/scripts/verify.sh
sh infra/scripts/browser-check.sh
sh infra/scripts/staging-check.sh
sh infra/scripts/restore-drill.sh
sh infra/scripts/beta-load.sh
python3 infra/test_blueprint.py
docker build -t dsa-ops:local infra/ops
docker run --network none --rm -i dsa-ops:local python - < infra/scripts/backup-check.py
sh infra/scripts/scan.sh dsa-backend:local dsa-mastery-web:latest dsa-ops:local
```

The scan deliberately returns a failing status for high or critical advisories. Use the [candidate workflow](.github/workflows/verify.yml) for the dependency and WebKit setup. The staging check simulates private TLS on a local network. Actual external staging requires the provisioning and approval steps in the runbook.
