
from fastapi.testclient import TestClient
from api.main import app

client = TestClient(app)

def test_get_signal():
    # Test with parameters
    response = client.get(
        "/signal/",
        params={
            "current_price": "100.0",
            "ma_value": "110.0",
            "buy_threshold": "0.9",
            "sell_threshold": "1.2",
        }
    )
    assert response.status_code == 200
    assert "signal" in response.json()
    assert response.json()["signal"] in ["buy", "sell", "hold"]
