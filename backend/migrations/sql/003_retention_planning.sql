SET LOCAL search_path TO dsa, pg_catalog;
CREATE TABLE scheduler_configs (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(), engine text NOT NULL CHECK(engine='fsrs'),
    engine_version text NOT NULL, state_schema_version integer NOT NULL CHECK(state_schema_version>0),
    policy_version text NOT NULL, target_retention numeric(5,4) NOT NULL CHECK(target_retention>0 AND target_retention<1),
    parameters jsonb NOT NULL CHECK(jsonb_typeof(parameters)='object'), config_hash bytea NOT NULL UNIQUE,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE revision_states (
    user_problem_id uuid PRIMARY KEY, user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
    eligibility text NOT NULL CHECK(eligibility IN ('active','suspended')), initialization text NOT NULL CHECK(initialization IN ('estimated','reviewed')),
    due_at timestamptz NOT NULL, last_review_at timestamptz, difficulty double precision, stability double precision CHECK(stability > 0),
    card_state jsonb NOT NULL CHECK(jsonb_typeof(card_state)='object'), config_id uuid NOT NULL REFERENCES scheduler_configs,
    initial_solve_at timestamptz, initial_solve_precision text CHECK(initial_solve_precision IN ('date','instant')),
    initialized_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(),
    version bigint NOT NULL DEFAULT 1 CHECK(version > 0), UNIQUE(user_id,user_problem_id),
    FOREIGN KEY(user_id,user_problem_id) REFERENCES user_problems(user_id,id) DEFERRABLE INITIALLY DEFERRED,
    CHECK((initial_solve_at IS NULL)=(initial_solve_precision IS NULL)),
    CHECK(initialization <> 'reviewed' OR (last_review_at IS NOT NULL AND difficulty IS NOT NULL AND stability IS NOT NULL))
);
CREATE TABLE daily_plans (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(), user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
    local_date date NOT NULL, timezone text NOT NULL, budget_seconds integer NOT NULL CHECK(budget_seconds BETWEEN 60 AND 86400),
    budget_overridden boolean NOT NULL DEFAULT false, policy_version text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(),
    version bigint NOT NULL DEFAULT 1 CHECK(version > 0), UNIQUE(user_id,id), UNIQUE(user_id,local_date)
);
CREATE TABLE plan_items (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(), user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
    plan_id uuid NOT NULL, user_problem_id uuid NOT NULL, scheduled_state_version bigint NOT NULL CHECK(scheduled_state_version>0),
    due_at_snapshot timestamptz NOT NULL, recommended_mode text NOT NULL CHECK(recommended_mode IN ('quick','deep','full')),
    actual_mode text NOT NULL CHECK(actual_mode IN ('quick','deep','full')), estimated_seconds integer NOT NULL CHECK(estimated_seconds>0),
    position integer NOT NULL CHECK(position>=0), status text NOT NULL CHECK(status IN ('pending','completed','skipped','deferred','superseded')),
    manual_override boolean NOT NULL DEFAULT false, carried_from_id uuid, completed_event_id uuid UNIQUE, reason text,
    created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(),
    version bigint NOT NULL DEFAULT 1 CHECK(version > 0),
    UNIQUE(user_id,id), UNIQUE(user_id,user_problem_id,id), UNIQUE(plan_id,user_problem_id),
    UNIQUE(plan_id,position) DEFERRABLE INITIALLY DEFERRED,
    FOREIGN KEY(user_id,plan_id) REFERENCES daily_plans(user_id,id) DEFERRABLE INITIALLY DEFERRED,
    FOREIGN KEY(user_id,user_problem_id) REFERENCES user_problems(user_id,id) DEFERRABLE INITIALLY DEFERRED,
    FOREIGN KEY(user_id,carried_from_id) REFERENCES plan_items(user_id,id) DEFERRABLE INITIALLY DEFERRED,
    CHECK(carried_from_id IS DISTINCT FROM id), CHECK((status='completed')=(completed_event_id IS NOT NULL))
);
CREATE TABLE review_sessions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(), user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
    user_problem_id uuid NOT NULL, plan_item_id uuid,
    base_state_version bigint NOT NULL CHECK(base_state_version>0), base_due_at timestamptz NOT NULL, due_at_start boolean NOT NULL,
    recommended_mode text NOT NULL CHECK(recommended_mode IN ('quick','deep','full')), actual_mode text NOT NULL CHECK(actual_mode IN ('quick','deep','full')),
    status text NOT NULL DEFAULT 'open' CHECK(status IN ('open','graded','skipped','abandoned','stale')),
    started_at timestamptz NOT NULL DEFAULT now(), ended_at timestamptz, skip_reason text,
    active_seconds integer CHECK(active_seconds>=0), independent_recall boolean, hint_used boolean NOT NULL DEFAULT false, notes_revealed boolean NOT NULL DEFAULT false,
    created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(),
    version bigint NOT NULL DEFAULT 1 CHECK(version > 0),
    UNIQUE(user_id,id), UNIQUE(user_id,user_problem_id,id,base_state_version),
    FOREIGN KEY(user_id,user_problem_id) REFERENCES user_problems(user_id,id) DEFERRABLE INITIALLY DEFERRED,
    FOREIGN KEY(user_id,user_problem_id,plan_item_id) REFERENCES plan_items(user_id,user_problem_id,id) DEFERRABLE INITIALLY DEFERRED,
    CHECK(due_at_start=(base_due_at<=started_at)),
    CHECK((status='open')=(ended_at IS NULL)), CHECK(ended_at IS NULL OR ended_at>=started_at),
    CHECK(independent_recall IS DISTINCT FROM true OR NOT(hint_used OR notes_revealed))
);
CREATE TABLE assistance_events (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(), user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
    session_id uuid NOT NULL, kind text NOT NULL CHECK(kind IN ('hint','notes_reveal')),
    created_at timestamptz NOT NULL DEFAULT now(), UNIQUE(user_id,id),
    FOREIGN KEY(user_id,session_id) REFERENCES review_sessions(user_id,id) DEFERRABLE INITIALLY DEFERRED
);
CREATE TABLE review_events (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(), user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
    user_problem_id uuid NOT NULL, session_id uuid NOT NULL UNIQUE, config_id uuid NOT NULL REFERENCES scheduler_configs,
    prior_config_id uuid NOT NULL REFERENCES scheduler_configs, reviewed_at timestamptz NOT NULL,
    grade text NOT NULL CHECK(grade IN ('again','hard','good','easy')),
    recommended_mode text NOT NULL CHECK(recommended_mode IN ('quick','deep','full')), actual_mode text NOT NULL CHECK(actual_mode IN ('quick','deep','full')),
    due_at_before timestamptz NOT NULL, eligible_due boolean NOT NULL, independent_recall boolean, hint_used boolean NOT NULL, notes_revealed boolean NOT NULL,
    active_seconds integer CHECK(active_seconds>=0), difficulty_band text CHECK(difficulty_band IN ('easy','medium','hard')),
    elapsed_since_review_seconds bigint CHECK(elapsed_since_review_seconds>=0), resulting_due_at timestamptz NOT NULL,
    prior_state jsonb NOT NULL CHECK(jsonb_typeof(prior_state)='object'), resulting_state jsonb NOT NULL CHECK(jsonb_typeof(resulting_state)='object'),
    base_state_version bigint NOT NULL CHECK(base_state_version>0), resulting_state_version bigint NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(), UNIQUE(user_id,id), UNIQUE(user_id,user_problem_id,id),
    UNIQUE(user_problem_id,base_state_version), UNIQUE(user_id,user_problem_id,id,base_state_version),
    FOREIGN KEY(user_id,user_problem_id) REFERENCES user_problems(user_id,id) DEFERRABLE INITIALLY DEFERRED,
    FOREIGN KEY(user_id,user_problem_id,session_id,base_state_version) REFERENCES review_sessions(user_id,user_problem_id,id,base_state_version) DEFERRABLE INITIALLY DEFERRED,
    CHECK(resulting_state_version=base_state_version+1), CHECK(resulting_due_at>=reviewed_at),
    CHECK(independent_recall IS DISTINCT FROM true OR NOT(hint_used OR notes_revealed)),
    CHECK(grade NOT IN ('good','easy') OR NOT(hint_used OR notes_revealed))
);
ALTER TABLE plan_items ADD FOREIGN KEY(user_id,user_problem_id,completed_event_id,scheduled_state_version)
    REFERENCES review_events(user_id,user_problem_id,id,base_state_version) DEFERRABLE INITIALLY DEFERRED;
