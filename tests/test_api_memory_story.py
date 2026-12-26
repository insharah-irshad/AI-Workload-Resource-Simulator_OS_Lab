from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)

# 6 jobs on 16 GB: jobs 5 and 6 must wait. Freeing jobs 2 and 4 leaves 2048 MB free
# in two holes of 1024 MB, so neither waiting job fits until memory is compacted.
STORY = [(1, 6144), (2, 1024), (3, 8192), (4, 768), (5, 1536), (6, 2048)]


def proc(pid, mem):
    return {"pid": pid, "name": f"J{pid}", "workload_type": "batch",
            "arrival": 0, "burst": 5, "memory_mb": mem, "priority": 1}


def story_memory():
    body = {"processes": [proc(pid, mem) for pid, mem in STORY],
            "total_ram_mb": 16384, "strategy": "best_fit"}
    return client.post("/api/simulate/memory", json=body).json()


def waiting_jobs(mem):
    sizes = dict(STORY)
    return [{"pid": pid, "memory_mb": sizes[pid]} for pid in mem["waiting_pids"]]


def test_fragmentation_story_end_to_end():
    mem = story_memory()
    assert mem["waiting_pids"] == [5, 6]

    mem = client.post("/api/simulate/free", json={"memory": mem, "pids": [2, 4]}).json()
    assert mem["free_mb"] == 2048
    assert mem["largest_free_mb"] == 1024
    assert mem["external_fragmentation_pct"] == 50.0

    tried = client.post("/api/simulate/admit",
                        json={"memory": mem, "jobs": waiting_jobs(mem)}).json()
    assert tried["admitted_pids"] == []

    mem = client.post("/api/simulate/compact", json={"memory": mem}).json()
    assert mem["external_fragmentation_pct"] == 0.0

    done = client.post("/api/simulate/admit",
                       json={"memory": mem, "jobs": waiting_jobs(mem)}).json()
    assert done["admitted_pids"] == [5]
    assert done["waiting_pids"] == [6]


def test_free_unknown_pid_is_422():
    r = client.post("/api/simulate/free", json={"memory": story_memory(), "pids": [99]})
    assert r.status_code == 422


def test_admit_rejects_job_already_in_memory():
    r = client.post("/api/simulate/admit",
                    json={"memory": story_memory(), "jobs": [{"pid": 1, "memory_mb": 100}]})
    assert r.status_code == 422


def test_admit_rejects_bad_strategy():
    r = client.post("/api/simulate/admit",
                    json={"memory": story_memory(), "strategy": "magic",
                          "jobs": [{"pid": 9, "memory_mb": 100}]})
    assert r.status_code == 422
