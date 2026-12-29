SET LOCAL search_path TO dsa, pg_catalog;
CREATE TABLE provider_rate_state (
 platform text PRIMARY KEY CHECK(platform='codeforces'),
 next_permitted_at timestamptz NOT NULL DEFAULT now(),
 blocked_until timestamptz NOT NULL DEFAULT now(),
 holder uuid, expires_at timestamptz,
 failures integer NOT NULL DEFAULT 0, version bigint NOT NULL DEFAULT 1
);
INSERT INTO provider_rate_state(platform) VALUES ('codeforces');
GRANT SELECT,UPDATE ON provider_rate_state TO dsa_worker;
-- Also discover expired previews never submitted as jobs. No handles, bytes or refs.
CREATE POLICY expired_preview ON import_uploads FOR SELECT TO dsa_dispatch
 USING (expires_at<=now() AND artifact_ref IS NOT NULL);
GRANT SELECT(user_id,expires_at) ON import_uploads TO dsa_dispatch;
CREATE POLICY expired_keys ON idempotency_records FOR SELECT TO dsa_dispatch USING (expires_at<=now());
GRANT SELECT(user_id,expires_at) ON idempotency_records TO dsa_dispatch;
