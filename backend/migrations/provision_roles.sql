-- Run as a database administrator once. Grant these group roles to dedicated
-- service login roles supplied by the deployment environment, never to PUBLIC.
DO $$
DECLARE role_name text;
BEGIN
    FOREACH role_name IN ARRAY ARRAY['dsa_api','dsa_worker','dsa_identity','dsa_dispatch','dsa_deletion'] LOOP
        IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname=role_name) THEN
            EXECUTE format('CREATE ROLE %I NOLOGIN NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE',role_name);
        END IF;
    END LOOP;
END $$;
