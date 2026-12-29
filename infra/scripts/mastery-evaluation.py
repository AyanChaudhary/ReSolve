"""Deterministic local evaluation with synthetic observations and authored search queries."""

from random import Random

from backend.app.challenges import BANK
from backend.app.intelligence import infer
from backend.app.mastery import duration, project
from backend.app.security import pool, sql

queries = {
    "Arrays": "Calculate cumulative totals over indexed readings",
    "Hashing": "Count occurrences of keys in a dictionary",
    "Two pointers": "Scan a sorted list from opposite ends looking for pairs",
    "Sliding window": "Longest contiguous substring satisfying a constraint",
    "Binary search": "Find first true in a sorted monotone sequence",
    "Stacks": "Check balanced brackets using the most recent unmatched opening",
    "Linked lists": "Reverse the chain by changing next references",
    "Trees": "Recursively compute child heights from a root",
    "Graphs": "Visit neighbors in order of distance, tracking visited vertices",
    "Dynamic programming": "Memoize overlapping recursive states",
    "Greedy": "Prove a locally optimal choice with an exchange argument",
    "Heaps": "Maintain a priority queue with repeated minimum removals",
}

with pool("API").connect() as c:
    nodes = {n.slug: n for n in sql(c, "select * from concept_nodes order by slug")}
assert set(nodes) == set(BANK) == set(queries)
names = set()
for skill, tests in BANK.items():
    path = set()
    current = skill
    while current:
        assert current not in path
        path.add(current)
        current = nodes[current].prerequisite
    for idx, (name, prompt, answer) in enumerate(tests):
        assert name not in names and prompt and answer
        names.add(name)
        assert 1200 <= duration(skill, idx) <= 2400
print(
    len(nodes),
    "acyclic skills and",
    len(names),
    "unique titled prompts with references and bounded durations",
)

rng = Random(631)
for _ in range(1000):
    events = []
    for i in range(rng.randrange(1, 61)):
        vals = (
            {"R": rng.choice([0, 0.25, 0.5, 0.85, 1])}
            if i % 2
            else {"I": rng.choice([0, 0.25, 0.6, 1]), "U": rng.random()}
        )
        events.append(
            {
                "age": rng.random() * 200,
                "family": rng.randrange(8),
                "q": 0.75,
                "values": vals,
                "test": i % 2 == 0,
            }
        )
    result = project(events)
    assert result == project(list(reversed(events)))
    assert 0 <= result["confidence"] <= 100
    assert result["score"] is None or 0 <= result["score"] <= 100
    assert project([dict(x, age=x["age"] + 365) for x in events])["score"] is None
    assert project([dict(x, family=0) for x in events])["score"] is None
print(
    "1000 seeded histories passed replay, range, stale-evidence and single-family gates"
)

top = found = 0
for expected, query in queries.items():
    matches = infer(
        {"purpose": "similarity", "text": query},
        {k: n.objective for k, n in nodes.items()},
    )["matches"]
    labels = [m["skill"] for m in matches]
    assert len(set(labels)) == 3
    top += labels[0] == expected
    found += expected in labels
    print(expected, "=>", ", ".join(labels))
print(
    "Synthetic retrieval checks, top 1",
    top,
    "of",
    len(nodes),
    "and top 3",
    found,
    "of",
    len(nodes),
)
