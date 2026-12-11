"""Randomised checks for solution.py (needs search.py and utils.py on the path).

Run from the repository root:  python tests/test_solution.py
"""
import io
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import search
from solution import CRSproblem


def build(S, tasks):
    text = f"{S} {len(tasks)}\n" + "".join(" ".join(map(str, t)) + "\n" for t in tasks)
    prob = CRSproblem()
    prob.load(io.StringIO(text))
    return prob


def cost(tasks, sol):
    return sum(w * (st - a) for (a, p, s, w), (st, _) in zip(tasks, sol))


def valid(S, tasks, sol):
    """Every task starts after its arrival, fits in the cores and never overlaps another."""
    if sol is None or len(sol) != len(tasks):
        return False
    for (a, p, s, w), (st, v) in zip(tasks, sol):
        if st < a or v < 0 or v + s > S:
            return False
    for i in range(len(tasks)):
        for j in range(i + 1, len(tasks)):
            (_, pi, si, _), (_, pj, sj, _) = tasks[i], tasks[j]
            (ti, vi), (tj, vj) = sol[i], sol[j]
            if ti < tj + pj and tj < ti + pi and vi < vj + sj and vj < vi + si:
                return False
    return True


def brute_force(S, tasks):
    """Exhaustive search over integer start times and core windows (branch and bound)."""
    n = len(tasks)
    horizon = max(t[0] for t in tasks) + sum(t[1] for t in tasks)
    best = [float("inf")]
    order = sorted(range(n), key=lambda i: tasks[i][0])
    placed = []

    def rec(k, c):
        if c >= best[0]:
            return
        if k == n:
            best[0] = c
            return
        a, p, s, w = tasks[order[k]]
        for st in range(a, horizon + 1):
            extra = w * (st - a)
            if c + extra >= best[0]:
                break
            for v in range(S - s + 1):
                if all(not (st < t2 + p2 and t2 < st + p and v < v2 + s2 and v2 < v + s)
                       for (t2, p2, s2, v2) in placed):
                    placed.append((st, p, s, v))
                    rec(k + 1, c + extra)
                    placed.pop()

    rec(0, 0)
    return best[0]


def random_instance(rng):
    S = rng.randint(1, 5)
    n = rng.randint(1, 5)
    tasks = [(rng.randint(0, 4), rng.randint(1, 4), rng.randint(1, S), rng.randint(1, 5))
             for _ in range(n)]
    return S, tasks


def check_optimality(count, seed):
    rng = random.Random(seed)
    for k in range(count):
        S, tasks = random_instance(rng)
        sol = build(S, tasks).solve()
        assert valid(S, tasks, sol), (S, tasks, sol)
        opt = brute_force(S, tasks)
        assert cost(tasks, sol) == opt, ("not optimal", S, tasks, sol, cost(tasks, sol), opt)
    print(f"optimality: {count} random instances OK")


def check_heuristic(count, seed):
    """h must be admissible and consistent along every edge of the explored graph."""
    rng = random.Random(seed)
    for _ in range(count):
        S, tasks = random_instance(rng)
        prob = build(S, tasks)
        # exact cost-to-go by Dijkstra from every reachable state would be heavy,
        # so check consistency on all edges and admissibility against the optimum from the root
        opt = brute_force(S, tasks)
        root = search.Node(prob.initial)
        assert prob.h(root) <= opt, ("h not admissible", S, tasks)
        seen, stack = {prob.initial}, [root]
        while stack:
            node = stack.pop()
            for child in node.expand(prob):
                step = child.path_cost - node.path_cost
                assert prob.h(node) <= step + prob.h(child), ("h not consistent", S, tasks)
                if child.state not in seen:
                    seen.add(child.state)
                    stack.append(child)
        assert prob.h(search.Node(next(s for s in seen if prob.goal_test(s)))) == 0
    print(f"heuristic: {count} random instances OK")


def check_loading():
    prob = CRSproblem()
    prob.load(io.StringIO(""))
    assert prob.solve() == []
    prob = CRSproblem()
    prob.load(io.StringIO("# comment\n\n2 2  # cores, tasks\n0 3 1 2 # first\n# middle\n1 2 2 1\n"))
    assert prob.S == 2 and prob.tasks == [(0, 3, 1, 2), (1, 2, 2, 1)]
    sol = prob.solve()
    assert valid(2, prob.tasks, sol)
    prob = build(2, [(0, 2, 3, 1)])
    assert prob.solve() is None


if __name__ == "__main__":
    check_loading()
    check_optimality(300, 1)
    check_heuristic(100, 2)
