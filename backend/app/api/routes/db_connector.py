import json
import uuid
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from google import genai
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.core.auth import get_current_user
from app.core.database import get_db
from app.core.encryption import decrypt, encrypt
from app.core.external_db import ExternalDBAdapter
from app.models.pg.models import ExternalDBConnector, ImportJob, User
from app.models.schemas import (
    ConnectorCreateRequest,
    ConnectorMappingUpdate,
    ConnectorResponse,
    ConnectorTestRequest,
    SuggestMappingRequest,
)
from app.tasks.import_games import import_external_db_games

router = APIRouter(prefix="/connectors", tags=["connectors"])
adapter = ExternalDBAdapter()


@router.post("", response_model=ConnectorResponse)
async def create_connector(
    body: ConnectorCreateRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    test = await adapter.test_connection(body.db_type, body.connection_string)
    if not test["ok"]:
        raise HTTPException(status_code=400, detail="Connection test failed")

    connector = ExternalDBConnector(
        user_id=user.id,
        label=body.label,
        db_type=body.db_type,
        connection_string=encrypt(body.connection_string),
        field_mapping=body.field_mapping,
    )
    db.add(connector)
    await db.commit()
    await db.refresh(connector)
    return ConnectorResponse(
        id=connector.id,
        label=connector.label,
        db_type=connector.db_type,
        field_mapping=connector.field_mapping,
        last_synced_at=connector.last_synced_at,
        sync_enabled=connector.sync_enabled,
        created_at=connector.created_at,
        status="connected",
    )


@router.get("", response_model=list[ConnectorResponse])
async def list_connectors(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(ExternalDBConnector).where(ExternalDBConnector.user_id == user.id)
    )
    connectors = list(result.scalars().all())
    return [
        ConnectorResponse(
            id=c.id,
            label=c.label,
            db_type=c.db_type,
            field_mapping=c.field_mapping,
            last_synced_at=c.last_synced_at,
            sync_enabled=c.sync_enabled,
            created_at=c.created_at,
            status="connected",
        )
        for c in connectors
    ]


@router.post("/test")
async def test_connection(body: ConnectorTestRequest, user: User = Depends(get_current_user)):
    result = await adapter.test_connection(body.db_type, body.connection_string)
    if body.table_name and result["ok"]:
        try:
            sample = await adapter.fetch_sample_rows(body.db_type, body.connection_string, body.table_name)
            result["sample_rows"] = sample
        except Exception:
            result["sample_rows"] = []
    return result


@router.post("/{connector_id}/test")
async def test_existing_connector(
    connector_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    connector = await db.get(ExternalDBConnector, connector_id)
    if connector is None or connector.user_id != user.id:
        raise HTTPException(status_code=404, detail="Connector not found")
    conn_str = decrypt(connector.connection_string)
    result = await adapter.test_connection(connector.db_type, conn_str)
    table = connector.field_mapping.get("table_name", "games")
    if result["ok"]:
        try:
            result["sample_rows"] = await adapter.fetch_sample_rows(connector.db_type, conn_str, table)
        except Exception:
            result["sample_rows"] = []
    return result


@router.post("/{connector_id}/sync")
async def sync_connector(
    connector_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    connector = await db.get(ExternalDBConnector, connector_id)
    if connector is None or connector.user_id != user.id:
        raise HTTPException(status_code=404, detail="Connector not found")

    source = f"external_db:{connector_id}"
    active = await db.execute(
        select(ImportJob).where(
            ImportJob.user_id == user.id,
            ImportJob.source == source,
            ImportJob.status.in_(["pending", "running"]),
        )
    )
    if active.scalar_one_or_none():
        raise HTTPException(status_code=429, detail="Import already running")

    job = ImportJob(user_id=user.id, source=source, status="pending")
    db.add(job)
    await db.commit()
    await db.refresh(job)
    import_external_db_games.delay(str(user.id), str(connector_id), str(job.id))
    return {"job_id": str(job.id), "status": "pending"}


@router.delete("/{connector_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_connector(
    connector_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    connector = await db.get(ExternalDBConnector, connector_id)
    if connector is None or connector.user_id != user.id:
        raise HTTPException(status_code=404, detail="Connector not found")
    await db.delete(connector)
    await db.commit()


@router.patch("/{connector_id}/mapping", response_model=ConnectorResponse)
async def update_mapping(
    connector_id: UUID,
    body: ConnectorMappingUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    connector = await db.get(ExternalDBConnector, connector_id)
    if connector is None or connector.user_id != user.id:
        raise HTTPException(status_code=404, detail="Connector not found")
    connector.field_mapping = body.field_mapping
    await db.commit()
    await db.refresh(connector)
    return ConnectorResponse(
        id=connector.id,
        label=connector.label,
        db_type=connector.db_type,
        field_mapping=connector.field_mapping,
        last_synced_at=connector.last_synced_at,
        sync_enabled=connector.sync_enabled,
        created_at=connector.created_at,
        status="connected",
    )


@router.post("/suggest-mapping")
async def suggest_mapping(body: SuggestMappingRequest, user: User = Depends(get_current_user)):
    settings = get_settings()
    client = genai.Client(api_key=settings.GOOGLE_API_KEY)
    prompt = f"""You are a database schema expert. Given these sample rows from an external database table
and the CaissaMinds field schema, suggest the most likely column mapping as JSON.

Sample rows: {json.dumps(body.sample_rows[:3], default=str)}
Column names: {json.dumps(body.columns)}

CaissaMinds fields needed:
- pgn: full PGN string of the chess game
- white_username: username of white player
- black_username: username of black player
- result: game result ("1-0", "0-1", "1/2-1/2")
- played_at: timestamp when game ended
- external_id: unique identifier for the game
- time_control: time control string (optional)

Return ONLY valid JSON with format: {{"pgn": "<col>", "white_username": "<col>", ...}}
Omit fields where no confident match exists."""

    response = client.models.generate_content(model="gemini-2.0-flash", contents=prompt)
    text = (response.text or "{}").strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[-1].rsplit("```", 1)[0]
    try:
        mapping = json.loads(text)
    except json.JSONDecodeError:
        mapping = {}
    return {"suggested_columns": mapping}
