"""Real memory-limit demo using Ubuntu cgroups v2."""

import subprocess


def run_cgroup_demo(limit_mb: int = 300) -> dict:
    """Run a controlled memory-allocation process inside a systemd scope."""

    if not isinstance(limit_mb, int) or isinstance(limit_mb, bool):
        raise ValueError("limit_mb must be an integer.")

    if not 100 <= limit_mb <= 499:
        raise ValueError("Memory limit must be between 100 and 499 MB.")

    probe_command = [
        "systemd-run", "--user", "--scope", "--pipe",
        "-p", f"MemoryMax={limit_mb}M",
        "/usr/bin/true",
    ]

    try:
        probe = subprocess.run(
            probe_command,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )

        if probe.returncode != 0:
            return {
                "available": False,
                "reason": "Could not create a systemd memory-limited scope.",
                "stderr": probe.stderr,
            }

        child_script = """
import time

chunks = []
step = 50 * 1024 * 1024

for i in range(1, 10):
    chunks.append(bytearray(step))
    print(f"Allocated approximately {i * 50} MB", flush=True)
    time.sleep(0.3)

print("Allocation completed.", flush=True)
"""

        command = [
            "systemd-run", "--user", "--scope", "--pipe",
            "-p", f"MemoryMax={limit_mb}M",
            "python3", "-u", "-c", child_script,
        ]

        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )

        return {
            "available": True,
            "method": "systemd-cgroup-v2",
            "limit_mb": limit_mb,
            "returncode": result.returncode,
            "process_succeeded": result.returncode == 0,
            "nonzero_exit": result.returncode != 0,
            "stdout": result.stdout,
            "stderr": result.stderr,
        }

    except FileNotFoundError:
        return {
            "available": False,
            "reason": "systemd-run was not found.",
        }

    except subprocess.TimeoutExpired:
        return {
            "available": False,
            "reason": "Demo exceeded the 20-second timeout.",
        }

    except OSError as e:
        return {
            "available": False,
            "reason": str(e),
        }
