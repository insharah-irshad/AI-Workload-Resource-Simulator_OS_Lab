"""Memory management. Owner: Insharah."""
from core.models import Process


def allocate(processes: list[Process], total_mb: int, strategy: str) -> dict:
    """strategy: first_fit | best_fit | worst_fit. Returns a MemoryResult dict."""
    raise NotImplementedError("TODO (Insharah)")


def free_block(result: dict, pid: int) -> dict:
    """Free a job's block and merge adjacent holes."""
    raise NotImplementedError("TODO (Insharah)")


def compact(result: dict) -> dict:
    """Slide all blocks to the start; leave one hole at the end."""
    raise NotImplementedError("TODO (Insharah)")


def simulate_paging(reference_string: list[int], frames: int, algorithm: str) -> dict:
    """algorithm: fifo | lru | optimal."""
    raise NotImplementedError("TODO (Insharah)")
