"""One function per backend endpoint. Owner: Insharah."""
import requests

BASE_URL = "http://127.0.0.1:8000"


def health() -> dict:
    r = requests.get(f"{BASE_URL}/api/health", timeout=3)
    r.raise_for_status()
    return r.json()
