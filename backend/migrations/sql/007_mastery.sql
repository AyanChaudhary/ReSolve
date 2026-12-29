SET LOCAL search_path TO dsa, pg_catalog;
CREATE TABLE learning_events (
 seq bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 id uuid NOT NULL UNIQUE DEFAULT gen_random_uuid(),
 user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
 kind text NOT NULL CHECK (kind IN ('start','finish','skip','goal','mistake','resolve','map','dismiss','schedule','withdraw','practice','help','calendar')),
 payload jsonb NOT NULL CHECK(jsonb_typeof(payload)='object'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 policy text NOT NULL DEFAULT 'mastery.v1'
);
CREATE INDEX learning_owner ON learning_events(user_id,seq);
ALTER TABLE learning_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE learning_events FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_scope ON learning_events USING (user_id=current_user_id()) WITH CHECK(user_id=current_user_id());
GRANT SELECT,INSERT ON learning_events TO dsa_api;
GRANT SELECT ON learning_events TO dsa_worker;
CREATE TABLE concept_nodes (
 slug text PRIMARY KEY, domain text NOT NULL, objective text NOT NULL,
 prerequisite text REFERENCES concept_nodes, release integer NOT NULL DEFAULT 1
);
GRANT SELECT ON concept_nodes TO dsa_api;
INSERT INTO concept_nodes(slug,domain,objective,prerequisite) VALUES
 ('Arrays','Sequences','Maintain a running aggregate or prefix invariant over indexed data.',null),
 ('Hashing','Lookup','Index keys and frequencies in a hash map for fast membership and counting.','Arrays'),
 ('Two pointers','Sequences','Move endpoints using a monotone elimination argument.','Arrays'),
 ('Sliding window','Sequences','Maintain a valid contiguous substring or subarray as endpoints advance.','Two pointers'),
 ('Binary search','Search','Locate a boundary with a monotone predicate and a shrinking interval.','Arrays'),
 ('Stacks','Linear structures','Track nested or unresolved elements in last-in first-out order.','Arrays'),
 ('Linked lists','Linear structures','Rewire next pointers without losing the unprocessed suffix.','Two pointers'),
 ('Trees','Traversal','Combine subtree results with recursive depth first traversal.','Stacks'),
 ('Graphs','Traversal','Use breadth first search, reachability and visited sets on edges.','Hashing'),
 ('Dynamic programming','Optimization','Define a recurrence and reuse overlapping subproblems.','Arrays'),
 ('Greedy','Optimization','Prove each local selection preserves an optimal solution.','Arrays'),
 ('Heaps','Lookup','Use a priority queue to maintain an extreme among changing candidates.','Trees');
