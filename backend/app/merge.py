import json

from .eligibility import transition
from .library import identity, original, owned, refresh_search, resolve
from .records import FIELDS, check, external
from .security import require, sql
from .views import detail


def reconcile(c, p, b, preview):
    pid = p["id"]
    require(not p["problem_id"], 409, "ALREADY_IDENTIFIED")
    x = external(p["platform"], b["external_id"])
    check(x, "INVALID_ID")
    candidate = sql(
        c,
        """select u.id from user_problems u join problem_identities i on i.id=u.problem_id
 where i.platform=:p and i.external_id=:x and u.merged_into_id is null""",
        p=p["platform"],
        x=x,
    ).scalar()
    target = owned(c, candidate) if candidate else None
    ids = [pid, candidate] if candidate else [pid]
    originals = [a for i in ids if (a := original(c, i))]
    states = [
        dict(r)
        for r in sql(
            c,
            """select user_problem_id as problem_id,initialization,due_at,version,
 (select count(*) from review_events e where e.user_problem_id=r.user_problem_id) graded_count
 from revision_states r where user_problem_id=any(:ids) order by initialization='reviewed' desc,eligibility='active' desc,due_at,user_problem_id for update""",
            ids=ids,
        ).mappings()
    ]
    both = sum(s["initialization"] == "reviewed" for s in states) > 1
    conflicts = []
    if target:
        a, d = detail(c, pid), detail(c, candidate)
        for k in (*FIELDS, "status"):
            values = [v[k] if k == "status" else v[k]["value"] for v in (a, d)]
            if values[0] != values[1] and (
                None not in values or k in p["overrides"] or k in target["overrides"]
            ):
                conflicts.append({"field": k, "choices": values})
    if preview:
        return {
            "provisional_id": pid,
            "version": p["version"],
            "candidate_id": candidate,
            "candidate_version": target and target["version"],
            "conflicts": conflicts,
            "schedule_candidates": states,
            "original_approach_choices": originals,
            "requires_schedule_choice": both,
        }
    require(
        b.get("candidate_version") == (target and target["version"]),
        412,
        "VERSION_CONFLICT",
    )
    if not candidate:
        sql(
            c,
            "update user_problems set problem_id=:cid,version=version+1 where id=:pid",
            cid=identity(c, p["platform"], x),
            pid=pid,
        )
        refresh_search(c, pid)
        return detail(c, pid)
    choices = b.get("field_choices", {})
    check(set(choices) == {v["field"] for v in conflicts}, "FIELD_CHOICE_REQUIRED")
    for v in conflicts:
        check(choices[v["field"]] in v["choices"], "INVALID_CHOICE")
    winner = states[0]["problem_id"] if states else None
    if both:
        winner = b.get("chosen_schedule_problem_id")
        check(winner in map(str, ids), "SCHEDULE_CHOICE_REQUIRED")
    if len(originals) == 2:
        keep = b.get("original_approach_id")
        check(keep in map(str, originals), "ORIGINAL_CHOICE_REQUIRED")
        sql(
            c,
            "update approaches set kind='alternative',label='Merged · '||label,version=version+1 where id=any(:ids) and id<>:keep",
            ids=originals,
            keep=keep,
        )
    for table in ("submissions", "approaches"):
        sql(
            c,
            f"update {table} set user_problem_id=:dest,version=version+1 where user_problem_id=:pid",
            dest=candidate,
            pid=pid,
        )
    ov = {**p["overrides"], **target["overrides"]}
    if "_date" in ov:
        ov["_date"]["id"] = None
    for k, v in choices.items():
        if k != "status":
            ov[k] = {
                "value": v,
                "observed_at": sql(c, "select now()").scalar().isoformat(),
            }
    sql(
        c,
        "update user_problems set merged_into_id=:dest,version=version+1 where id=:pid or merged_into_id=:pid",
        dest=candidate,
        pid=pid,
    )
    sql(
        c,
        "update user_problems set overrides=cast(:ov as jsonb),user_asserted_status=:status where id=:dest",
        dest=candidate,
        ov=json.dumps(ov),
        status=choices.get(
            "status", target["user_asserted_status"] or p["user_asserted_status"]
        ),
    )
    resolve(c, candidate, winner)
    transition(c, pid, alias=True)
    return detail(c, candidate)
