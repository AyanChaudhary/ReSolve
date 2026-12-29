\set ON_ERROR_STOP on
BEGIN;
\ir provision_roles.sql
\getenv owner_password LOCAL_OWNER_PASSWORD
SELECT format('CREATE ROLE local_owner LOGIN PASSWORD %L', :'owner_password')
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'local_owner') \gexec
\getenv api_password LOCAL_API_PASSWORD
SELECT format('CREATE ROLE local_api LOGIN PASSWORD %L IN ROLE dsa_api', :'api_password')
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'local_api') \gexec
\getenv identity_password LOCAL_IDENTITY_PASSWORD
SELECT format('CREATE ROLE local_identity LOGIN PASSWORD %L IN ROLE dsa_identity', :'identity_password')
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'local_identity') \gexec
\getenv worker_password LOCAL_WORKER_PASSWORD
SELECT format('CREATE ROLE local_worker LOGIN PASSWORD %L IN ROLE dsa_worker', :'worker_password')
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'local_worker') \gexec
\getenv dispatch_password LOCAL_DISPATCH_PASSWORD
SELECT format('CREATE ROLE local_dispatch LOGIN PASSWORD %L IN ROLE dsa_dispatch', :'dispatch_password')
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'local_dispatch') \gexec
\getenv deletion_password LOCAL_DELETION_PASSWORD
SELECT format('CREATE ROLE local_deletion LOGIN PASSWORD %L IN ROLE dsa_deletion', :'deletion_password')
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'local_deletion') \gexec
GRANT CREATE ON DATABASE dsa TO local_owner;
GRANT CREATE ON SCHEMA public TO local_owner;
COMMIT;
