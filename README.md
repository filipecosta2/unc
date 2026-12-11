# Unc

Schedules tasks on the cores of a server so the total waiting cost `sum(w * (start - arrival))` is minimal, using A\* (`search.astar_search`).

Each task is `(arrival, duration, cores, weight)` and needs `cores` adjacent cores. `solve()` returns `(start_time, first_core)` per task, in input order, or `None` if a task needs more cores than exist.

## Example

3 cores and tasks `(arrival, duration, cores, weight)`: A `(0,3,2,1)`, B `(0,2,1,5)`, C `(1,2,3,2)`.

```
time    0   1   2   3   4
core 0  B   B   .   C   C
core 1  A   A   A   C   C
core 2  A   A   A   C   C
```

A and B start on arrival. C needs all 3 cores, so it waits from 1 to 3: cost `2 * 2 = 4`. `solve()` returns `[(0, 1), (0, 0), (3, 0)]`.

A\* explores the possible orders step by step, always expanding the state with the lowest `cost so far + h`. Since `h` never overestimates, the first complete schedule it reaches is optimal.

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
