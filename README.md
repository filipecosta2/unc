# Unc

Schedules tasks on the cores of a server so the total waiting cost `sum(w * (start - arrival))` is minimal, using A\* (`search.astar_search`).

Each task is `(arrival, duration, cores, weight)` and needs `cores` adjacent cores. `solve()` returns `(start_time, first_core)` per task, in input order, or `None` if a task needs more cores than exist.

## The idea in plain words

- A computer has a few **cores** (think: workers).
- **Tasks** show up over time. Each one needs some workers at once, for some time.
- A task that has to wait is annoying. Important tasks (high weight) are more annoying to keep waiting.
- **Goal:** pick when and where each task runs so the total annoyance is as small as possible.

## Example

3 workers (cores). 3 tasks:

| Task | Arrives at | Runs for | Workers needed | Importance |
|------|-----------|----------|----------------|-----------|
| A    | 0         | 3        | 2              | 1         |
| B    | 0         | 2        | 1              | 5         |
| C    | 1         | 2        | 3              | 2         |

Each column below is one moment in time:

```
time      0   1   2   3   4
worker 0  B   B   .   C   C
worker 1  A   A   A   C   C
worker 2  A   A   A   C   C
```

1. At time 0, A and B arrive and there is room for both, so they start. No waiting.
2. At time 1, C arrives but needs all 3 workers, and A and B are still busy.
3. C waits until time 3. That is 2 minutes of waiting x importance 2 = **cost 4**.
4. No other order does better, so this is the answer.

`solve()` returns, for each task, `(start time, first worker)`: `[(0, 1), (0, 0), (3, 0)]`.

## How the program finds the best plan

It tries one decision at a time (start this task here, or wait), like a maze where each step is a choice. Trying every path would take forever, so before each step it guesses "how much waiting is still unavoidable?" and follows the cheapest-looking path first (this is A\*). The guess is never too pessimistic, so the first complete plan it finishes is guaranteed to be the best.

## How the cost is calculated

**Real cost** of a plan: for every task, `importance x (start time - arrival time)`, then add them up.

| Task | Start - Arrival | x Importance | Cost |
|------|-----------------|--------------|------|
| A    | 0 - 0 = 0       | x 1          | 0    |
| B    | 0 - 0 = 0       | x 5          | 0    |
| C    | 3 - 1 = 2       | x 2          | 4    |

Total = **4**. In the code, this is added as time passes: every time we "wait" `dt`, we pay `dt x (importance of everyone who has arrived but not started)`.

**The guess (`h`)**: for each task still waiting, ask "when is the earliest it could possibly start?" looking only at what is running now, then multiply by its importance.

Example: at time 1, A and B are running (A has 2 left, B has 1 left) and C is waiting. C needs all 3 workers, so it cannot start before A finishes, which is in 2 time units. Guess = `2 x 2 = 4`.

The program ranks every option by `cost so far + guess`. Here that is `0 + 4 = 4`, which turns out to be exactly right. The guess can be too low but never too high, and that is why the first full plan it finishes is the best.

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
