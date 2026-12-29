"""Transaction-bound retention initialization and schedule lineage."""

import json

from fsrs import Card, Scheduler

from .records import fingerprint
from .security import sql


def config(c):
    target = sql(c, "select target_retention from preferences").scalar_one()
    params = {
        "algorithm": "FSRS-6",
        "weights": list(Scheduler().parameters),
        "learning_steps": [],
        "relearning_steps": [86400],
        "maximum_interval": 365,
        "enable_fuzzing": False,
        "serializer": "Card.to_dict",
    }
    digest = bytes.fromhex(fingerprint(["6.3.4", "revision.v1", str(target), params]))
    sql(
        c,
        """insert into scheduler_configs(engine,engine_version,state_schema_version,policy_version,target_retention,parameters,config_hash)
 values('fsrs','6.3.4',1,'revision.v1',:target,cast(:params as jsonb),:digest) on conflict do nothing""",
        target=target,
        params=json.dumps(params),
        digest=digest,
    )
    return sql(
        c, "select id from scheduler_configs where config_hash=:digest", digest=digest
    ).scalar_one()


def transition(c, pid, chosen=None, alias=False):
    p = sql(c, "select * from user_problems where id=:id", id=pid).one()
    active = p.status == "solved" and not alias
    old = sql(
        c,
        "select to_jsonb(r) as snapshot,r.* from revision_states r where user_problem_id=:id for update",
        id=pid,
    ).first()
    if not chosen and not alias and bool(old and old.eligibility == "active") == active:
        return
    if not old and not active and not chosen:
        return
    status = "active" if active else "suspended"
    kind = (
        "reconcile"
        if chosen or alias
        else ("initialize" if not old else ("resume" if active else "suspend"))
    )
    if old:
        sql(
            c,
            """update due_work_occurrences set closed_at=clock_timestamp(),outcome=:outcome
   where user_problem_id=:id and closed_at is null""",
            id=pid,
            outcome="reconciled" if kind == "reconcile" else "suspended",
        )
    sql(
        c,
        "update review_sessions set status='stale',ended_at=clock_timestamp(),version=version+1 where user_problem_id=:id and status='open'",
        id=pid,
    )
    sql(
        c,
        "with affected as (update plan_items set status='superseded',version=version+1 where user_problem_id=:id and status='pending' returning plan_id) update daily_plans set version=version+1 where id in (select plan_id from affected)",
        id=pid,
    )
    origin = chosen or pid
    if chosen or old:
        sql(
            c,
            """insert into revision_states as dest(user_problem_id,user_id,eligibility,initialization,due_at,last_review_at,difficulty,stability,card_state,config_id,initial_solve_at,initial_solve_precision,initialized_at)
  select :id,user_id,:status,initialization,due_at,last_review_at,difficulty,stability,card_state,config_id,initial_solve_at,initial_solve_precision,initialized_at
  from revision_states where user_problem_id=:origin on conflict(user_problem_id) do update set
  (eligibility,initialization,due_at,last_review_at,difficulty,stability,card_state,config_id,initial_solve_at,initial_solve_precision,initialized_at,version)=
  (excluded.eligibility,excluded.initialization,excluded.due_at,excluded.last_review_at,excluded.difficulty,excluded.stability,excluded.card_state,excluded.config_id,excluded.initial_solve_at,excluded.initial_solve_precision,excluded.initialized_at,dest.version+1)""",
            id=pid,
            status=status,
            origin=origin,
        )
    else:
        now = sql(c, "select clock_timestamp()").scalar_one()
        sql(
            c,
            """insert into revision_states(user_problem_id,user_id,eligibility,initialization,due_at,card_state,config_id,initial_solve_at,initial_solve_precision)
  values(:id,current_user_id(),'active','estimated',:due,cast(:card as jsonb),:config,:at,:precision)""",
            id=pid,
            due=now,
            card=json.dumps(Card(card_id=pid.int, due=now).to_dict()),
            config=config(c),
            at=p.first_solved_at,
            precision=p.solve_date_precision,
        )
    sql(
        c,
        """insert into schedule_changes(user_id,user_problem_id,kind,prior_state,resulting_state,prior_config_id,resulting_config_id,resulting_state_version,details)
 select current_user_id(),:id,:kind,cast(:prior as jsonb),to_jsonb(r),:config,r.config_id,r.version,
 jsonb_build_object('origin',cast(:origin as uuid),'selected_version',case when s.user_problem_id=r.user_problem_id and r.version>1 then r.version-1 else s.version end)
 from revision_states r join revision_states s on s.user_problem_id=:origin where r.user_problem_id=:id""",
        id=pid,
        kind=kind,
        prior=json.dumps(old.snapshot) if old else None,
        config=old.config_id if old else None,
        origin=origin,
    )
    if active:
        sql(
            c,
            """insert into due_work_occurrences(user_id,user_problem_id,state_version,due_at,eligible_from_at)
  select user_id,user_problem_id,version,due_at,clock_timestamp() from revision_states where user_problem_id=:id""",
            id=pid,
        )