CREATE TABLE schedule_changes (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(), user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
    user_problem_id uuid NOT NULL, kind text NOT NULL CHECK(kind IN ('initialize','suspend','resume','reconcile','version_migration','manual_reschedule')),
    prior_state jsonb, resulting_state jsonb NOT NULL CHECK(jsonb_typeof(resulting_state)='object'),
    prior_config_id uuid REFERENCES scheduler_configs, resulting_config_id uuid NOT NULL REFERENCES scheduler_configs,
    resulting_state_version bigint NOT NULL CHECK(resulting_state_version>0), details jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now(), UNIQUE(user_id,id), UNIQUE(user_problem_id,resulting_state_version),
    FOREIGN KEY(user_id,user_problem_id) REFERENCES user_problems(user_id,id) DEFERRABLE INITIALLY DEFERRED
);
CREATE TABLE due_work_occurrences (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(), user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
    user_problem_id uuid NOT NULL, state_version bigint NOT NULL CHECK(state_version>0), due_at timestamptz NOT NULL,
    eligible_from_at timestamptz NOT NULL, closed_at timestamptz, outcome text CHECK(outcome IN ('graded','suspended','reconciled','rescheduled')),
    completed_event_id uuid, created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE(user_id,id), UNIQUE(user_problem_id,state_version),
    FOREIGN KEY(user_id,user_problem_id) REFERENCES user_problems(user_id,id) DEFERRABLE INITIALLY DEFERRED,
    FOREIGN KEY(user_id,user_problem_id,completed_event_id,state_version) REFERENCES review_events(user_id,user_problem_id,id,base_state_version) DEFERRABLE INITIALLY DEFERRED,
    CHECK((closed_at IS NULL)=(outcome IS NULL)), CHECK(closed_at IS NULL OR closed_at>=eligible_from_at),
    CHECK((outcome IS NOT DISTINCT FROM 'graded')=(completed_event_id IS NOT NULL))
);
CREATE INDEX revision_due_idx ON revision_states(user_id,due_at,user_problem_id) WHERE eligibility='active';
CREATE INDEX revision_initial_idx ON revision_states(user_id,initialization,due_at) WHERE eligibility='active';
CREATE INDEX review_history_idx ON review_events(user_id,reviewed_at DESC,id DESC);
CREATE INDEX review_problem_idx ON review_events(user_id,user_problem_id,reviewed_at DESC,id DESC);
CREATE INDEX review_session_idx ON review_sessions(user_id,user_problem_id,status,started_at DESC);
CREATE INDEX assistance_session_idx ON assistance_events(user_id,session_id);
CREATE INDEX plan_item_owner_idx ON plan_items(user_id,user_problem_id,status);
CREATE INDEX plan_item_plan_idx ON plan_items(user_id,plan_id);
CREATE INDEX plan_item_carry_idx ON plan_items(user_id,carried_from_id);
CREATE INDEX review_session_plan_idx ON review_sessions(user_id,plan_item_id);
CREATE INDEX schedule_changes_owner_idx ON schedule_changes(user_id,user_problem_id,created_at DESC);
CREATE INDEX occurrence_due_idx ON due_work_occurrences(user_id,due_at,eligible_from_at);
CREATE INDEX occurrence_closed_idx ON due_work_occurrences(user_id,closed_at);
CREATE INDEX review_due_metric_idx ON review_events(user_id,reviewed_at) WHERE eligible_due;

