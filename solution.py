import search

class CRSproblem(search.Problem):
    
    def __init__(self):
        """Method that instantiates your class.
        You can change the content of this.
        self.initial is where the initial state of the CRS problem should be saved"""
        search.Problem.__init__(self,None)
        self.S = 0
        self.tasks =[]
        
    def next_event(self, state):
        """Returns the time until the next arrival or completation, or None if there is none"""
        t, busy, pending, freed = state
        times = [r for r in busy if r>0]
        times += [self.tasks[i][0] -t for i in pending if self.tasks[i][0]>t]
        return min(times) if times else None
    def has_twin_before(self,i,pending):
        """Returns True if an identical task with a smaller index has not started yet"""
        for j in pending:
            if j <i and self.tasks[j]==self.tasks[i]:
                return True
        return False
    def actions(self, state):
        """Returns the list of actions that can be executed in the given
        state"""
        t, busy, pending, freed = state
        actions = []
        for i in pending:
            if self.has_twin_before(i,pending):
                continue
            a, p, s, w = self.tasks[i]
            if a<= t:
                for v in range(self.S - s +1):
                    cores = range(v, v+s)
                    if  not all(busy[c] == 0 for c in cores):
                        continue
                    # a task can only start if it has just arrived or one of its cores has just been freed
                    # otherwise it could have already started 
                    if t != a and not any(c in freed for c in cores):
                        continue
                    actions.append(("start",i,v))
        if self.next_event(state) is not None:
            actions.append(("wait",))
        return actions
    def result(self, state, action):
        """Returns the state that results from executing the given action
        in the given state"""
        t, busy, pending, freed = state
        if action[0] == "wait":
            dt = self.next_event(state)
            t += dt
            freed = tuple(c for c in range(self.S) if busy[c]== dt)
            busy=tuple(max(r -dt, 0)for r in busy)
        else:
            _, i, v = action
            a,p,s,w = self.tasks[i]
            busy=busy[:v]+ (p,) * s+ busy[v+s:]
            pending = tuple(j for j in pending if j != i)
            freed = tuple(c for c in freed if not v<= c< v+s)
        # we create this so that when every pending task has already arrived we can stop the clock and do not 
        # repeat the same state but we add 1 so that it does not recognize it as if it has just arrived
        if pending:
            t = min(t, max(self.tasks[j][0] for j in pending)+1)
        return (t, busy, pending, freed)
    def goal_test(self, state):
        """Returns True if the state is a goal"""
        return len(state[2]) == 0
    
    def path_cost(self, c , state1, action, state2):
        """Returns the cost of a path that arrives at state2 from state1
        via action, assuming cost c to get up to state1"""
        if action[0] == "start":
            return c 
        # waiting :the tasks that have arrived and not started pay their weight
        dt = self.next_event(state1)
        t, busy, waiting, freed = state1
        sum_weight = sum(self.tasks[i][3] for i in waiting if self.tasks[i][0] <= t)
        return c + (dt*sum_weight)

    def h(self, node):
        """Heuristic: an estimate of the waiting cost that is still left.
        A pending task can not start before it arrives and before there is
        a free window of s cores next to each other. Here we only look at the
        tasks that are already running (we ignore the other pending tasks),
        so the real wait can only be bigger. We add w * (that wait) for every
        pending task.
        Big tasks (more than half of the cores) can never run at the same time,
        so only one of them can go first and all the others have to wait at least
        until the shortest big task ends. In the best case the one that goes first
        is the heaviest one. We also compute this wait and keep the bigger of the
        two values (both are relaxed problems, so the max is still admissible).
        It never overestimates, so it is admissible. It is also consistent:
        when we wait dt every wait goes down by at most dt, and the arrived
        tasks pay w*dt for it, and starting a task only makes the others wait more."""
        t, busy, pending, freed = node.state
        total = 0
        big = []
        for i in pending:
            a,p,s,w = self.tasks[i]
            # the best window is the one whose last core to be freed is freed first
            free_at = min(max(busy[v:v+s]) for v in range(self.S - s +1))
            arrives = max(a - t, 0)
            start = max(free_at, arrives)
            if 2*s > self.S:
                big.append((start, arrives, p, w))
            else:
                total += w*(start - arrives)
        if big:
            # each big task on its own
            alone = sum(w*(start - arrives) for (start, arrives, p, w) in big)
            # big tasks go one after another: they all start at now or later,
            # and all except the first one also wait the shortest big task
            now = min(start for (start, arrives, p, w) in big)
            shortest = min(p for (start, arrives, p, w) in big)
            heaviest = max(w for (start, arrives, p, w) in big)
            in_a_row = sum(w*(now - arrives) for (start, arrives, p, w) in big)
            in_a_row += shortest*(sum(w for (start, arrives, p, w) in big) - heaviest)
            total += max(alone, in_a_row)
        return total
    
    def solve(self):
        """Calls the informed search algorithm chosen (A* with the heuristic h).
        Returns a solution using the specified format"""
        if any(t[2] > self.S for t in self.tasks):
            return None
        node= search.astar_search(self, self.h)
        if node is None:
            return None
        # t may be frozen in the states,so we replay the actions
        sol = [None]*len(self.tasks)
        state = self.initial
        now = 0
        for action in node.solution():
            if action[0]== "wait":
                now += self.next_event(state)
            else:
                (_, i, v) = action
                sol[i]=(now, v)
            state = self.result(state,action)
        return sol
    
    def load(self, fh):
        """Loads a CRS problem from the file object fh.
        It may initialize self.initial here"""
        lines = [line.split('#')[0].split() for line in fh]
        lines = [line for line in lines if line]
        # if we encounter an empty file we give an empty list
        if len(lines) == 0:
            self.initial = (0,(),(),())
            return
        self.S, n=int(lines[0][0]), int(lines[0][1])
        self.tasks = [tuple(int(x) for x in line) for line in lines[1:n +1]]
        self.initial = (0, (0,)* self.S, tuple(range(n)), ())
