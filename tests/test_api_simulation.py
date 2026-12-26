from fastapi.testclient import TestClient

import api.main as main_module
from api.main import app
from core.workloads import generate_workload as original_generate_workload


client = TestClient(app)


def small_payload():
    return {
        "num_jobs": 3,
        "mix": {"inference": 1},
        "seed": 42,
        "total_ram_mb": 4096,
    }


def test_single_simulation():
    response = client.post(
        "/api/simulate/run",
        json=small_payload(),
    )

    assert response.status_code == 200

    data = response.json()
    assert data["num_jobs"] == 3
    assert len(data["processes"]) == 3
    assert data["result"]["algorithm"] == "round_robin"
    assert data["result"]["memory_strategy"] == "best_fit"
    assert "timeline" in data["result"]
    assert "metrics" in data["result"]
    assert "memory" in data["result"]


def test_compare_returns_12_combinations(monkeypatch):
    calls = []

    def tracked_generator(*args, **kwargs):
        calls.append(1)
        return original_generate_workload(*args, **kwargs)

    monkeypatch.setattr(
        main_module,
        "generate_workload",
        tracked_generator,
    )

    response = client.post(
        "/api/compare",
        json=small_payload(),
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total_combinations"] == 12
    assert len(data["results"]) == 12
    assert len(data["algorithms"]) == 4
    assert len(data["memory_strategies"]) == 3

    # Workload must be generated only once.
    assert len(calls) == 1

    combinations = {
        (item["algorithm"], item["memory_strategy"])
        for item in data["results"]
    }
    assert len(combinations) == 12


def test_invalid_cpu_algorithm():
    payload = small_payload()
    payload["algorithm"] = "invalid_algorithm"

    response = client.post("/api/simulate/run", json=payload)

    assert response.status_code == 422


def test_invalid_memory_strategy():
    payload = small_payload()
    payload["fit"] = "invalid_fit"

    response = client.post("/api/simulate/run", json=payload)

    assert response.status_code == 422


def test_invalid_workload_mix():
    payload = small_payload()
    payload["mix"] = {"unknown_type": 1}

    response = client.post("/api/simulate/run", json=payload)

    assert response.status_code == 422


def test_compare_invalid_workload_mix():
    payload = small_payload()
    payload["mix"] = {"inference": 0}

    response = client.post("/api/compare", json=payload)

    assert response.status_code == 422
