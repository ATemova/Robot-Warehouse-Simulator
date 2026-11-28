"""Tests for the load-dispersing deterministic tie-break (PIBTDispSimulation).

Guards the two properties that make it a contribution: it is bitwise
reproducible (independent of Python's hash salt / PYTHONHASHSEED), and it
recovers throughput over the canonical deterministic tie-break under
congestion.
"""
import io
import subprocess
import sys
from contextlib import redirect_stdout

from warehouse import PIBTDetSimulation
from warehouse.pibt import PIBTDispSimulation


def _q(cls, mp, n=40, steps=150, seed=0):
    with redirect_stdout(io.StringIO()):
        s = cls(map_file=mp, seed=seed, num_robots=n, algorithm="bfs",
                max_steps=steps, lifelong=True, tasks_per_robot=1)
        while s.time_step < steps:
            s.step()
        return s.collect_metrics()["tasks_completed"]


def _trace(cls, mp, n=20, steps=60):
    with redirect_stdout(io.StringIO()):
        s = cls(map_file=mp, seed=0, num_robots=n, algorithm="bfs",
                max_steps=steps, lifelong=True, tasks_per_robot=1)
        t = []
        while s.time_step < steps:
            s.step()
            t.append(tuple(r.position() for r in s.robots))
        return tuple(t)


def test_disp_reproducible_within_process(mp):
    assert _trace(PIBTDispSimulation, mp("dense")) == \
           _trace(PIBTDispSimulation, mp("dense"))


def test_disp_reproducible_across_hash_seeds(mp):
    # The dispersing key must not depend on Python's per-process hash salt.
    prog = (
        "import sys,io;sys.path.insert(0,'src')\n"
        "from contextlib import redirect_stdout\n"
        "from warehouse.pibt import PIBTDispSimulation\n"
        "buf=io.StringIO()\n"
        "with redirect_stdout(buf):\n"
        " s=PIBTDispSimulation(map_file='%s',seed=0,num_robots=20,"
        "algorithm='bfs',max_steps=40,lifelong=True,tasks_per_robot=1)\n"
        " t=[]\n"
        " \n"
        " while s.time_step<40:\n"
        "  s.step();t.append(tuple(r.position() for r in s.robots))\n"
        "print(hash(tuple(t))&0xffffffff)\n" % mp("small")
    )
    import os
    env0 = dict(os.environ, PYTHONHASHSEED="0")
    env1 = dict(os.environ, PYTHONHASHSEED="1")
    r0 = subprocess.run([sys.executable, "-c", prog], capture_output=True,
                        text=True, env=env0, cwd=_root())
    r1 = subprocess.run([sys.executable, "-c", prog], capture_output=True,
                        text=True, env=env1, cwd=_root())
    assert r0.stdout.strip() and r0.stdout.strip() == r1.stdout.strip()


def test_disp_recovers_throughput_over_canonical():
    # The recovery claim is made on the benchmark layouts (paper Table VII);
    # `tight` is where the canonical penalty is largest. The claim is about
    # average throughput, so compare totals over several seeds rather than
    # one seed, which would make the test brittle to small simulator changes.
    import os
    mp = os.path.join(_root(), "maps", "bench", "warehouse-tight.map")
    seeds = range(5)
    det = sum(_q(PIBTDetSimulation, mp, n=40, seed=s) for s in seeds)
    disp = sum(_q(PIBTDispSimulation, mp, n=40, seed=s) for s in seeds)
    assert disp > det


def _root():
    import os
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
