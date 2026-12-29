SET LOCAL search_path TO dsa, pg_catalog;

-- Role provisioning is intentionally separate from schema ownership.
-- Fail closed if the required NOLOGIN group roles have not been provisioned.
DO $$
DECLARE role_name text;
BEGIN
    FOREACH role_name IN ARRAY ARRAY['dsa_api','dsa_worker','dsa_identity','dsa_dispatch','dsa_deletion'] LOOP
        IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname=role_name AND NOT rolsuper AND NOT rolbypassrls) THEN
            RAISE EXCEPTION 'Missing or unsafe application group role: %', role_name;
        END IF;
    END LOOP;
END $$;

REVOKE ALL ON SCHEMA dsa FROM PUBLIC;
GRANT USAGE ON SCHEMA dsa TO dsa_api,dsa_worker,dsa_identity,dsa_dispatch,dsa_deletion;
REVOKE ALL ON FUNCTION current_user_id() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION current_user_id() TO dsa_api,dsa_worker,dsa_identity,dsa_dispatch,dsa_deletion;

DO $$
DECLARE table_name text;
BEGIN
    FOREACH table_name IN ARRAY ARRAY[
        'users','identities','app_sessions','preferences','preference_changes',
        'linked_profiles','user_problems','source_records','submissions','approaches',
        'revision_states','daily_plans','plan_items','review_sessions','assistance_events',
        'review_events','schedule_changes','due_work_occurrences','jobs','import_uploads',
        'import_runs','import_row_results','exports','deletion_requests','idempotency_records',
        'job_attempts','job_actions','profile_sync_guards'
    ] LOOP
        EXECUTE format('ALTER TABLE dsa.%I ENABLE ROW LEVEL SECURITY',table_name);
        EXECUTE format('ALTER TABLE dsa.%I FORCE ROW LEVEL SECURITY',table_name);
        IF table_name='users' THEN
            EXECUTE 'CREATE POLICY tenant_scope ON dsa.users USING (id=dsa.current_user_id()) WITH CHECK (id=dsa.current_user_id())';
        ELSE
            EXECUTE format('CREATE POLICY tenant_scope ON dsa.%I USING (user_id=dsa.current_user_id()) WITH CHECK (user_id=dsa.current_user_id())',table_name);
        END IF;
    END LOOP;

    FOREACH table_name IN ARRAY ARRAY[
        'users','preferences','linked_profiles','user_problems','submissions','approaches',
        'revision_states','daily_plans','plan_items','review_sessions','jobs','import_uploads',
        'import_runs','exports','deletion_requests'
    ] LOOP
        EXECUTE format('CREATE TRIGGER touch_updated_at BEFORE UPDATE ON dsa.%I FOR EACH ROW EXECUTE FUNCTION dsa.touch_updated_at()',table_name);
    END LOOP;
END $$;

-- Auth-only lookup privileges use a separately isolated database login.
CREATE POLICY identity_lookup ON identities FOR SELECT TO dsa_identity USING (true);
CREATE POLICY session_lookup ON app_sessions FOR SELECT TO dsa_identity USING (true);
GRANT SELECT,INSERT ON identities TO dsa_identity;
GRANT SELECT,INSERT,UPDATE ON app_sessions TO dsa_identity;
GRANT SELECT,INSERT,UPDATE ON users,preferences TO dsa_identity;

-- Dispatch discovery is isolated from private learning records. Tenant-scoped work
-- must be performed with dsa_worker and a fresh transaction-local user context.
CREATE POLICY dispatch_jobs ON jobs FOR SELECT TO dsa_dispatch USING (true);
CREATE POLICY dispatch_claim ON jobs FOR UPDATE TO dsa_dispatch USING (true) WITH CHECK (true);
CREATE POLICY dispatch_profiles ON linked_profiles FOR SELECT TO dsa_dispatch USING (true);
GRANT SELECT (id,user_id,kind,status,attempt,max_attempts,available_at,lease_expires_at,lease_token,cancel_requested_at,started_at,finished_at,version) ON jobs TO dsa_dispatch;
GRANT UPDATE (status,attempt,available_at,lease_expires_at,lease_token,started_at,finished_at,safe_error_code,safe_error_detail,version) ON jobs TO dsa_dispatch;
GRANT SELECT (id,user_id,platform,status,access_mode,next_sync_at) ON linked_profiles TO dsa_dispatch;
GRANT SELECT,INSERT,UPDATE ON job_attempts TO dsa_worker;

GRANT SELECT ON users,preferences,preference_changes,linked_profiles,user_problems,source_records,submissions,approaches,
    revision_states,daily_plans,plan_items,review_sessions,assistance_events,review_events,schedule_changes,due_work_occurrences,
    jobs,import_uploads,import_runs,import_row_results,exports,deletion_requests,idempotency_records,job_attempts,job_actions,profile_sync_guards
    TO dsa_api,dsa_worker;
GRANT SELECT ON problem_identities,canonical_fields,scheduler_configs TO dsa_api,dsa_worker;
GRANT INSERT,UPDATE ON problem_identities,canonical_fields TO dsa_worker;
GRANT INSERT ON problem_identities TO dsa_api;
GRANT INSERT ON scheduler_configs TO dsa_api,dsa_worker;
GRANT UPDATE ON users,preferences TO dsa_api,dsa_worker;
GRANT INSERT ON preference_changes,source_records,assistance_events,review_events,schedule_changes,job_actions TO dsa_api,dsa_worker;
GRANT INSERT,UPDATE ON linked_profiles,user_problems,submissions,approaches,revision_states,daily_plans,plan_items,
    review_sessions,due_work_occurrences,jobs,import_uploads,import_runs,import_row_results,exports,deletion_requests,
    idempotency_records,profile_sync_guards TO dsa_api,dsa_worker;
GRANT DELETE ON approaches,idempotency_records,import_row_results,profile_sync_guards TO dsa_api,dsa_worker;
-- Preserve metadata references on expired uploads; artifact purge clears private bytes via worker.
GRANT SELECT,UPDATE ON app_sessions TO dsa_api;
GRANT SELECT,INSERT,UPDATE ON deletion_receipts TO dsa_deletion;
GRANT SELECT,DELETE ON users TO dsa_deletion;
GRANT SELECT,UPDATE ON deletion_requests,jobs TO dsa_deletion;
GRANT SELECT ON linked_profiles,import_uploads,exports,identities TO dsa_deletion;
-- Receipt creation and lookup must use the isolated deletion service, with only digests stored.
