"""CPU scheduling algorithms. Owner: Ashweena.
Each function takes a list of Process and returns a Timeline: [(pid, start, end), ...].
Never modify the input list. Lower priority number = higher priority.
"""
from collections import deque

from core.models import Process, Timeline


def _add(timeline: Timeline, pid: int, start: int, end: int) -> None:
    """Add a segment, joining it to the last one if the same job continues."""
    if timeline and timeline[-1][0] == pid and timeline[-1][2] == start:
        timeline[-1] = (pid, timeline[-1][1], end)
    else:
        timeline.append((pid, start, end))


def _pick_by(processes: list[Process], key, preemptive: bool) -> Timeline:
    """Always run the ready job with the smallest key (ties: arrival, then pid)."""
    remaining = {p.pid: p.burst for p in processes}
    waiting = list(processes)
    timeline: Timeline = []
    time = 0
    while waiting:
        ready = [p for p in waiting if p.arrival <= time]
        if not ready:                      # CPU is idle until the next arrival
            time = min(p.arrival for p in waiting)
            continue
        job = min(ready, key=lambda p: (key(p, remaining), p.arrival, p.pid))
        # Non-preemptive: run to the end. Preemptive: run 1 unit, then choose again.
        run = 1 if preemptive else remaining[job.pid]
        _add(timeline, job.pid, time, time + run)
        time += run
        remaining[job.pid] -= run
        if remaining[job.pid] == 0:
            waiting.remove(job)
    return timeline


def fcfs(processes: list[Process]) -> Timeline:
    """First Come First Served: run jobs in arrival order."""
    return _pick_by(processes, lambda p, remaining: p.arrival, False)


def sjf(processes: list[Process], preemptive: bool = False) -> Timeline:
    """Shortest Job First. Preemptive version is Shortest Remaining Time First."""
    return _pick_by(processes, lambda p, remaining: remaining[p.pid], preemptive)


def priority_scheduling(processes: list[Process], preemptive: bool = False) -> Timeline:
    """Run the job with the best (lowest) priority number."""
    return _pick_by(processes, lambda p, remaining: p.priority, preemptive)


def round_robin(processes: list[Process], quantum: int = 4) -> Timeline:
    """Each job gets at most `quantum` time units, then goes to the back.

    Jobs that arrive during a time slice join the queue BEFORE the job
    that was just stopped.
    """
    if quantum < 1:
        raise ValueError("quantum must be at least 1")
    not_arrived = deque(sorted(processes, key=lambda p: (p.arrival, p.pid)))
    remaining = {p.pid: p.burst for p in processes}
    queue: deque[int] = deque()
    timeline: Timeline = []
    time = 0

    def admit() -> None:
        while not_arrived and not_arrived[0].arrival <= time:
            queue.append(not_arrived.popleft().pid)

    while not_arrived or queue:
        if not queue:                      # CPU is idle until the next arrival
            time = max(time, not_arrived[0].arrival)
        admit()
        pid = queue.popleft()
        run = min(quantum, remaining[pid])
        _add(timeline, pid, time, time + run)
        time += run
        remaining[pid] -= run
        admit()                            # new arrivals go first
        if remaining[pid] > 0:
            queue.append(pid)
    return timeline


SCHEDULERS = {
    "fcfs": fcfs,
    "sjf": sjf,
    "priority": priority_scheduling,
    "round_robin": round_robin,
}


def run_scheduler(name: str, processes: list[Process], quantum: int = 4,
                  preemptive: bool = False) -> Timeline:
    """Single entry point used by the engine and the API.
    Raise ValueError for an unknown name or quantum < 1."""
    if name not in SCHEDULERS:
        raise ValueError(f"unknown algorithm '{name}', choose from {list(SCHEDULERS)}")
    if quantum < 1:
        raise ValueError("quantum must be at least 1")
    if name == "round_robin":
        return round_robin(processes, quantum)
    if name == "fcfs":
        return fcfs(processes)
    return SCHEDULERS[name](processes, preemptive)
