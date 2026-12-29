SET LOCAL search_path TO dsa, pg_catalog;
CREATE TABLE linked_profiles (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
    platform text NOT NULL CHECK(platform IN ('codeforces','leetcode','codechef')),
    normalized_handle text NOT NULL, display_handle text NOT NULL,
    status text NOT NULL DEFAULT 'active' CHECK(status IN ('active','disconnected','reauthorization_required')),
    access_mode text NOT NULL CHECK(access_mode IN ('public_api','authorized','manual')),
    credential_ref text, credential_epoch bigint NOT NULL DEFAULT 1 CHECK(credential_epoch > 0),
    source_account_id text, last_attempt_at timestamptz, last_success_at timestamptz, next_sync_at timestamptz,
    checkpoint jsonb, coverage jsonb NOT NULL CHECK(jsonb_typeof(coverage)='object'), rating integer, rating_observed_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(),
    version bigint NOT NULL DEFAULT 1 CHECK(version > 0),
    UNIQUE(user_id,id), UNIQUE(user_id,platform,normalized_handle), UNIQUE(user_id,id,platform)
);
CREATE TABLE problem_identities (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    platform text NOT NULL CHECK(platform IN ('codeforces','leetcode','codechef')), external_id text NOT NULL CHECK(length(external_id)>0),
    created_at timestamptz NOT NULL DEFAULT now(), UNIQUE(platform,external_id), UNIQUE(id,platform)
);
CREATE TABLE canonical_fields (
    problem_id uuid NOT NULL REFERENCES problem_identities ON DELETE CASCADE,
    field text NOT NULL CHECK(field IN ('title','url','difficulty','topics','patterns')),
    value jsonb, availability text NOT NULL CHECK(availability IN ('observed','unavailable','unknown')),
    origin text NOT NULL, observed_at timestamptz NOT NULL, contract_version text NOT NULL,
    PRIMARY KEY(problem_id,field),
    CHECK(availability <> 'observed' OR (value IS NOT NULL AND value <> 'null'::jsonb)),
    CHECK(value IS NULL OR CASE field WHEN 'title' THEN jsonb_typeof(value)='string' WHEN 'url' THEN jsonb_typeof(value)='string' WHEN 'difficulty' THEN jsonb_typeof(value)='object' ELSE jsonb_typeof(value)='array' END)
);
CREATE TABLE user_problems (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
    problem_id uuid, platform text NOT NULL CHECK(platform IN ('codeforces','leetcode','codechef')),
    provisional_label text, status text NOT NULL CHECK(status IN ('solved','attempted','unsolved')),
    verification text NOT NULL CHECK(verification IN ('source_confirmed','user_asserted','unknown','conflicting')),
    first_solved_at timestamptz, solve_date_precision text CHECK(solve_date_precision IN ('date','instant')),
    solve_source_record_id uuid, user_asserted_status text CHECK(user_asserted_status IN ('solved','attempted','unsolved')),
    overrides jsonb NOT NULL DEFAULT '{}'::jsonb CHECK(jsonb_typeof(overrides)='object'),
    search_document tsvector NOT NULL DEFAULT ''::tsvector,
    merged_into_id uuid,
    created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(),
    version bigint NOT NULL DEFAULT 1 CHECK(version > 0),
    UNIQUE(user_id,id), UNIQUE(user_id,id,platform),
    FOREIGN KEY(problem_id,platform) REFERENCES problem_identities(id,platform),
    FOREIGN KEY(user_id,merged_into_id,platform) REFERENCES user_problems(user_id,id,platform) DEFERRABLE INITIALLY DEFERRED,
    CHECK(merged_into_id IS DISTINCT FROM id),
    CHECK(problem_id IS NOT NULL OR NULLIF(btrim(provisional_label),'') IS NOT NULL OR
          COALESCE(NULLIF(btrim(overrides->'url'->>'value'),''),NULLIF(btrim(overrides->'title'->>'value'),'')) IS NOT NULL),
    CHECK((first_solved_at IS NULL) = (solve_date_precision IS NULL))
);
CREATE TABLE source_records (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(), user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
    user_problem_id uuid NOT NULL, linked_profile_id uuid, import_run_id uuid,
    origin text NOT NULL CHECK(origin IN ('source','manual','bulk')), source_key text NOT NULL,
    facts jsonb NOT NULL CHECK(jsonb_typeof(facts)='object'), observed_at timestamptz NOT NULL,
    occurred_at timestamptz, contract_version text NOT NULL, created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE(user_id,id), UNIQUE(user_id,user_problem_id,id), UNIQUE(user_id,origin,source_key),
    FOREIGN KEY(user_id,user_problem_id) REFERENCES user_problems(user_id,id) DEFERRABLE INITIALLY DEFERRED,
    FOREIGN KEY(user_id,linked_profile_id) REFERENCES linked_profiles(user_id,id) DEFERRABLE INITIALLY DEFERRED
);
ALTER TABLE user_problems ADD CONSTRAINT solve_evidence_fk FOREIGN KEY(user_id,id,solve_source_record_id)
    REFERENCES source_records(user_id,user_problem_id,id) DEFERRABLE INITIALLY DEFERRED;
