"""Memory-aware simulation engine. Owner: Insharah."""

from dataclasses import replace

from core.memory_manager import allocate, free_block, try_allocate
from core.scheduler import run_scheduler
from core.metrics import compute_metrics
from core.models import Process


def run_simulation(
    processes: list[Process],
    total_mb: int,
    fit: str,
    algorithm: str,
    quantum: int = 4,
    preemptive: bool = False,
) -> dict:
    """
    Run a memory-aware CPU simulation.

    Processes are admitted in memory batches. Each batch is scheduled,
    its memory is released, and waiting processes are admitted next.

    Original arrival times are preserved for metric calculation.
    """

    if not processes:
        memory = allocate([], total_mb, fit)

        return {
            "processes": [],
            "memory": memory,
            "timeline": [],
            "metrics": compute_metrics([], []),
            "waiting_for_memory": [],
            "rejected": [],
        }

    # Map process IDs to their original Process objects.
    process_map = {p.pid: p for p in processes}

    if len(process_map) != len(processes):
        raise ValueError("Process IDs must be unique.")

    # Initial memory allocation.
    memory = allocate(processes, total_mb, fit)

    rejected = list(memory["rejected"])
    waiting_queue = list(memory["waiting_pids"])

    # Identify initially admitted processes.
    admitted_pids = [
        block["pid"] for block in memory["blocks"]
    ]

    # Track jobs that had to wait for memory.
    waiting_for_memory = list(waiting_queue)

    combined_timeline = []
    wave_start = 0

    # Process memory batches until all jobs have been handled.
    while admitted_pids:

        # Prepare jobs for the current batch.
        current_jobs = []

        for pid in admitted_pids:
            original = process_map[pid]

            effective_arrival = max(original.arrival, wave_start)

            current_jobs.append(
                replace(original, arrival=effective_arrival)
            )

        # Schedule current batch.
        timeline = run_scheduler(
            algorithm,
            current_jobs,
            quantum,
            preemptive,
        )

        combined_timeline.extend(timeline)

        # Verify every admitted process completed its full CPU burst.
        executed_time = {}

        for pid, start, end in timeline:
            executed_time[pid] = executed_time.get(pid, 0) + (end - start)

        incomplete = [
            pid for pid in admitted_pids
            if executed_time.get(pid, 0) != process_map[pid].burst
        ]

        if incomplete:
            raise RuntimeError(
                f"Scheduler did not fully execute processes: {sorted(incomplete)}"
            )

        # Find when the current batch finishes.
        wave_end = max(
            (end for _, _, end in timeline),
            default=wave_start,
        )

        # Release memory of completed processes.
        for pid in admitted_pids:
            memory = free_block(memory, pid)

        # Try admitting waiting processes into released memory.
        next_admitted = []
        still_waiting = []

        for pid in waiting_queue:
            process = process_map[pid]

            allocated = try_allocate(
                memory,
                pid,
                process.memory_mb,
                fit,
            )

            if allocated:
                next_admitted.append(pid)
            else:
                still_waiting.append(pid)

        # Move to the next batch.
        admitted_pids = next_admitted
        waiting_queue = still_waiting
        wave_start = wave_end

        # Safety check: prevent an infinite loop.
        if not admitted_pids and waiting_queue:
            raise RuntimeError(
                "Unable to admit remaining processes into available memory."
            )

    # Calculate metrics using ORIGINAL processes.
    combined_timeline.sort(
        key=lambda segment: (segment[1], segment[0])
    )

    metrics = compute_metrics(
        processes,
        combined_timeline,
    )

    return {
        "processes": processes,
        "memory": memory,
        "timeline": combined_timeline,
        "metrics": metrics,
        "waiting_for_memory": waiting_for_memory,
        "rejected": rejected,
    }
