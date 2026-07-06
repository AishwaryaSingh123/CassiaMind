import pytest
from httpx import ASGITransport, AsyncClient

from app.main import create_app
from app.services.elo import calculate_elo_delta, result_to_score


@pytest.fixture
def app():
    return create_app()


@pytest.mark.asyncio
async def test_health(app):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.get("/health")
        assert res.status_code == 200
        assert res.json()["status"] == "ok"


def test_elo_calculation():
    w_delta, b_delta = calculate_elo_delta(1200, 1200, 1.0)
    assert w_delta == 16
    assert b_delta == -16


def test_result_to_score():
    assert result_to_score("1-0", for_white=True) == 1.0
    assert result_to_score("0-1", for_white=True) == 0.0
    assert result_to_score("1/2-1/2", for_white=True) == 0.5