CREATE TABLE submissions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(), user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
    user_problem_id uuid NOT NULL, linked_profile_id uuid, platform text NOT NULL CHECK(platform IN ('codeforces','leetcode','codechef')),
    external_submission_id text, dedup_key text NOT NULL, verdict text, submitted_at timestamptz,
    language text, source_code text, origin text NOT NULL CHECK(origin IN ('source','manual','bulk')),
    verification text NOT NULL CHECK(verification IN ('source_confirmed','user_asserted','unknown','conflicting')),
    field_provenance jsonb NOT NULL CHECK(jsonb_typeof(field_provenance)='object'),
    created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(),
    version bigint NOT NULL DEFAULT 1 CHECK(version > 0),
    UNIQUE(user_id,id), UNIQUE(user_id,platform,dedup_key),
    FOREIGN KEY(user_id,user_problem_id,platform) REFERENCES user_problems(user_id,id,platform) DEFERRABLE INITIALLY DEFERRED,
    FOREIGN KEY(user_id,linked_profile_id,platform) REFERENCES linked_profiles(user_id,id,platform) DEFERRABLE INITIALLY DEFERRED
);
CREATE TABLE approaches (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(), user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
    user_problem_id uuid NOT NULL, kind text NOT NULL CHECK(kind IN ('original','alternative')), label text NOT NULL,
    explanation text, code text, language text, time_complexity text, space_complexity text, observations text, mistakes text, edge_cases text,
    created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(),
    version bigint NOT NULL DEFAULT 1 CHECK(version > 0), UNIQUE(user_id,id),
    FOREIGN KEY(user_id,user_problem_id) REFERENCES user_problems(user_id,id) DEFERRABLE INITIALLY DEFERRED
);
CREATE UNIQUE INDEX user_problem_identity_live_uq ON user_problems(user_id,problem_id) WHERE problem_id IS NOT NULL AND merged_into_id IS NULL;
CREATE UNIQUE INDEX approach_original_uq ON approaches(user_id,user_problem_id) WHERE kind='original';
CREATE INDEX library_status_idx ON user_problems(user_id,status,verification,id) WHERE merged_into_id IS NULL;
CREATE INDEX library_updated_idx ON user_problems(user_id,updated_at DESC,id DESC) WHERE merged_into_id IS NULL;
CREATE INDEX library_platform_idx ON user_problems(user_id,platform,status,id) WHERE merged_into_id IS NULL;
CREATE INDEX library_search_idx ON user_problems USING gin(search_document);
CREATE INDEX library_identity_idx ON user_problems(problem_id);
CREATE INDEX library_alias_idx ON user_problems(user_id,merged_into_id);
CREATE INDEX profile_sync_idx ON linked_profiles(next_sync_at,id) WHERE status='active';
CREATE INDEX sources_problem_idx ON source_records(user_id,user_problem_id,observed_at DESC,id);
CREATE INDEX sources_profile_idx ON source_records(user_id,linked_profile_id);
CREATE INDEX submissions_problem_idx ON submissions(user_id,user_problem_id,submitted_at DESC,id DESC);
CREATE INDEX submissions_profile_idx ON submissions(user_id,linked_profile_id);
CREATE INDEX approaches_problem_idx ON approaches(user_id,user_problem_id);
