"""CPU scheduling algorithms. Owner: Ashweena.
Each function takes a list of Process and returns a Timeline: [(pid, start, end), ...].
Never modify the input list. Lower priority number = higher priority.
"""
from core.models import Process, Timeline


def fcfs(processes: list[Process]) -> Timeline:
    raise NotImplementedError("TODO (Ashweena)")


def sjf(processes: list[Process], preemptive: bool = False) -> Timeline:
    raise NotImplementedError("TODO (Ashweena)")


def priority_scheduling(processes: list[Process], preemptive: bool = False) -> Timeline:
    raise NotImplementedError("TODO (Ashweena)")


def round_robin(processes: list[Process], quantum: int = 4) -> Timeline:
    raise NotImplementedError("TODO (Ashweena)")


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
    raise NotImplementedError("TODO (Ashweena)")
