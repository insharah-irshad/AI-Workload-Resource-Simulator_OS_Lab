"""Real priority demo with nice values. Owner: Ashweena."""
import os
import subprocess
import sys
import time

import psutil

NICE_VALUES = (0, 5, 10)


def run_nice_demo(seconds: int = 5) -> dict:
    """Run busy processes on ONE core with different nice values and
    measure how much CPU time each one gets."""
    if not 1 <= seconds <= 10:
        raise ValueError("seconds must be 1 to 10")
    if not hasattr(os, "sched_setaffinity"):
        return {"available": False, "reason": "This demo needs Linux."}

    core = min(os.sched_getaffinity(0))
    workers = []
    try:
        for value in NICE_VALUES:
            worker = subprocess.Popen([sys.executable, "-c", "while True: pass"])
            workers.append(worker)
            os.sched_setaffinity(worker.pid, {core})   # all compete for one core
            os.setpriority(os.PRIO_PROCESS, worker.pid,
                           os.getpriority(os.PRIO_PROCESS, 0) + value)

        handles = [psutil.Process(w.pid) for w in workers]
        before = [sum(h.cpu_times()[:2]) for h in handles]
        time.sleep(seconds)
        used = [sum(h.cpu_times()[:2]) - b for h, b in zip(handles, before)]
    except (OSError, psutil.Error) as e:
        return {"available": False, "reason": str(e)}
    finally:
        for worker in workers:                          # always clean up
            worker.kill()
            worker.wait()

    total = sum(used) or 1
    return {"available": True,
            "results": [{"nice": n, "cpu_seconds": round(u, 2),
                         "share_pct": round(u / total * 100, 1)}
                        for n, u in zip(NICE_VALUES, used)]}
