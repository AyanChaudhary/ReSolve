-- Run as a disposable database administrator after alembic upgrade head.
-- All fixtures and changes are rolled back.
BEGIN;
SET LOCAL search_path TO dsa, pg_catalog;
SET LOCAL ROLE dsa_identity;
SELECT set_config('dsa.user_id','00000000-0000-4000-8000-000000000001',true);
INSERT INTO users(id) VALUES ('00000000-0000-4000-8000-000000000001');
INSERT INTO preferences(user_id) VALUES ('00000000-0000-4000-8000-000000000001');
SELECT set_config('dsa.user_id','00000000-0000-4000-8000-000000000002',true);
INSERT INTO users(id) VALUES ('00000000-0000-4000-8000-000000000002');
INSERT INTO preferences(user_id) VALUES ('00000000-0000-4000-8000-000000000002');
RESET ROLE;

SET LOCAL ROLE dsa_api;
SELECT set_config('dsa.user_id','00000000-0000-4000-8000-000000000001',true);
INSERT INTO problem_identities(id,platform,external_id) VALUES ('10000000-0000-4000-8000-000000000001','codeforces','1/A');
INSERT INTO scheduler_configs(id,engine,engine_version,state_schema_version,policy_version,target_retention,parameters,config_hash)
VALUES ('20000000-0000-4000-8000-000000000001','fsrs','test-fixture',1,'test',0.9,'{}',decode('01','hex'));
INSERT INTO user_problems(id,user_id,problem_id,platform,status,verification)
VALUES ('30000000-0000-4000-8000-000000000001',current_user_id(),'10000000-0000-4000-8000-000000000001','codeforces','solved','user_asserted');
INSERT INTO revision_states(user_problem_id,user_id,eligibility,initialization,due_at,card_state,config_id)
VALUES ('30000000-0000-4000-8000-000000000001',current_user_id(),'active','estimated','2026-01-01T00:00:00Z','{}','20000000-0000-4000-8000-000000000001');
INSERT INTO schedule_changes(user_id,user_problem_id,kind,resulting_state,resulting_config_id,resulting_state_version)
VALUES (current_user_id(),'30000000-0000-4000-8000-000000000001','initialize','{}','20000000-0000-4000-8000-000000000001',1);
INSERT INTO due_work_occurrences(user_id,user_problem_id,state_version,due_at,eligible_from_at)
VALUES (current_user_id(),'30000000-0000-4000-8000-000000000001',1,'2026-01-01T00:00:00Z','2026-01-01T00:00:00Z');
SET CONSTRAINTS ALL IMMEDIATE;
SET CONSTRAINTS ALL DEFERRED;

DO $$ BEGIN
    BEGIN
        INSERT INTO user_problems(user_id,problem_id,platform,status,verification)
        VALUES(current_user_id(),'10000000-0000-4000-8000-000000000001','codeforces','attempted','user_asserted');
        RAISE EXCEPTION 'Duplicate live problem unexpectedly accepted';
    EXCEPTION WHEN unique_violation THEN NULL;
    END;
END $$;

