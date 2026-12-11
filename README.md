# Unc

Schedules tasks on the cores of a server so the total waiting cost `sum(w * (start - arrival))` is minimal, using A\* (`search.astar_search`).

Each task is `(arrival, duration, cores, weight)` and needs `cores` adjacent cores. `solve()` returns `(start_time, first_core)` per task, in input order, or `None` if a task needs more cores than exist.

## ELI5

Imagine a row of seats at a cinema and groups of friends arriving at different times. Each group needs a few seats next to each other for a set time, and some groups are more impatient (higher weight) than others. We want to seat everyone so the total impatience while waiting is as low as possible.

The program tries seating choices one step at a time, always continuing with the most promising option. To judge "promising" it adds up what has already been waited plus a guess of how much more waiting is unavoidable. The guess is never too pessimistic, so the first complete plan it finishes is guaranteed to be the best one.

## How it works

```mermaid
flowchart LR
    F[input file] -->|load| P[CRSproblem]
    P -->|solve| A["A* with h"]
    A -->|"actions / result / path_cost"| S[(states)]
    A --> R["[(start, core), ...]"]
```

**State** `(t, busy, pending, freed)`
- `t`: current time (frozen once every task has arrived, so equal states are merged)
- `busy`: remaining run time of each core (0 = free)
- `pending`: tasks not started yet
- `freed`: cores that became free at this exact moment

**Actions**
- `("start", i, v)`: start task `i` on cores `v .. v+s-1`. Allowed only if the cores are free and the task has just arrived or one of its cores was just freed (otherwise it could have started earlier). Identical tasks are tried in index order only.
- `("wait", dt)`: jump to the next arrival or completion.

**Cost**: starting is free; waiting `dt` costs `dt * (sum of weights of arrived, unstarted tasks)`.

**Heuristic `h`** (admissible and consistent): for each pending task, `w * (earliest possible wait)` considering only the running tasks. Tasks using more than half of the cores can never overlap, so for them a second bound is used and the larger one is kept.

## Tests

```
python tests/test_solution.py
```

Needs AIMA `search.py` and `utils.py` next to `solution.py` (CI downloads them). Compares `solve()` with a brute-force solver on random instances and checks `h` on every edge of the search graph.
