"""Performance metrics. Owner: Aiman."""
from core.models import Process, Timeline


def compute_metrics(processes: list[Process], timeline: Timeline) -> dict:
    """Per-process and average metrics. Jobs that never ran are skipped."""
    segments = sorted(timeline, key=lambda s: s[1])
    first: dict[int, int] = {}
    last: dict[int, int] = {}
    for pid, start, end in segments:
        first.setdefault(pid, start)
        last[pid] = max(end, last.get(pid, end))

    ran = [p for p in processes if p.pid in last]
    rows = []
    for p in ran:
        turnaround = last[p.pid] - p.arrival
        rows.append({"pid": p.pid, "completion": last[p.pid],
                     "turnaround": turnaround, "waiting": turnaround - p.burst,
                     "response": first[p.pid] - p.arrival})

    def average(key: str) -> float:
        return round(sum(r[key] for r in rows) / len(rows), 2) if rows else 0

    makespan = utilization = throughput = 0
    if rows:
        end = max(last.values())
        makespan = end - min(p.arrival for p in ran)
        busy = sum(e - s for _, s, e in segments)
        utilization = round(busy / (end - segments[0][1]) * 100, 2)
        throughput = round(len(rows) / makespan, 4)

    switches = sum(a[0] != b[0] for a, b in zip(segments, segments[1:]))
    return {"per_process": rows, "avg_waiting": average("waiting"),
            "avg_turnaround": average("turnaround"),
            "avg_response": average("response"),
            "cpu_utilization_pct": utilization, "throughput": throughput,
            "makespan": makespan, "context_switches": switches}