INSERT INTO review_sessions(id,user_id,user_problem_id,base_state_version,base_due_at,due_at_start,recommended_mode,actual_mode,started_at)
VALUES ('40000000-0000-4000-8000-000000000001',current_user_id(),'30000000-0000-4000-8000-000000000001',1,'2026-01-01T00:00:00Z',true,'quick','quick','2026-01-01T01:00:00Z');
INSERT INTO review_events(id,user_id,user_problem_id,session_id,config_id,prior_config_id,reviewed_at,grade,recommended_mode,actual_mode,due_at_before,eligible_due,independent_recall,hint_used,notes_revealed,active_seconds,resulting_due_at,prior_state,resulting_state,base_state_version,resulting_state_version)
VALUES ('50000000-0000-4000-8000-000000000001',current_user_id(),'30000000-0000-4000-8000-000000000001','40000000-0000-4000-8000-000000000001','20000000-0000-4000-8000-000000000001','20000000-0000-4000-8000-000000000001','2026-01-01T01:02:00Z','good','quick','quick','2026-01-01T00:00:00Z',true,true,false,false,120,'2026-01-04T01:02:00Z','{}','{}',1,2);
UPDATE revision_states SET initialization='reviewed',last_review_at='2026-01-01T01:02:00Z',due_at='2026-01-04T01:02:00Z',difficulty=5,stability=3,version=2 WHERE user_problem_id='30000000-0000-4000-8000-000000000001';
UPDATE review_sessions SET status='graded',ended_at='2026-01-01T01:02:00Z',independent_recall=true,active_seconds=120,version=2 WHERE id='40000000-0000-4000-8000-000000000001';
UPDATE due_work_occurrences SET closed_at='2026-01-01T01:02:00Z',outcome='graded',completed_event_id='50000000-0000-4000-8000-000000000001' WHERE user_problem_id='30000000-0000-4000-8000-000000000001' AND state_version=1;
INSERT INTO due_work_occurrences(user_id,user_problem_id,state_version,due_at,eligible_from_at)
VALUES(current_user_id(),'30000000-0000-4000-8000-000000000001',2,'2026-01-04T01:02:00Z','2026-01-01T01:02:00Z');
SET CONSTRAINTS ALL IMMEDIATE;
DO $$ BEGIN
    BEGIN
        UPDATE review_events SET grade='easy' WHERE id='50000000-0000-4000-8000-000000000001';
        RAISE EXCEPTION 'Immutable review event unexpectedly writable';
    EXCEPTION WHEN insufficient_privilege THEN NULL;
    END;
END $$;
SET CONSTRAINTS ALL DEFERRED;
SELECT set_config('dsa.user_id','00000000-0000-4000-8000-000000000002',true);
DO $$ BEGIN
    IF EXISTS(SELECT 1 FROM user_problems) OR EXISTS(SELECT 1 FROM review_events) THEN
        RAISE EXCEPTION 'Tenant isolation failed';
    END IF;
    BEGIN
        INSERT INTO approaches(user_id,user_problem_id,kind,label)
        VALUES(current_user_id(),'30000000-0000-4000-8000-000000000001','original','Cross-tenant');
        SET CONSTRAINTS ALL IMMEDIATE;
        RAISE EXCEPTION 'Cross-tenant FK unexpectedly accepted';
    EXCEPTION WHEN foreign_key_violation THEN NULL;
    END;
END $$;
INSERT INTO user_problems(id,user_id,problem_id,platform,status,verification)
VALUES ('30000000-0000-4000-8000-000000000002',current_user_id(),'10000000-0000-4000-8000-000000000001','codeforces','unsolved','user_asserted');
SET CONSTRAINTS ALL IMMEDIATE;
SELECT set_config('dsa.user_id','',true);
DO $$ BEGIN
    IF EXISTS(SELECT 1 FROM user_problems) OR EXISTS(SELECT 1 FROM review_events) THEN
        RAISE EXCEPTION 'Missing tenant context must deny rows';
    END IF;
END $$;
RESET ROLE;
-- Deletion role removes all tenant-owned history through account cascade.
SET LOCAL ROLE dsa_deletion;
SELECT set_config('dsa.user_id','00000000-0000-4000-8000-000000000001',true);
DELETE FROM users WHERE id=current_user_id();
SET CONSTRAINTS ALL IMMEDIATE;
RESET ROLE;
DO $$ BEGIN
    IF EXISTS(SELECT 1 FROM review_events WHERE user_id='00000000-0000-4000-8000-000000000001') OR
       NOT EXISTS(SELECT 1 FROM user_problems WHERE user_id='00000000-0000-4000-8000-000000000002') THEN
       RAISE EXCEPTION 'Account cascade failed or affected another tenant';
    END IF;
END $$;
ROLLBACK;
