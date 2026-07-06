import pytest
from unittest.mock import AsyncMock, MagicMock


class MockAsyncSession:
    def __init__(self):
        self.run = AsyncMock(
            return_value=MagicMock(
                single=AsyncMock(return_value={"cnt": 3}),
                data=AsyncMock(return_value=[{"nodes": [], "edges": [], "counts": [1]}]),
            )
        )

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False


@pytest.fixture
async def neo4j_driver():
    driver = MagicMock()
    driver.session = MagicMock(return_value=MockAsyncSession())
    driver.close = AsyncMock()
    yield driver
    await driver.close()
