from types import SimpleNamespace

from fastapi.testclient import TestClient

from api.main import app
from core import system_monitor

client = TestClient(app)


def test_generate_and_metrics():
    jobs = client.post("/api/workloads/generate", json={"num_jobs": 3}).json()["processes"]
    assert len(jobs) == 3
    body = {"processes": jobs, "timeline": [{"pid": 1, "start": 0, "end": 5}]}
    r = client.post("/api/metrics", json=body)
    assert r.status_code == 200 and len(r.json()["per_process"]) == 1
    assert client.post("/api/workloads/generate", json={"num_jobs": 0}).status_code == 422


def test_live_and_stop():
    assert "cpu_percent" in client.get("/api/system/live").json()
    assert client.post("/api/system/stress/stop").json()["running"] is False


def test_stress_over_limit(monkeypatch):
    # pretend stress-ng exists; the limit check rejects before anything runs
    monkeypatch.setattr(system_monitor.shutil, "which", lambda name: name)
    assert client.post("/api/system/stress", json={"cpu": 9}).status_code == 422


def test_mb_conversion(monkeypatch):
    ram = SimpleNamespace(total=8000 * 1024**2, used=2000 * 1024**2, percent=25.0)
    monkeypatch.setattr(system_monitor.psutil, "virtual_memory", lambda: ram)
    stats = system_monitor.get_live_stats()
    assert (stats["ram_total_mb"], stats["ram_used_mb"]) == (8000, 2000)
