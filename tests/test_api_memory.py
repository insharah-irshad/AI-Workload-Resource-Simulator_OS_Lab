from fastapi.testclient import TestClient

from api.main import app
from core import memory_manager
from core.models import Process

client = TestClient(app)


def proc(pid, mem):
    return {"pid": pid, "name": f"J{pid}", "workload_type": "batch",
            "arrival": 0, "burst": 5, "memory_mb": mem, "priority": 1}


def test_memory_endpoint_allocates():
    body = {"processes": [proc(1, 2048), proc(2, 4096)],
            "total_ram_mb": 8192, "strategy": "first_fit"}
    r = client.post("/api/simulate/memory", json=body)
    assert r.status_code == 200
    data = r.json()
    assert [b["pid"] for b in data["blocks"]] == [1, 2]
    assert data["used_mb"] == 6144
    assert data["free_mb"] == 2048


def test_memory_endpoint_reports_waiting_job():
    body = {"processes": [proc(1, 6000), proc(2, 4000)],
            "total_ram_mb": 8192, "strategy": "best_fit"}
    data = client.post("/api/simulate/memory", json=body).json()
    assert data["waiting_pids"] == [2]


def test_memory_endpoint_rejects_bad_input():
    base = {"processes": [proc(1, 100)], "total_ram_mb": 8192}
    assert client.post("/api/simulate/memory", json={**base, "strategy": "magic"}).status_code == 422
    assert client.post("/api/simulate/memory", json={**base, "total_ram_mb": 10}).status_code == 422
    assert client.post("/api/simulate/memory", json={"processes": [], "total_ram_mb": 8192}).status_code == 422


def test_compact_endpoint():
    procs = [Process(i, f"J{i}", "batch", 0, 5, 300, 1) for i in (1, 2, 3)]
    fragmented = memory_manager.free_block(memory_manager.allocate(procs, 1000, "first_fit"), 1)
    r = client.post("/api/simulate/compact", json={"memory": fragmented})
    assert r.status_code == 200
    data = r.json()
    assert len(data["free_blocks"]) == 1
    assert data["external_fragmentation_pct"] == 0.0
    assert data["moved_mb"] == 600


def test_compact_endpoint_rejects_incomplete_memory():
    r = client.post("/api/simulate/compact", json={"memory": {"blocks": []}})
    assert r.status_code == 422


def test_paging_endpoint_belady():
    ref = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]
    three = client.post("/api/simulate/paging",
                        json={"reference_string": ref, "frames": 3, "algorithm": "fifo"}).json()
    four = client.post("/api/simulate/paging",
                       json={"reference_string": ref, "frames": 4, "algorithm": "fifo"}).json()
    assert three["faults"] == 9
    assert four["faults"] == 10


def test_paging_endpoint_rejects_bad_input():
    ok = {"reference_string": [1, 2, 3], "frames": 3, "algorithm": "fifo"}
    assert client.post("/api/simulate/paging", json={**ok, "algorithm": "clock"}).status_code == 422
    assert client.post("/api/simulate/paging", json={**ok, "frames": 0}).status_code == 422
    assert client.post("/api/simulate/paging", json={**ok, "reference_string": []}).status_code == 422

def test_cgroup_endpoint_rejects_low_memory_limit():
    r = client.post("/api/demo/cgroup?limit_mb=50")
    assert r.status_code == 422


def test_cgroup_endpoint_rejects_high_memory_limit():
    r = client.post("/api/demo/cgroup?limit_mb=500")
    assert r.status_code == 422

