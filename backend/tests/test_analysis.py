import pytest
from httpx import ASGITransport, AsyncClient
from unittest.mock import patch

from app.main import create_app


@pytest.fixture
def app():
    return create_app()


@pytest.mark.asyncio
async def test_analysis_status_requires_auth(app):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.get("/api/v1/analysis/00000000-0000-0000-0000-000000000001/status")
        assert res.status_code == 403 or res.status_code == 401


@pytest.mark.asyncio
async def test_openings_tree_requires_auth(app):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.get("/api/v1/openings/tree", params={"fen": "start"})
        assert res.status_code == 403 or res.status_code == 401
