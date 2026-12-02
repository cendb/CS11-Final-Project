"""GSU Smart Campus Scheduler - CS 11 Final Project."""

from __future__ import annotations

import argparse
import csv
import itertools
import math
import sys
from collections import defaultdict, deque
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"


def read_csv(name: str) -> list[dict[str, str]]:
    with (DATA / name).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def parse_prereqs(text: str) -> list[str]:
    """Parse a CSV prerequisite cell into course codes."""
    if not text.strip() or text.strip().lower() == "none":
        return []
    return [course.strip() for course in text.split(",")]


def prerequisite_check(filename: str, label: str) -> None:
    rows = read_csv(filename)
    courses = {r["Course Code"]: r["Course Title"] for r in rows}
    prereqs = {r["Course Code"]: parse_prereqs(r["Prerequisites"]) for r in rows}
    external = sorted({p for ps in prereqs.values() for p in ps if p not in courses})
    # A prerequisite may be an earlier course outside this particular test table.
    # Treat it as a known prerequisite vertex with no listed prerequisites.
    for code in external:
        courses[code] = "External prerequisite (not otherwise listed in this table)"
        prereqs[code] = []
    print(f"\n{label}: courses are vertices; prerequisite links point from prerequisite to course.")
    print("Relation R (course, prerequisite):")
    for code in courses:
        print(f"  {code}: {', '.join(prereqs[code]) or 'None'}")
    if external:
        print("External prerequisite(s) treated as starting courses because their own rows are not in this table: " + ", ".join(external))
    indegree = {c: len(prereqs[c]) for c in courses}
    dependents: dict[str, list[str]] = defaultdict(list)
    for course, ps in prereqs.items():
        for p in ps:
            dependents[p].append(course)
    ready = deque(sorted(c for c, degree in indegree.items() if degree == 0))
    order: list[str] = []
    while ready:
        node = ready.popleft()
        order.append(node)
        for nxt in sorted(dependents[node]):
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                ready.append(nxt)
    if len(order) == len(courses):
        print("Valid ordering (Kahn topological sort):")
        for i, c in enumerate(order, 1):
            print(f"  {i}. {c} - {courses[c]}")
        print(f"Steps: repeatedly remove a course with in-degree 0; all {len(courses)} courses were removed, so the prerequisite graph is acyclic.")
    else:
        remaining = {c for c in courses if indegree[c] > 0}
        cycle = find_cycle(remaining, dependents)
        print("CIRCULAR PREREQUISITE DETECTED. No valid course ordering exists.")
        if cycle:
            print("Cycle: " + " -> ".join(cycle))
        print(f"Steps: topological sort removed {len(order)} of {len(courses)} courses; {len(remaining)} remain in or downstream of a cycle.")


def find_cycle(nodes: set[str], adj: dict[str, list[str]]) -> list[str]:
    """Find one directed cycle in the remaining prerequisite graph."""
    state: dict[str, int] = {}
    stack: list[str] = []

    def visit(node: str) -> list[str]:
        state[node] = 1
        stack.append(node)
        for nxt in adj[node]:
            if nxt not in nodes:
                continue
            if state.get(nxt, 0) == 0:
                found = visit(nxt)
                if found:
                    return found
            elif state.get(nxt) == 1:
                start = stack.index(nxt)
                return stack[start:] + [nxt]
        stack.pop()
        state[node] = 2
        return []
    for node in sorted(nodes):
        if state.get(node, 0) == 0:
            result = visit(node)
            if result:
                return result
    return []


def truth_eval(rule: str, p: bool, q: bool, r: bool, e: bool) -> bool:
    """Evaluate one of the eight enrollment statements for a truth assignment."""
    implies = lambda a, b: (not a) or b
    equiv = lambda a, b: a == b
    if rule == "R1":
        return implies(p and r, e)
    if rule == "R2":
        return implies(p, q or not q)
    if rule == "R3":
        return (p and not r) and r
    if rule == "R4":
        return equiv(implies(p, q), implies(not q, not p))
    if rule == "R5":
        return implies(p or q, r)
    if rule == "R6":
        return equiv(not (p and q), (not p) or (not q))
    if rule == "R7":
        return implies(p, q) and implies(q, r) and not implies(p, r)
    if rule == "R8":
        return equiv(p, q) or (r and e)
    raise ValueError(f"Unknown rule: {rule}")


