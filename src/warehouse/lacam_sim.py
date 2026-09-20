"""Lifelong LaCAM planner for the throughput/reproducibility study.

Wraps the validated LaCAM one-step configuration generator (lacam.py) in the
same lifelong loop as PIBTSimulation, so LaCAM can be compared to PIBT and
PIBT-det on identical maps, spawns, tasks, and seeds. Task assignment,
replenishment, metrics, and the random/deterministic tie-break switch are all
inherited unchanged.

Per timestep, LaCAM computes a next configuration toward each robot's current
target using the low-level generator; when the greedy configuration makes no
progress it tries a shallow set of single-agent constraints (the lazy
constraint idea of LaCAM applied online), preferring a configuration that
advances the most blocked agents. Deterministic vs random tie-breaking is the
same switch used for PIBT, so the reproducibility comparison is apples-to-apples.
"""
from .lacam import DistTable, _pibt_config
from .pibt import PIBTSimulation
from .robot import Robot


class LaCAMSimulation(PIBTSimulation):
    deterministic = False   # random tie-break by default; subclass flips it

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._dist = DistTable(self.grid)

    def step(self):
        self.time_step += 1
        if self.lifelong:
            self._replenish_tasks()
        self.scheduler.assign_tasks(self.robots)

        robots = self.robots
        n = len(robots)
        config = [r.position() for r in robots]
        goals = [self._goal(r) for r in robots]
        priorities = [r._pibt_wait for r in robots]
        rng = None if self.deterministic else self._tie_rng

        # Greedy one-step configuration.
        nxt = _pibt_config(self.grid, self._dist, config, goals,
                           priorities, {}, rng)

        # If nothing advanced, try shallow single-agent constraints (LaCAM's
        # lazy constraint idea, online): pin the most-blocked agent to each of
        # its goal-ward neighbours and keep the first configuration that makes
        # more agents advance.
        def advanced(cfg):
            return sum(1 for i in range(n)
                       if cfg[i] != config[i]
                       and self._dist.d(cfg[i], goals[i])
                       < self._dist.d(config[i], goals[i]))

        best = nxt
        if nxt is None or advanced(_asdict(nxt, n, config)) == 0:
            # order agents by remaining distance (most stuck first)
            stuck = sorted(range(n),
                           key=lambda i: -self._dist.d(config[i], goals[i]))
            tried = 0
            for i in stuck[:min(4, n)]:
                cur = config[i]
                cands = list(self.grid.neighbors(*cur))
                cands.sort(key=lambda v: self._dist.d(v, goals[i]))
                for v in cands[:2]:
                    cand = _pibt_config(self.grid, self._dist, config, goals,
                                        priorities, {i: v}, rng)
                    if cand is not None:
                        cd = _asdict(cand, n, config)
                        if best is None or advanced(cd) > advanced(
                                _asdict(best, n, config)):
                            best = cand
                    tried += 1
                    if tried >= 8:
                        break
                if tried >= 8:
                    break
            nxt = best

        if nxt is None:
            nxt = {i: config[i] for i in range(n)}   # all stay (safety)

        # Apply, mirroring PIBT accounting exactly.
        for i, r in enumerate(robots):
            cell = nxt[i]
            if cell != r.position():
                r.x, r.y = cell
                r.steps_taken += 1
                r.history.append(cell)
                if r.state != Robot.IDLE and cell == goals[i]:
                    self._arrive(r)
                    r._pibt_wait = 0
            else:
                if r.state == Robot.IDLE:
                    r.tick_idle()
                else:
                    r.tick_wait()
                    r._pibt_wait += 1


class LaCAMDetSimulation(LaCAMSimulation):
    """LaCAM with a deterministic (canonical) tie-break -- reproducible."""
    deterministic = True


def _asdict(cfg, n, fallback):
    """Normalise a config (dict i->cell) into a plain list-like dict."""
    if cfg is None:
        return {i: fallback[i] for i in range(n)}
    return cfg
