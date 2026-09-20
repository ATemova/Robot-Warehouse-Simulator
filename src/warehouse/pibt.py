"""PIBT (Priority Inheritance with Backtracking) baseline.

Re-implements PIBT [Okumura et al., IJCAI 2019] inside the same simulator so
it runs on identical maps, spawns, tasks, and seeds as the proposed
reservation framework -- differences in W and Q therefore reflect the
algorithm, not sampling.

PIBT decides one move per agent per timestep:
  * agents are processed in a deterministic priority order (tasked before
    idle, longer-waiting first, lower id as final tie-break);
  * each agent picks the neighbour (or stay) minimising BFS distance to its
    goal, skipping cells already reserved this step and the cell of the agent
    that pushed it (swap avoidance);
  * if the chosen cell holds a lower-priority, still-undecided agent, that
    agent inherits priority and must plan first (recursion); if it cannot
    vacate, the pusher backtracks to its next-best cell.

The only non-deterministic element is the tie-break among candidate cells of
equal distance-to-goal -- the standard PIBT behaviour. We instrument how often
that fires (fraction of timesteps in which at least one agent broke such a
tie), which is exactly the quantity the paper reports and the reason PIBT
does not reproduce identical trajectories across unseeded runs.
"""
import random
from collections import deque

from .robot import Robot
from .simulation import Simulation


class PIBTSimulation(Simulation):
    # When True, ties among equal-distance candidate cells are broken
    # deterministically (by canonical cell order) instead of at random.
    # This yields a reproducible PIBT variant -- the baseline the paper
    # identifies as the natural reproducibility-matched comparison.
    deterministic = False

    # Deterministic tie-break ordering key over candidate cells (x, y).
    # Default is canonical ascending; subclasses/experiments override it to
    # test whether an observed effect is intrinsic to determinism or an
    # artifact of one particular fixed order.
    def det_key(self, cell, agent, goal):
        # Canonical order: every agent prefers the same cell ordering. This
        # is the baseline deterministic tie-break (induces correlated jams).
        return cell

    def __init__(self, *args, tie_rng=None, **kwargs):
        super().__init__(*args, **kwargs)
        self._dcache = {}          # goal cell -> BFS distance field
        self._tie_timesteps = 0    # timesteps with >=1 tie situation
        self._tie_events = 0       # total agent-level tie situations
        # Tie-break RNG. Defaults to the global (seeded) stream so existing
        # behaviour is unchanged; pass an independent Random to model an
        # unseeded production deployment where tie entropy is not fixed.
        self._tie_rng = tie_rng if tie_rng is not None else random
        for r in self.robots:
            r._pibt_wait = 0       # priority accumulator

    # ---- distance to goal (BFS field, cached per goal) ---------------

    def _dist_field(self, goal):
        field = self._dcache.get(goal)
        if field is None:
            field = {goal: 0}
            q = deque([goal])
            while q:
                u = q.popleft()
                for v in self.grid.neighbors(*u):
                    if v not in field:
                        field[v] = field[u] + 1
                        q.append(v)
            self._dcache[goal] = field
        return field

    def _dist(self, cell, goal):
        return self._dist_field(goal).get(cell, 10 ** 9)

    def _goal(self, r):
        t = r.current_target()
        return t if t is not None else r.position()

    # ---- one PIBT timestep ------------------------------------------

    def step(self):
        self.time_step += 1
        if self.lifelong:
            self._replenish_tasks()
        self.scheduler.assign_tasks(self.robots)

        goals = {r.id: self._goal(r) for r in self.robots}
        occupied_now = {r.position(): r for r in self.robots}

        # Deterministic priority: tasked first, longer wait first, low id last.
        order = sorted(
            self.robots,
            key=lambda r: (r.state != Robot.IDLE, r._pibt_wait, -r.id),
            reverse=True,
        )

        reserved = {}   # next cell -> robot
        decided = {}    # robot id -> chosen next cell
        tied_this_step = set()

        for r in order:
            if r.id not in decided:
                self._pibt(r, None, goals, occupied_now,
                           reserved, decided, tied_this_step)

        if tied_this_step:
            self._tie_timesteps += 1
            self._tie_events += len(tied_this_step)

        # Apply chosen moves and update task/accounting state.
        for r in self.robots:
            nxt = decided[r.id]
            if nxt != r.position():
                r.x, r.y = nxt
                r.steps_taken += 1
                r.history.append(nxt)
                if r.state != Robot.IDLE and nxt == goals[r.id]:
                    self._arrive(r)
                    r._pibt_wait = 0
            else:
                if r.state == Robot.IDLE:
                    r.tick_idle()
                else:
                    r.tick_wait()
                    r._pibt_wait += 1

    def _pibt(self, ai, pusher, goals, occupied_now,
              reserved, decided, tied_this_step):
        goal = goals[ai.id]

        # An agent already on its goal is not making a routing decision.
        if ai.position() == goal:
            cands = [ai.position()] + self.grid.neighbors(*ai.position())
        else:
            cands = self.grid.neighbors(*ai.position()) + [ai.position()]

        cands.sort(key=lambda v: self._dist(v, goal))

        # A tie "fires" only when the best distance is strictly better than
        # staying (the agent wants to move) AND >=2 cells share that best
        # distance -- i.e. the random choice actually affects the trajectory.
        if ai.position() != goal:
            best_d = self._dist(cands[0], goal)
            n_best = sum(1 for v in cands if self._dist(v, goal) == best_d)
            if n_best > 1 and best_d < self._dist(ai.position(), goal):
                tied_this_step.add(ai.id)

        ordered = []
        i = 0
        while i < len(cands):
            j = i
            d = self._dist(cands[i], goal)
            while j < len(cands) and self._dist(cands[j], goal) == d:
                j += 1
            group = cands[i:j]
            if len(group) > 1:
                if self.deterministic:
                    group.sort(key=lambda v: self.det_key(v, ai, goal))
                else:
                    self._tie_rng.shuffle(group)  # random tie-break
            ordered.extend(group)
            i = j

        for v in ordered:
            if v in reserved:
                continue
            if pusher is not None and v == pusher.position():
                continue  # would swap with the agent that pushed us

            reserved[v] = ai
            occ = occupied_now.get(v)
            if occ is not None and occ is not ai and occ.id not in decided:
                if self._pibt(occ, ai, goals, occupied_now,
                              reserved, decided, tied_this_step):
                    decided[ai.id] = v
                    return True
                del reserved[v]      # occ could not vacate -> backtrack
                continue
            decided[ai.id] = v
            return True

        # No feasible move: stay in place.
        reserved[ai.position()] = ai
        decided[ai.id] = ai.position()
        return False

    def _arrive(self, r):
        if r.state == Robot.TO_PICKUP:
            r.state = Robot.TO_DROPOFF
        elif r.state == Robot.TO_DROPOFF:
            if r.task:
                r.task.completed = True
                r.task.status = "COMPLETED"
            r.tasks_completed += 1
            r.task = None
            r.state = Robot.IDLE

    # ---- metrics (adds tie-break stats; PIBT is deadlock-free) -------

    def collect_metrics(self):
        m = super().collect_metrics()
        m["deadlocks"] = 0
        m["tie_timesteps"] = self._tie_timesteps
        m["tie_fraction"] = (self._tie_timesteps / self.time_step
                             if self.time_step else 0.0)
        return m