-- Cross-table checks run at commit, so domain services can write related state
-- and immutable evidence in any order within their transaction.
CREATE FUNCTION check_learning_state() RETURNS trigger
LANGUAGE plpgsql SET search_path = dsa, pg_catalog
AS $$
DECLARE problem_key uuid;
DECLARE problem_row user_problems%ROWTYPE;
DECLARE state_row revision_states%ROWTYPE;
DECLARE evidence_count integer;
BEGIN
    IF TG_TABLE_NAME='user_problems' THEN problem_key := NEW.id;
    ELSE problem_key := NEW.user_problem_id;
    END IF;
    SELECT * INTO problem_row FROM user_problems WHERE id=problem_key AND user_id=NEW.user_id;
    IF NOT FOUND THEN RETURN NULL; END IF;
    SELECT * INTO state_row FROM revision_states WHERE user_problem_id=problem_key AND user_id=NEW.user_id;
    IF problem_row.merged_into_id IS NOT NULL THEN
        IF NOT EXISTS (SELECT 1 FROM user_problems WHERE id=problem_row.merged_into_id AND user_id=NEW.user_id AND merged_into_id IS NULL) THEN
            RAISE EXCEPTION 'Merged problem must reference a live root' USING ERRCODE='23514';
        END IF;
        IF state_row.eligibility='active' THEN
            RAISE EXCEPTION 'Merged problem cannot have an active schedule' USING ERRCODE='23514';
        END IF;
    ELSIF problem_row.status='solved' THEN
        IF state_row.eligibility IS DISTINCT FROM 'active' THEN
            RAISE EXCEPTION 'Solved problem requires an active schedule' USING ERRCODE='23514';
        END IF;
    ELSIF state_row.eligibility='active' THEN
        RAISE EXCEPTION 'Unsolved problem cannot have an active schedule' USING ERRCODE='23514';
    END IF;
    IF state_row.user_problem_id IS NOT NULL THEN
        SELECT (SELECT count(*) FROM review_events
                WHERE user_id=NEW.user_id AND user_problem_id=problem_key AND resulting_state_version=state_row.version)
             + (SELECT count(*) FROM schedule_changes
                WHERE user_id=NEW.user_id AND user_problem_id=problem_key AND resulting_state_version=state_row.version)
          INTO evidence_count;
        IF evidence_count<>1 THEN
            RAISE EXCEPTION 'Schedule version must have one review or schedule-change event' USING ERRCODE='23514';
        END IF;
        IF state_row.eligibility='active' AND NOT EXISTS (
            SELECT 1 FROM due_work_occurrences
            WHERE user_id=NEW.user_id AND user_problem_id=problem_key AND state_version=state_row.version
              AND due_at=state_row.due_at AND closed_at IS NULL
        ) THEN
            RAISE EXCEPTION 'Active schedule requires a matching open due opportunity' USING ERRCODE='23514';
        END IF;
    END IF;
    RETURN NULL;