def logic_module() -> None:
    rows = read_csv("rules.csv")
    print("\nLOGIC RULE VALIDATOR — truth table rows list P,Q,R,E in binary order (0=False, 1=True).")
    for row in rows:
        results = [truth_eval(row["Rule"], *bits) for bits in itertools.product((False, True), repeat=4)]
        kind = "tautology" if all(results) else "contradiction" if not any(results) else "contingency"
        print(f"\n{row['Rule']}: {row['Statement']}\nMeaning: {row['Meaning']}")
        print(" P Q R E | Result")
        for bits, answer in zip(itertools.product((False, True), repeat=4), results):
            print(" " + " ".join("1" if b else "0" for b in bits) + " | " + ("T" if answer else "F"))
        print(f"Classification: {kind} ({sum(results)} true, {16-sum(results)} false of 16 rows).")
        print("Working: evaluate ¬ first, then ∧, ∨, →, and ↔; implication is false only for T→F.")


def exam_scheduler() -> None:
    enrollments = read_csv("enrollments.csv")
    graph, students = exam_conflict_graph(enrollments)
    print("\nEXAM SCHEDULER — two subjects conflict when they share at least one student.")
    conflict_students: dict[tuple[str, str], list[str]] = defaultdict(list)
    for student, subjects in students.items():
        for a, b in itertools.combinations(sorted(subjects), 2):
            conflict_students[(a, b)].append(student)
    for (a, b), ids in sorted(conflict_students.items()):
        print(f"  {a} — {b}: {', '.join(ids)}")
    colors, attempts = minimum_coloring(graph)
    k = max(colors.values(), default=-1) + 1
    print("Color-count search: " + ", ".join(f"{n} slot(s): {'feasible' if ok else 'impossible'}" for n, ok in attempts))
    print(f"\nMinimum number of exam time slots: {k}")
    for slot in range(k):
        print(f"  Slot {slot+1}: " + ", ".join(sorted(v for v, c in colors.items() if c == slot)))
    print(f"Working: exact backtracking tests k in increasing order. All smaller counts failed and k={k} succeeded, proving the coloring is minimum. Vertices={len(graph)}, conflicts={sum(map(len, graph.values()))//2}.")


def exam_conflict_graph(enrollments: list[dict[str, str]]) -> tuple[dict[str, set[str]], dict[str, list[str]]]:
    """Build an undirected edge for each pair of subjects taken by one student."""
    graph: dict[str, set[str]] = defaultdict(set)
    students: dict[str, list[str]] = {}
    for row in enrollments:
        subjects = [s.strip() for s in row["Subjects"].split(",")]
        students[row["Student"]] = subjects
        for subject in subjects:
            graph[subject]
        for a, b in itertools.combinations(subjects, 2):
            graph[a].add(b)
            graph[b].add(a)
    return dict(graph), students


def minimum_coloring(graph: dict[str, set[str]]) -> tuple[dict[str, int], list[tuple[int, bool]]]:
    """Return an exact minimum coloring and feasibility result for each tested k."""
    if not graph:
        return {}, []
    order = sorted(graph, key=lambda v: (-len(graph[v]), v))
    attempts: list[tuple[int, bool]] = []
    for k in range(1, len(graph) + 1):
        colors: dict[str, int] = {}

        def assign(i: int) -> bool:
            if i == len(order):
                return True
            vertex = order[i]
            forbidden = {colors[n] for n in graph[vertex] if n in colors}
            for color in range(k):
                if color not in forbidden:
                    colors[vertex] = color
                    if assign(i + 1):
                        return True
                    del colors[vertex]
            return False
        feasible = assign(0)
        attempts.append((k, feasible))
        if feasible:
            return colors, attempts
    raise ValueError("Could not color graph; check that the graph data is valid.")


def campus_graph() -> dict[str, list[tuple[str, int]]]:
    """Load the undirected campus walkways and their meter distances."""
    graph: dict[str, list[tuple[str, int]]] = defaultdict(list)
    for row in read_csv("campus_map.csv"):
        a, b, distance = row["Location A"], row["Location B"], int(row["Distance (m)"])
        graph[a].append((b, distance))
        graph[b].append((a, distance))
    return graph


