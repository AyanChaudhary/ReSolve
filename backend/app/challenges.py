"""Original prompts. Never expose candidates or reference strategies before assignment."""

BANK = {
    "Arrays": [
        (
            "Tide log",
            "Given signed hourly deltas, return all boundaries where the sums strictly before and from that boundary are equal. Include both outside boundaries. Linear time, constant extra space.",
            "Track the total and compare twice the running prefix to it before each step, including the final boundary.",
        ),
        (
            "Beacon drift",
            "A circular route has n signed readings. Report the sum of the next k readings after each beacon for 0 ≤ k ≤ n in O(n) time and O(n) space.",
            "Build prefix sums on two copies. Subtract prefix[i+1] from prefix[i+k+1].",
        ),
        (
            "Seat credits",
            "An initially zero row of n seats receives m inclusive range additions. Return the final row in O(n+m) time and O(n) space.",
            "Mark both boundaries using opposite differences, then accumulate. Reserve a sentinel for the last removal.",
        ),
        (
            "Cold storage",
            "For every reading report the greatest strictly earlier reading minus the current one. Use null for the first. Linear time and O(1) space beyond output.",
            "Read the running maximum before including the current value. Negative differences are valid.",
        ),
    ],
    "Hashing": [
        (
            "Signal twins",
            "Count pairs i < j where reading[j] − reading[i] equals a signed d. Expected O(n) time, O(n) space.",
            "Add the prior count of x−d before incrementing x. Check d=0.",
        ),
        (
            "Balance ledger",
            "Given signed transactions, return the longest contiguous interval with net 7, or length zero. Expected linear time and space.",
            "Seed sum zero at index −1. Store earliest prefix positions and query sum−7.",
        ),
        (
            "Return route",
            "From a stream of directed city pairs count trips that have an earlier reverse trip. Count each matching arrival once. Expected linear time and space.",
            "Check reversed tuple membership before adding the current tuple. Include self loops only after a prior occurrence.",
        ),
        (
            "Shared badge",
            "Return the first badge in arrival order whose total frequency is exactly three. Expected linear time and space.",
            "Count first and scan arrivals again. Third occurrence order differs from first appearance.",
        ),
    ],
    "Two pointers": [
        (
            "Cabin limit",
            "Sorted positive luggage weights must travel two or fewer per cart. Minimize carts under capacity C or flag impossible in linear time, O(1) space.",
            "Place heaviest with lightest if possible, otherwise alone. Reject overweight items.",
        ),
        (
            "Mirror faults",
            "Can one symbol be removed at most once to make a string symmetric? Linear time, constant space.",
            "At first mismatch test both possible skips with index ranges.",
        ),
        (
            "Depot merge",
            "Two sorted logs contain duplicate IDs. Output their distinct intersection in linear time and O(1) extra space beyond output.",
            "Advance smaller head and skip equal runs after a match.",
        ),
        (
            "Fence pairs",
            "Count pairs of sorted signed readings whose sum is strictly below K. Linear time, constant space.",
            "When endpoints qualify, count all partners for left then increment it. Otherwise decrease right.",
        ),
    ],
    "Sliding window": [
        (
            "Museum route",
            "Find the longest contiguous walk through at most k distinct room labels for k ≥ 1. Expected O(n) time, O(k) space.",
            "Maintain counts, shrink until distinct count fits, remove zero keys.",
        ),
        (
            "Quiet interval",
            "Find the shortest consecutive run of positive readings totalling at least T>0. Return zero if none. Linear time and constant space.",
            "While feasible, record length then remove left. Positivity permits discarding that endpoint.",
        ),
        (
            "Noisy channel",
            "Given a binary tape, flip at most k zeros. Return the longest all-one run in linear time and O(1) space.",
            "Track zeros inside range and evict until affordable.",
        ),
        (
            "Fresh stamps",
            "Find the longest substring without a repeated stamp symbol. Expected linear time, space proportional to alphabet.",
            "Jump left past the last duplicate without moving backwards.",
        ),
    ],
    "Binary search": [
        (
            "Last shuttle",
            "Sorted departure times may repeat. Return the last index at or before t, or −1, in logarithmic time and O(1) space.",
            "Find first time greater than t, then subtract one including sentinel n.",
        ),
        (
            "Crate size",
            "For positive pile sizes find minimum integer crate capacity needing at most m crates, with no mixing and m ≥ pile count. O(n log max), constant space.",
            "Sum ceiling divisions, feasible capacities form a suffix. Search first feasible.",
        ),
        (
            "Offset log",
            "Strictly increasing integers a may be negative. Find the first i with a[i] ≥ i, or n. O(log n) time and constant space.",
            "a[i]−i never decreases. Preserve the first true boundary.",
        ),
        (
            "Quiet square",
            "Find largest integer x ≥ 0 satisfying x(x+1) ≤ N for nonnegative N in logarithmic time, constant space without multiplication overflow.",
            "Use x ≤ N div (x+1), find last true and handle zero.",
        ),
    ],
    "Stacks": [
        (
            "Paint layers",
            "Each token opens a named layer or closes the most recent layer by name. Validate the entire stream in linear time and space.",
            "Push open names, require a matching top on close and empty state at end.",
        ),
        (
            "Heat alert",
            "For each temperature return days until a strictly hotter reading or zero. Linear time and space.",
            "Pop unresolved cooler indices and assign distance. Keep equals.",
        ),
        (
            "Undo pairs",
            "Equal adjacent letters annihilate, including newly adjacent pairs. Return the residue in linear time and space.",
            "Maintain reduced prefix, pop equal top otherwise push.",
        ),
        (
            "Directory trail",
            "Normalize an absolute path with dot, empty and double-dot components. Ignore attempts above root. Linear time and space.",
            "Keep active segments only. Pop when possible, join once.",
        ),
    ],
    "Linked lists": [
        (
            "Relay reversal",
            "Reverse a singly linked chain in place and return its new head. Linear time and constant space.",
            "Save next before redirecting current to previous.",
        ),
        (
            "Broken relay",
            "Find the first node of a cycle or null in linear time and constant space without mutation.",
            "Meet at two speeds then move head and meeting pointer together.",
        ),
        (
            "Odd mail",
            "Stably move odd-positioned nodes before even-positioned nodes in place. Linear time and constant space.",
            "Keep two tails and saved even head, reconnect after splitting.",
        ),
        (
            "Tail expiry",
            "Remove the kth node from the end in one pass, 1 ≤ k ≤ n. Constant space.",
            "Use a sentinel and lead pointer with a k node gap. Stop lead on tail.",
        ),
    ],
    "Trees": [
        (
            "Signal delay",
            "Report longest edge distance between any nodes in a binary tree. Linear time, O(height) space.",
            "Combine two child heights at each node, propagate only the larger plus one.",
        ),
        (
            "Path quota",
            "Count root to leaf paths totalling a signed target. Linear time, O(height) space.",
            "Pass remaining target and only accept leaves, never prune negatives.",
        ),
        (
            "Balanced frame",
            "Test whether child heights differ by at most one everywhere in a binary tree. Linear time, O(height) space.",
            "Return height or failure sentinel bottom up.",
        ),
        (
            "Visible lamps",
            "Count nodes strictly brighter than every ancestor, including root. Linear time and O(height) space.",
            "Carry a path-specific maximum, with negative infinity at root.",
        ),
    ],
    "Graphs": [
        (
            "Flood clock",
            "All marked sources spread simultaneously one cell per minute through open grid neighbors in four directions. Find time to cover all open cells or −1. Linear time and space.",
            "Seed all sources at distance zero and count unreached cells after BFS.",
        ),
        (
            "Dispatch order",
            "Determine if every job can finish given directed dependencies. Linear time and space in vertices plus edges.",
            "Remove zero indegree jobs and compare processed count to all jobs.",
        ),
        (
            "Radio zones",
            "Count isolated groups in an undirected network including singletons in linear time and space.",
            "Start a traversal per unvisited vertex, mark on discovery.",
        ),
        (
            "Two shifts",
            "Split workers linked by conflicts into two shifts with no within-shift conflicts or reject. Linear time and space.",
            "Two-color every component, reject same-color adjacent vertices.",
        ),
    ],
    "Dynamic programming": [
        (
            "Stage hops",
            "Count ways to reach n from 0 with moves +1 or +3 and forbidden landing positions excluding 0. Linear time and constant extra space with indexed flags.",
            "Sum counts at i−1 and i−3 unless blocked. Seed count[0]=1.",
        ),
        (
            "Quiet booths",
            "Pick nonadjacent booths on a line maximizing signed revenue. Empty selection allowed. Linear time, constant space.",
            "Compare skipping current with its value plus optimum two positions earlier.",
        ),
        (
            "Toll plaza",
            "Move right or down through signed toll grid minimizing total from top left to bottom right. Linear time in cells, one row space.",
            "Update each column from minimum above or left with special first row and column.",
        ),
        (
            "Ribbon edits",
            "Find fewest insertions and deletions converting string A to B. O(mn) time and O(n) extra space.",
            "Use prefix distances. Matching ends take diagonal, others take one plus min(left,above).",
        ),
    ],
    "Greedy": [
        (
            "Studio shifts",
            "Choose maximum count of non-overlapping positive-duration bookings with touching allowed. O(n log n) time, O(n) space.",
            "Sort by finish, accept compatible earliest ending and justify by exchange.",
        ),
        (
            "Coupon budget",
            "Buy maximum item count under budget with positive prices and one optional free item. O(n log n) time, O(n) space.",
            "Reserve most expensive as free then buy cheapest remaining items until budget fails.",
        ),
        (
            "Recharge",
            "Nonnegative reach values allow jumping forward up to that many slots. Can the final slot be reached from first? Linear time and constant space.",
            "Extend farthest reachable endpoint while current index remains reachable.",
        ),
        (
            "Ticket booths",
            "Assign one ticket per request with minimum required value. Maximize served requests. O(n log n) time and O(n) space for n total inputs.",
            "Sort both sides, give smallest sufficient ticket to smallest request.",
        ),
    ],
    "Heaps": [
        (
            "Busy docks",
            "Compute peak occupied docks for half-open positive ship visits in O(n log n) time, O(n) space.",
            "Sort starts and evict finished departures from a min heap before recording peak.",
        ),
        (
            "Packet stream",
            "After every arrival report kth largest so far or null. O(n log(k+1)) time, O(k) space.",
            "Keep the k largest with smallest at root. Retain duplicate values.",
        ),
        (
            "Cable cost",
            "Merging two cables costs their combined length. Minimize total for positive cables. O(n log n) time and O(n) space.",
            "Repeatedly combine two shortest and reinsert. Argue deepest sibling exchange.",
        ),
        (
            "Sorted feeds",
            "Merge k sorted feeds with n total entries using O(n log(k+1)) time and O(k) extra space.",
            "Keep a head per nonempty feed, break ties by feed ID, replace from same feed.",
        ),
    ],
}
