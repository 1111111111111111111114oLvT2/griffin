
from fastapi.testclient import TestClient
from api.main import app

client = TestClient(app)

def test_run_backtest():
    response = client.post("/backtest", json={})
    assert response.status_code == 200
    assert "final_value" in response.json()
    assert "return_percent" in response.json()
    assert "trades" in response.json()
    assert "portfolio_history" in response.json()
