SET LOCAL search_path TO dsa, pg_catalog;
CREATE TABLE jobs (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(), user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
    kind text NOT NULL CHECK(kind IN ('sync','bulk_import','export','account_delete')), logical_key text NOT NULL,
    status text NOT NULL DEFAULT 'queued' CHECK(status IN ('queued','running','retry_wait','succeeded','partial','failed','canceled')),
    attempt integer NOT NULL DEFAULT 0 CHECK(attempt>=0), max_attempts integer NOT NULL CHECK(max_attempts>0),
    available_at timestamptz NOT NULL DEFAULT now(), lease_expires_at timestamptz, lease_token uuid,
    cancel_requested_at timestamptz, started_at timestamptz, finished_at timestamptz,
    safe_error_code text, safe_error_detail text,
    created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(),
    version bigint NOT NULL DEFAULT 1 CHECK(version>0),
    UNIQUE(user_id,id), UNIQUE(user_id,kind,logical_key),
    CHECK(attempt<=max_attempts), CHECK((lease_token IS NULL)=(lease_expires_at IS NULL)),
    CHECK((status='running')=(lease_token IS NOT NULL)),
    CHECK((status IN ('succeeded','partial','failed','canceled'))=(finished_at IS NOT NULL))
);
CREATE TABLE import_uploads (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(), user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
    platform text NOT NULL CHECK(platform IN ('codeforces','leetcode','codechef')), format text NOT NULL CHECK(format IN ('csv','json')),
    content_digest bytea NOT NULL, artifact_ref text, byte_size bigint NOT NULL CHECK(byte_size>=0),
    row_count integer NOT NULL CHECK(row_count>=0), preview_summary jsonb NOT NULL, expires_at timestamptz NOT NULL,
    submitted_job_id uuid, created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(),
    version bigint NOT NULL DEFAULT 1 CHECK(version>0), UNIQUE(user_id,id), UNIQUE(user_id,id,platform),
    FOREIGN KEY(user_id,submitted_job_id) REFERENCES jobs(user_id,id) DEFERRABLE INITIALLY DEFERRED
);
CREATE TABLE import_runs (
    job_id uuid PRIMARY KEY, user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
    profile_id uuid, platform text NOT NULL CHECK(platform IN ('codeforces','leetcode','codechef')),
    input_kind text NOT NULL CHECK(input_kind IN ('automatic','manual_bulk')), profile_epoch bigint,
    upload_id uuid, checkpoint jsonb, coverage jsonb NOT NULL CHECK(jsonb_typeof(coverage)='object'),
    rows_seen bigint NOT NULL DEFAULT 0 CHECK(rows_seen>=0), rows_applied bigint NOT NULL DEFAULT 0 CHECK(rows_applied>=0),
    rows_duplicates bigint NOT NULL DEFAULT 0 CHECK(rows_duplicates>=0), rows_rejected bigint NOT NULL DEFAULT 0 CHECK(rows_rejected>=0),
    contract_version text NOT NULL, created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(),
    version bigint NOT NULL DEFAULT 1 CHECK(version>0), UNIQUE(user_id,job_id),
    FOREIGN KEY(user_id,job_id) REFERENCES jobs(user_id,id) DEFERRABLE INITIALLY DEFERRED,
    FOREIGN KEY(user_id,profile_id,platform) REFERENCES linked_profiles(user_id,id,platform) DEFERRABLE INITIALLY DEFERRED,
    FOREIGN KEY(user_id,upload_id,platform) REFERENCES import_uploads(user_id,id,platform) DEFERRABLE INITIALLY DEFERRED,
    CHECK(input_kind <> 'automatic' OR (profile_id IS NOT NULL AND profile_epoch IS NOT NULL AND profile_epoch>0 AND upload_id IS NULL)),
    CHECK(input_kind <> 'manual_bulk' OR (upload_id IS NOT NULL AND profile_epoch IS NULL)),
    CHECK(rows_applied+rows_duplicates+rows_rejected<=rows_seen)
);
CREATE TABLE import_row_results (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(), user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
    import_job_id uuid NOT NULL, row_key text NOT NULL, row_number integer CHECK(row_number>0),
    outcome text NOT NULL CHECK(outcome IN ('applied','duplicate','rejected','needs_reconciliation')),
    user_problem_id uuid, error_code text, safe_message text,
    created_at timestamptz NOT NULL DEFAULT now(), UNIQUE(user_id,id), UNIQUE(import_job_id,row_key),
    FOREIGN KEY(user_id,import_job_id) REFERENCES import_runs(user_id,job_id) DEFERRABLE INITIALLY DEFERRED,
    FOREIGN KEY(user_id,user_problem_id) REFERENCES user_problems(user_id,id) DEFERRABLE INITIALLY DEFERRED
);
ALTER TABLE source_records ADD FOREIGN KEY(user_id,import_run_id) REFERENCES import_runs(user_id,job_id) DEFERRABLE INITIALLY DEFERRED;
CREATE TABLE exports (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(), user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
    job_id uuid NOT NULL UNIQUE, format_version text NOT NULL, status text NOT NULL CHECK(status IN ('pending','ready','failed','expired')),
    artifact_ref text, sha256 bytea, byte_size bigint CHECK(byte_size>=0), expires_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(),
    version bigint NOT NULL DEFAULT 1 CHECK(version>0), UNIQUE(user_id,id),
    FOREIGN KEY(user_id,job_id) REFERENCES jobs(user_id,id) DEFERRABLE INITIALLY DEFERRED,
    CHECK(status <> 'ready' OR (artifact_ref IS NOT NULL AND sha256 IS NOT NULL AND byte_size IS NOT NULL AND expires_at IS NOT NULL))
);
CREATE TABLE deletion_requests (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(), user_id uuid NOT NULL UNIQUE REFERENCES users ON DELETE CASCADE,
    job_id uuid NOT NULL UNIQUE, requested_at timestamptz NOT NULL DEFAULT now(),
    status text NOT NULL CHECK(status IN ('pending','processing')), provider_cleanup_state text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(),
    version bigint NOT NULL DEFAULT 1 CHECK(version>0), UNIQUE(user_id,id),
    FOREIGN KEY(user_id,job_id) REFERENCES jobs(user_id,id) DEFERRABLE INITIALLY DEFERRED
);
CREATE TABLE deletion_receipts (
    request_id uuid PRIMARY KEY, token_digest bytea NOT NULL UNIQUE,
    status text NOT NULL CHECK(status IN ('accepted','processing','completed','expired')),
    expires_at timestamptz NOT NULL, created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE idempotency_records (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(), user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
    operation text NOT NULL, key text NOT NULL, request_hash bytea NOT NULL,
    response_status integer NOT NULL CHECK(response_status BETWEEN 100 AND 599),
    resource_ref jsonb, response_payload jsonb, expires_at timestamptz NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(), UNIQUE(user_id,id), UNIQUE(user_id,operation,key)
);
CREATE TABLE job_attempts (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(), user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
    job_id uuid NOT NULL, attempt integer NOT NULL CHECK(attempt>0), started_at timestamptz NOT NULL,
    ended_at timestamptz, outcome text, safe_error_code text, created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE(user_id,id), UNIQUE(job_id,attempt),
    FOREIGN KEY(user_id,job_id) REFERENCES jobs(user_id,id) DEFERRABLE INITIALLY DEFERRED,
    CHECK(ended_at IS NULL OR ended_at>=started_at)
);
CREATE TABLE job_actions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(), user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
    job_id uuid NOT NULL, action text NOT NULL CHECK(action IN ('retry','cancel')),
    created_at timestamptz NOT NULL DEFAULT now(), details jsonb NOT NULL DEFAULT '{}'::jsonb,
    UNIQUE(user_id,id), FOREIGN KEY(user_id,job_id) REFERENCES jobs(user_id,id) DEFERRABLE INITIALLY DEFERRED
);
-- Database-enforced single active sync slot; acquire and release in the enqueue/terminal transaction.
CREATE TABLE profile_sync_guards (
    user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE, profile_id uuid PRIMARY KEY,
    job_id uuid NOT NULL UNIQUE, acquired_at timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY(user_id,profile_id) REFERENCES linked_profiles(user_id,id) DEFERRABLE INITIALLY DEFERRED,
    FOREIGN KEY(user_id,job_id) REFERENCES import_runs(user_id,job_id) DEFERRABLE INITIALLY DEFERRED
);
CREATE INDEX job_available_idx ON jobs(available_at,id) WHERE status IN ('queued','retry_wait');
CREATE INDEX job_lease_idx ON jobs(lease_expires_at,id) WHERE status='running';
CREATE INDEX job_owner_idx ON jobs(user_id,created_at DESC,id DESC);
CREATE INDEX import_profile_idx ON import_runs(user_id,profile_id);
CREATE INDEX import_upload_idx ON import_runs(user_id,upload_id);
CREATE INDEX import_row_owner_idx ON import_row_results(user_id,import_job_id);
CREATE INDEX import_row_problem_idx ON import_row_results(user_id,user_problem_id);
CREATE INDEX source_import_idx ON source_records(user_id,import_run_id);
CREATE INDEX upload_expiry_idx ON import_uploads(expires_at);
CREATE INDEX export_expiry_idx ON exports(expires_at) WHERE status='ready';
CREATE INDEX receipt_expiry_idx ON deletion_receipts(expires_at);
CREATE INDEX idempotency_expiry_idx ON idempotency_records(expires_at);
CREATE INDEX job_attempt_owner_idx ON job_attempts(user_id,job_id);
CREATE INDEX job_action_owner_idx ON job_actions(user_id,job_id);
CREATE INDEX sync_guard_owner_idx ON profile_sync_guards(user_id,profile_id);