def shortest_path(graph: dict[str, list[tuple[str, int]]], start: str, end: str) -> tuple[list[str], int | float]:
    """Return a shortest path with Dijkstra's algorithm, or ([], infinity)."""
    if start not in graph or end not in graph:
        return [], math.inf
    if any(weight < 0 for neighbors in graph.values() for _, weight in neighbors):
        raise ValueError("Dijkstra's algorithm requires non-negative walkway distances.")
    dist = {vertex: math.inf for vertex in graph}
    prev: dict[str, str] = {}
    dist[start] = 0
    unvisited = set(graph)
    while unvisited:
        u = min(unvisited, key=lambda v: dist[v])
        if dist[u] == math.inf or u == end:
            break
        unvisited.remove(u)
        for v, w in graph[u]:
            if v in unvisited and dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
                prev[v] = u
    if dist[end] == math.inf:
        return [], math.inf
    path = [end]
    while path[-1] != start: path.append(prev[path[-1]])
    return list(reversed(path)), int(dist[end])


def traverse(graph: dict[str, list[tuple[str, int]]], start: str, depth_first: bool = False) -> list[str]:
    if start not in graph:
        return []
    seen = {start}
    order = []
    if depth_first:
        def visit(v: str) -> None:
            order.append(v)
            for nxt, _ in sorted(graph[v]):
                if nxt not in seen:
                    seen.add(nxt)
                    visit(nxt)
        visit(start)
    else:
        queue = deque([start])
        while queue:
            v = queue.popleft()
            order.append(v)
            for nxt, _ in sorted(graph[v]):
                if nxt not in seen:
                    seen.add(nxt)
                    queue.append(nxt)
    return order


def campus_module() -> None:
    graph = campus_graph()
    print("\nROUTE FINDER — walkways are undirected; edge weights are meters.")
    for target in ("Computer Lab", "Dormitory"):
        path, distance = shortest_path(graph, "Main Gate", target)
        if not path:
            print(f"No route exists from Main Gate to {target}.")
            continue
        print(f"Shortest Main Gate → {target}: {' → '.join(path)} = {distance} m")
        steps = []
        for a, b in zip(path, path[1:]):
            weight = next(w for neighbor, w in graph[a] if neighbor == b)
            steps.append(str(weight))
        print(f"  Distance check: {' + '.join(steps)} = {sum(map(int, steps))} m; found by Dijkstra's shortest-distance relaxation.")
    mst, decisions = minimum_spanning_tree(graph)
    total = sum(weight for _, _, weight in mst)
    print("Minimum spanning tree (Kruskal, add the lightest edge that does not form a cycle):")
    for a, b, weight in mst: print(f"  {a} — {b}: {weight} m")
    if graph and len(mst) == len(graph) - 1:
        print(f"Total: {total} m across {len(mst)} edges connecting {len(graph)} locations.")
    else:
        print(f"The map is disconnected; no spanning tree exists. Minimum spanning forest total: {total} m.")
    print("Kruskal edge checks (in increasing length):")
    for a, b, weight, decision in decisions:
        print(f"  {a} — {b}: {weight} m → {decision}")
    print("BFS from Main Gate (alphabetical neighbors): " + " → ".join(traverse(graph, "Main Gate")))
    print("DFS from Main Gate (alphabetical neighbors): " + " → ".join(traverse(graph, "Main Gate", True)))


def minimum_spanning_tree(graph: dict[str, list[tuple[str, int]]]) -> tuple[list[tuple[str, str, int]], list[tuple[str, str, int, str]]]:
    """Return Kruskal's minimum spanning forest and the keep/skip decisions."""
    edges = [(weight, a, b) for a, neighbors in graph.items() for b, weight in neighbors if a < b]
    parent = {vertex: vertex for vertex in graph}

    def find(vertex: str) -> str:
        while parent[vertex] != vertex:
            parent[vertex] = parent[parent[vertex]]
            vertex = parent[vertex]
        return vertex

    mst: list[tuple[str, str, int]] = []
    decisions: list[tuple[str, str, int, str]] = []
    for weight, a, b in sorted(edges):
        if weight < 0:
            raise ValueError("Walkway distances cannot be negative.")
        root_a, root_b = find(a), find(b)
        if root_a != root_b:
            parent[root_a] = root_b
            mst.append((a, b, weight))
            decisions.append((a, b, weight, "keep"))
        else:
            decisions.append((a, b, weight, "skip (would create a cycle)"))
    return mst, decisions


def perm(n: int, r: int) -> int:
    if n < 0 or r < 0 or r > n:
        return 0
    return math.factorial(n) // math.factorial(n - r)


