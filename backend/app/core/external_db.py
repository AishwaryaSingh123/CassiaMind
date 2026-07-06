import asyncio
import time
from collections.abc import AsyncIterator
from datetime import datetime
from typing import Any

import asyncpg

from app.core.encryption import decrypt
from app.models.pg.models import ExternalDBConnector
from app.services.pgn_normaliser import NormalisedGame, parse_pgn

CONNECT_TIMEOUT = 5.0


def _sanitize_error(exc: Exception) -> str:
    return "Connection failed. Check your credentials and network access."


def _to_asyncpg_url(conn_str: str) -> str:
    return conn_str.replace("postgresql+asyncpg://", "postgresql://").replace("postgres://", "postgresql://")


class ExternalDBAdapter:
    async def test_connection(self, db_type: str, conn_str: str) -> dict:
        start = time.monotonic()
        try:
            if db_type == "mongodb":
                result = await asyncio.wait_for(self._test_mongo(conn_str), timeout=CONNECT_TIMEOUT)
            else:
                result = await asyncio.wait_for(self._test_postgres(conn_str), timeout=CONNECT_TIMEOUT)
            latency = int((time.monotonic() - start) * 1000)
            return {"ok": True, "latency_ms": latency, "sample_rows": result}
        except Exception:
            return {"ok": False, "latency_ms": int((time.monotonic() - start) * 1000), "sample_rows": []}

    async def _test_postgres(self, conn_str: str) -> list[dict]:
        conn = await asyncpg.connect(_to_asyncpg_url(conn_str), timeout=CONNECT_TIMEOUT)
        try:
            rows = await conn.fetch("SELECT 1 AS ping LIMIT 3")
            return [dict(r) for r in rows]
        finally:
            await conn.close()

    async def _test_mongo(self, conn_str: str) -> list[dict]:
        from motor.motor_asyncio import AsyncIOMotorClient

        client = AsyncIOMotorClient(conn_str, serverSelectionTimeoutMS=int(CONNECT_TIMEOUT * 1000))
        try:
            await client.admin.command("ping")
            return [{"ping": 1}]
        finally:
            client.close()

    async def stream_games(
        self,
        connector: ExternalDBConnector,
        user_username: str,
        since: datetime | None = None,
    ) -> AsyncIterator[NormalisedGame]:
        conn_str = decrypt(connector.connection_string)
        mapping = connector.field_mapping or {}
        if connector.db_type == "mongodb":
            async for game in self._stream_mongo(conn_str, mapping, user_username, since):
                yield game
        else:
            async for game in self._stream_postgres(conn_str, mapping, user_username, since):
                yield game

    async def _stream_postgres(
        self,
        conn_str: str,
        mapping: dict[str, Any],
        user_username: str,
        since: datetime | None,
    ) -> AsyncIterator[NormalisedGame]:
        table = mapping.get("table_name", "games")
        columns = mapping.get("columns", {})
        filters = mapping.get("filters", {})
        result_map = mapping.get("result_value_map", {})

        if "pgn" not in columns:
            return

        select_cols = ", ".join(f'"{v}" AS "{k}"' for k, v in columns.items())
        where_clauses = [f'"{k}" = $1' for k in filters]
        params: list[Any] = [list(filters.values())[0]] if filters else []
        param_idx = len(params) + 1

        if since and "played_at" in columns:
            where_clauses.append(f'"{columns["played_at"]}" > ${param_idx}')
            params.append(since)
            param_idx += 1

        where_sql = f" WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
        query = f'SELECT {select_cols} FROM "{table}"{where_sql} LIMIT 500'

        conn = await asyncpg.connect(_to_asyncpg_url(conn_str), timeout=CONNECT_TIMEOUT)
        try:
            rows = await conn.fetch(query, *params) if params else await conn.fetch(query)
            for row in rows:
                game = self._row_to_normalised(dict(row), "external_db", user_username, result_map)
                if game:
                    yield game
        finally:
            await conn.close()

    async def _stream_mongo(
        self,
        conn_str: str,
        mapping: dict[str, Any],
        user_username: str,
        since: datetime | None,
    ) -> AsyncIterator[NormalisedGame]:
        from motor.motor_asyncio import AsyncIOMotorClient

        collection_name = mapping.get("table_name", "games")
        columns = mapping.get("columns", {})
        filters = mapping.get("filters", {})
        result_map = mapping.get("result_value_map", {})

        projection = {v: 1 for v in columns.values()}
        query: dict[str, Any] = dict(filters)
        if since and "played_at" in columns:
            query[columns["played_at"]] = {"$gt": since}

        client = AsyncIOMotorClient(conn_str, serverSelectionTimeoutMS=int(CONNECT_TIMEOUT * 1000))
        try:
            db = client.get_default_database()
            cursor = db[collection_name].find(query, projection).limit(500)
            async for doc in cursor:
                row = {k: doc.get(v) for k, v in columns.items()}
                game = self._row_to_normalised(row, "external_db", user_username, result_map)
                if game:
                    yield game
        finally:
            client.close()

    def _row_to_normalised(
        self,
        row: dict[str, Any],
        platform: str,
        user_username: str,
        result_map: dict[str, str],
    ) -> NormalisedGame | None:
        pgn = row.get("pgn")
        if not pgn:
            return None

        if isinstance(pgn, str) and pgn.strip().startswith("["):
            return parse_pgn(pgn, platform, user_username)

        result = row.get("result", "*")
        if result in result_map:
            result = result_map[result]

        white = str(row.get("white_username", "Unknown"))
        black = str(row.get("black_username", "Unknown"))
        played_at = row.get("played_at")
        if isinstance(played_at, str):
            played_at = datetime.fromisoformat(played_at.replace("Z", "+00:00"))
        elif not isinstance(played_at, datetime):
            played_at = datetime.now()

        user_colour = "white" if white.lower() == user_username.lower() else "black"
        external_id = str(row.get("external_id", "unknown"))

        return NormalisedGame(
            external_id=external_id,
            platform=platform,
            pgn=str(pgn),
            white_username=white,
            black_username=black,
            result=result if result in ("1-0", "0-1", "1/2-1/2") else "*",
            time_control=str(row.get("time_control", "")),
            variant="standard",
            played_at=played_at,
            opening_eco=None,
            opening_name=None,
            user_colour=user_colour,
        )

    async def fetch_sample_rows(
        self, db_type: str, conn_str: str, table_name: str, limit: int = 3
    ) -> list[dict]:
        if db_type == "mongodb":
            from motor.motor_asyncio import AsyncIOMotorClient

            client = AsyncIOMotorClient(conn_str, serverSelectionTimeoutMS=int(CONNECT_TIMEOUT * 1000))
            try:
                db = client.get_default_database()
                rows = []
                async for doc in db[table_name].find({}).limit(limit):
                    doc.pop("_id", None)
                    rows.append(doc)
                return rows
            finally:
                client.close()
        else:
            conn = await asyncpg.connect(_to_asyncpg_url(conn_str), timeout=CONNECT_TIMEOUT)
            try:
                rows = await conn.fetch(f'SELECT * FROM "{table_name}" LIMIT {limit}')
                return [dict(r) for r in rows]
            finally:
                await conn.close()
