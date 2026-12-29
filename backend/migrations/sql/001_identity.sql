CREATE SCHEMA dsa;
SET LOCAL search_path TO dsa, pg_catalog;

CREATE FUNCTION current_user_id() RETURNS uuid
LANGUAGE sql STABLE SET search_path = pg_catalog
AS $$ SELECT NULLIF(current_setting('dsa.user_id', true), '')::uuid $$;

CREATE FUNCTION touch_updated_at() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog
AS $$ BEGIN NEW.updated_at := statement_timestamp(); RETURN NEW; END $$;

CREATE TABLE users (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    status text NOT NULL DEFAULT 'active' CHECK (status IN ('active','deleting')),
    email text, display_name text,
    activated_at timestamptz, deletion_requested_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    version bigint NOT NULL DEFAULT 1 CHECK (version > 0),
    CHECK ((status = 'deleting') = (deletion_requested_at IS NOT NULL))
);
CREATE TABLE identities (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
    issuer text NOT NULL, subject text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (issuer, subject), UNIQUE (user_id, id)
);
CREATE TABLE app_sessions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
    token_digest bytea NOT NULL UNIQUE, csrf_secret_digest bytea NOT NULL,
    expires_at timestamptz NOT NULL, revoked_at timestamptz, last_seen_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (user_id, id), CHECK (expires_at > created_at)
);
CREATE TABLE preferences (
    user_id uuid PRIMARY KEY REFERENCES users ON DELETE CASCADE,
    timezone text NOT NULL DEFAULT 'UTC',
    target_retention numeric(5,4) NOT NULL DEFAULT 0.9000 CHECK (target_retention > 0 AND target_retention < 1),
    study_budget_seconds integer NOT NULL DEFAULT 1800 CHECK (study_budget_seconds BETWEEN 60 AND 86400),
    beta_metrics_enabled boolean NOT NULL DEFAULT false,
    updated_at timestamptz NOT NULL DEFAULT now(),
    version bigint NOT NULL DEFAULT 1 CHECK (version > 0)
);
CREATE TABLE preference_changes (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
    changed_fields jsonb NOT NULL, previous_values jsonb NOT NULL, resulting_values jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE(user_id,id)
);
CREATE INDEX identities_owner_idx ON identities(user_id);
CREATE INDEX app_sessions_owner_expiry_idx ON app_sessions(user_id,expires_at);
CREATE INDEX app_sessions_expiry_idx ON app_sessions(expires_at);
CREATE INDEX preference_changes_owner_idx ON preference_changes(user_id,created_at DESC);