def choose(n: int, r: int) -> int:
    if n < 0 or r < 0 or r > n:
        return 0
    return math.comb(n, r)


def count_result(cid: str, values: list[str]) -> tuple[str, int | list[int]]:
    """Calculate one Appendix A counting problem and return its formula and answer."""
    expected_lengths = {
        "C1": 2, "C2": 2, "C3": 4, "C4": 1, "C5": 1, "C6": 1,
        "C7": 2, "C8": 2, "C9": 1, "C10": 8, "C11": 2, "C12": 1,
    }
    if cid not in expected_lengths:
        raise ValueError(f"Unknown counting problem: {cid}")
    if len(values) != expected_lengths[cid]:
        raise ValueError(f"{cid} expects {expected_lengths[cid]} input value(s).")

    if cid == "C9":
        if len(values) != 1 or not values[0].strip().isalpha():
            raise ValueError("C9 expects one non-empty word containing letters only.")
        nums: list[int] = []
    else:
        try:
            nums = [int(v) for v in values]
        except ValueError as exc:
            raise ValueError("Counting inputs must be whole numbers.") from exc
        if any(n < 0 for n in nums):
            raise ValueError("Counting inputs cannot be negative.")

    def require(condition: bool, message: str) -> None:
        if not condition:
            raise ValueError(message)

    if cid == "C1":
        n, r = nums
        require(r <= n, "C1 requires 0 ≤ r ≤ n.")
        result = perm(n, r)
        return f"P({n},{r}) = {n}!/({n}-{r})! = {result}", result
    if cid == "C2":
        n, r = nums
        require(r <= n, "C2 requires 0 ≤ r ≤ n.")
        result = choose(n, r)
        return f"C({n},{r}) = {n}!/[{r}!({n}-{r})!] = {result}", result
    if cid == "C3":
        bscs, bsit, size, minimum = nums
        require(size <= bscs + bsit and minimum <= size, "C3 committee size and minimum must fit the available students.")
        terms = [
            (k, choose(bscs, k) * choose(bsit, size - k))
            for k in range(minimum, min(size, bscs) + 1)
            if 0 <= size - k <= bsit
        ]
        result = sum(value for _, value in terms)
        formula = " + ".join(
            f"C({bscs},{k})·C({bsit},{size-k})={value}"
            for k, value in terms
        ) or "0 (no valid committee composition)"
        return f"{formula} = {result}", result
    if cid == "C4":
        (n,) = nums
        result = math.factorial(n)
        return f"{n}! = {result}", result
    if cid == "C5":
        (n,) = nums
        require(n >= 1, "C5 requires at least one person.")
        result = math.factorial(n - 1)
        return f"({n}-1)! = {result}", result
    if cid == "C6":
        (n,) = nums
        require(n >= 2, "C6 requires at least two people for the specified pair.")
        result = 2 * math.factorial(n - 1)
        formula = f"2·({n}-1)! = 2·{n-1}! = {result} (pair-block order × internal pair order)"
        return formula, result
    if cid == "C7":
        letters, digits = nums
        result = 26 ** letters * 10 ** digits
        formula = f"26^{letters}·10^{digits} = {26**letters}·{10**digits} = {result} (repeats allowed)"
        return formula, result
    if cid == "C8":
        letters, digits = nums
        require(letters <= 26 and digits <= 10, "C8 allows at most 26 distinct letters and 10 distinct digits.")
        result = perm(26, letters) * perm(10, digits)
        formula = f"P(26,{letters})·P(10,{digits}) = {perm(26, letters)}·{perm(10, digits)} = {result} (no repeats)"
        return formula, result
    if cid == "C9":
        word = values[0].strip().upper()
        counts: dict[str, int] = defaultdict(int)
        for ch in word:
            counts[ch] += 1
        denominator = math.prod(math.factorial(v) for v in counts.values())
        repeated = "·".join(f"{v}!" for v in counts.values() if v > 1) or "1"
        result = math.factorial(len(word)) // denominator
        formula = f"{len(word)}!/{repeated} = {result} (divide by factorials of repeated-letter counts)"
        return formula, result
    if cid == "C10":
        total, a, b, c, ab, ac, bc, abc = nums
        require(
            a <= total and b <= total and c <= total,
            "C10 club sizes cannot exceed the total population.",
        )
        require(
            ab <= min(a, b) and ac <= min(a, c) and bc <= min(b, c),
            "C10 pairwise intersections cannot exceed either set.",
        )
        require(
            abc <= min(ab, ac, bc),
            "C10 triple intersection cannot exceed a pairwise intersection.",
        )
        minimum_triple = max(0, ab + ac - a, ab + bc - b, ac + bc - c)
        require(
            abc >= minimum_triple,
            "C10 intersections are inconsistent with non-negative regions inside the clubs.",
        )
        union = a + b + c - ab - ac - bc + abc
        require(union >= 0, "C10 inclusion-exclusion cannot produce a negative union.")
        require(union <= total, "C10 union cannot exceed the total population.")
        formula = (
            f"|A∪B∪C| = {a}+{b}+{c}-{ab}-{ac}-{bc}+{abc} = {union}; "
            f"none = {total}-{union} = {total-union}"
        )
        return formula, union
    if cid == "C11":
        n, k = nums
        require(k <= n, "C11 requires 0 ≤ k ≤ n.")
        result = choose(n, k)
        formula = f"C({n},{k}) = {n}!/[{k}!({n}-{k})!] = {result} (coefficient of x^{k}y^{n-k})"
        return formula, result
    if cid == "C12":
        (n,) = nums
        require(n <= 1000, "C12 row is limited to n ≤ 1000 to keep output manageable.")
        values_out = [choose(n, k) for k in range(n + 1)]
        formula = f"Row {n}: entries are C({n},k), k=0,...,{n}; adjacent entries follow C(n,k+1)=C(n,k)·(n-k)/(k+1)"
        return formula, values_out
    raise ValueError(f"Unknown counting problem: {cid}")


