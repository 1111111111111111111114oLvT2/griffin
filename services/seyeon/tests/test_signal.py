
from fastapi.testclient import TestClient
from api.main import app

client = TestClient(app)

def test_get_signal():
    response = client.get("/signal")
    assert response.status_code == 200
    assert "signal" in response.json()
    assert response.json()["signal"] in ["buy", "sell", "hodl"]
