"""Real system stats and stress-ng control. Owner: Aiman."""


def get_live_stats() -> dict:
    raise NotImplementedError("TODO (Aiman)")


def start_stress(cpu: int, vm: int, vm_mb: int, seconds: int) -> dict:
    """Limits: cpu 0-4, vm 0-2, total memory <= 50% of RAM, seconds 1-60."""
    raise NotImplementedError("TODO (Aiman)")


def stop_stress() -> dict:
    raise NotImplementedError("TODO (Aiman)")