END $$;
CREATE CONSTRAINT TRIGGER learning_problem_consistency AFTER INSERT OR UPDATE ON user_problems
    DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION check_learning_state();
CREATE CONSTRAINT TRIGGER learning_revision_consistency AFTER INSERT OR UPDATE ON revision_states
    DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION check_learning_state();

CREATE FUNCTION check_review_evidence() RETURNS trigger
LANGUAGE plpgsql SET search_path = dsa, pg_catalog
AS $$
DECLARE session_key uuid;
DECLARE session_row review_sessions%ROWTYPE;
DECLARE event_row review_events%ROWTYPE;
BEGIN
    IF TG_TABLE_NAME='review_sessions' THEN session_key := NEW.id;
    ELSE session_key := NEW.session_id;
    END IF;
    SELECT * INTO session_row FROM review_sessions WHERE id=session_key AND user_id=NEW.user_id;
    IF NOT FOUND THEN RETURN NULL; END IF;
    SELECT * INTO event_row FROM review_events WHERE session_id=session_key AND user_id=NEW.user_id;
    IF (session_row.status='graded') <> (event_row.id IS NOT NULL) THEN
        RAISE EXCEPTION 'Graded session must have exactly one review event' USING ERRCODE='23514';
    END IF;
    IF event_row.id IS NOT NULL AND (
        event_row.actual_mode IS DISTINCT FROM session_row.actual_mode OR
        event_row.recommended_mode IS DISTINCT FROM session_row.recommended_mode OR
        event_row.due_at_before IS DISTINCT FROM session_row.base_due_at OR
        event_row.eligible_due IS DISTINCT FROM session_row.due_at_start OR
        event_row.hint_used IS DISTINCT FROM session_row.hint_used OR
        event_row.notes_revealed IS DISTINCT FROM session_row.notes_revealed OR
        event_row.independent_recall IS DISTINCT FROM session_row.independent_recall OR
        event_row.active_seconds IS DISTINCT FROM session_row.active_seconds OR
        event_row.reviewed_at IS DISTINCT FROM session_row.ended_at
    ) THEN
        RAISE EXCEPTION 'Review event and session observations disagree' USING ERRCODE='23514';
    END IF;
    RETURN NULL;
END $$;
CREATE CONSTRAINT TRIGGER session_review_consistency AFTER INSERT OR UPDATE ON review_sessions
    DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION check_review_evidence();
CREATE CONSTRAINT TRIGGER event_session_consistency AFTER INSERT ON review_events
    DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION check_review_evidence();

CREATE FUNCTION preserve_session_assistance() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog
AS $$
BEGIN
    IF (OLD.hint_used AND NOT NEW.hint_used) OR (OLD.notes_revealed AND NOT NEW.notes_revealed) THEN
        RAISE EXCEPTION 'Assistance flags cannot be cleared' USING ERRCODE='23514';
    END IF;
    IF OLD.status<>'open' AND NEW.status<>OLD.status THEN
        RAISE EXCEPTION 'Terminal review session cannot be reopened' USING ERRCODE='23514';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER preserve_session_assistance BEFORE UPDATE ON review_sessions
    FOR EACH ROW EXECUTE FUNCTION preserve_session_assistance();