def counting_module(interactive: bool = False) -> None:
    rows = read_csv("counting.csv")
    print("\nCOUNTING CALCULATOR — formulas use factorials, permutations, combinations, or inclusion-exclusion.")
    for row in rows:
        cid = row["ID"]
        input_keys = sorted(
            (key for key in row if key and key.startswith("Input")),
            key=lambda key: int(key[5:]),
        )
        values = [row[key] for key in input_keys if row[key] not in ("", None)]
        if interactive:
            print(f"\n{cid} {row['Topic']}: {row['Problem']}")
            print("Press Enter to use Appendix A's value; type a replacement for each input.")
            for ix, value in enumerate(values, 1):
                prompt = "Word" if cid == "C9" else f"Input {ix}"
                entered = input(f"  {prompt} [{value}]: ").strip()
                if entered:
                    values[ix - 1] = entered
        try:
            formula, answer = count_result(cid, values)
        except (ValueError, TypeError) as error:
            print(f"\nInvalid input for {cid}: {error}")
            continue
        print(f"\n{cid} {row['Topic']}: {row['Problem']}")
        print(f"  Formula: {formula}")
        if cid == "C10":
            total = int(values[0])
            print(f"  At least one club: {answer}; none: {total-answer}")
        else:
            formatted_answer = ", ".join(map(str, answer)) if isinstance(answer, list) else answer
            print(f"  Answer: {formatted_answer}")


def run_all() -> None:
    prerequisite_check("courses.csv", "Appendix A1 — Course Prerequisites")
    prerequisite_check("cycle_courses.csv", "Appendix A2 — Cycle Test")
    logic_module()
    exam_scheduler()
    campus_module()
    counting_module()


def main() -> None:
    # Python on Windows may default to a legacy code page that cannot display
    # the mathematical symbols used in the truth tables and formulas.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="GSU Smart Campus Scheduler")
    parser.add_argument(
        "module",
        nargs="?",
        choices=["all", "prerequisites", "logic", "exams", "routes", "counting"],
        default="all",
    )
    parser.add_argument("--interactive", action="store_true", help="prompt for the numbers/word in the counting problems")
    args = parser.parse_args()
    if args.module == "all":
        run_all()
    elif args.module == "prerequisites":
        prerequisite_check("courses.csv", "Appendix A1 — Course Prerequisites")
        prerequisite_check("cycle_courses.csv", "Appendix A2 — Cycle Test")
    elif args.module == "logic":
        logic_module()
    elif args.module == "exams":
        exam_scheduler()
    elif args.module == "routes":
        campus_module()
    elif args.module == "counting":
        counting_module(args.interactive)


if __name__ == "__main__":
    main()
