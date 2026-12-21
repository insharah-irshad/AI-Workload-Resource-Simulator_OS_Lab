"""AI workload generator. Owner: Aiman."""
import random

from core.models import Process

PROFILES = {
    "training":      {"burst": (40, 80), "memory": (4096, 8192),  "priority": 4},
    "inference":     {"burst": (2, 8),   "memory": (512, 1536),   "priority": 1},
    "preprocessing": {"burst": (10, 25), "memory": (1024, 2048),  "priority": 3},
    "llm":           {"burst": (25, 50), "memory": (6144, 10240), "priority": 2},
    "batch":         {"burst": (10, 20), "memory": (256, 1024),   "priority": 4},
}


def _job_counts(n: int, mix: dict[str, int]) -> dict[str, int]:
    """Largest-remainder method: the counts always add up to n."""
    total = sum(mix.values())
    counts = {t: n * w // total for t, w in mix.items()}
    by_remainder = sorted(mix, key=lambda t: (-(n * mix[t] % total), t))
    for t in by_remainder[: n - sum(counts.values())]:
        counts[t] += 1
    return counts


def generate_workload(n: int, mix: dict[str, int], seed: int | None = None,
                      max_arrival: int = 20) -> list[Process]:
    """Create n jobs from the mix weights. Same seed gives the same jobs."""
    if not 1 <= n <= 100:
        raise ValueError("n must be between 1 and 100")
    if set(mix) - set(PROFILES):
        raise ValueError("unknown workload type in mix")
    if any(w < 0 for w in mix.values()) or sum(mix.values()) <= 0:
        raise ValueError("weights must be >= 0 and at least one above 0")

    rng = random.Random(seed)
    jobs = []
    for wtype, count in sorted(_job_counts(n, mix).items()):
        p = PROFILES[wtype]
        low, high = p["memory"]
        for _ in range(count):
            memory = rng.randrange(low, high + 1, 64)
            jobs.append((rng.randint(0, max_arrival), wtype,
                         rng.randint(*p["burst"]), memory))

    jobs.sort(key=lambda j: (j[0], j[1]))
    seen: dict[str, int] = {}
    result = []
    for pid, (arrival, wtype, burst, memory) in enumerate(jobs, start=1):
        seen[wtype] = seen.get(wtype, 0) + 1
        result.append(Process(pid, f"{wtype.capitalize()}-{seen[wtype]}", wtype,
                              arrival, burst, memory, PROFILES[wtype]["priority"]))
    return result