class PIBTDetSimulation(PIBTSimulation):
    """PIBT with a deterministic tie-break (canonical cell order).

    Reproducible from its seed like the proposed framework, but retains
    PIBT's priority-inheritance pushing. This is the reproducibility-matched
    baseline: it isolates the throughput cost of statelessness/auditability
    from the throughput cost of determinism alone.
    """
    deterministic = True


class PIBTDispSimulation(PIBTSimulation):
    """PIBT with a LOAD-DISPERSING deterministic tie-break.

    Fully deterministic and reproducible -- the tie-break is a pure function
    of (agent id, goal, cell) -- but decorrelated across agents: a fixed hash
    gives each agent its own stable preference among equal-distance cells, so
    agents do not all funnel toward the same cell. The aim is to recover the
    throughput canonical ordering gives up while keeping bitwise
    reproducibility.
    """
    deterministic = True

    def det_key(self, cell, agent, goal):
        # Explicit deterministic hash (not Python's salted hash()) so the
        # ordering is identical across processes and interpreters -- the
        # reproducibility guarantee must not depend on CPython internals.
        x, y = cell
        gx, gy = goal
        h = (agent.id * 2654435761 + gx * 40503 + gy * 2246822519
             + x * 3266489917 + y * 668265263) & 0xFFFFFFFF
        h ^= (h >> 15)
        h = (h * 2246822519) & 0xFFFFFFFF
        h ^= (h >> 13)
        return h
