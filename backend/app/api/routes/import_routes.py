import asyncio
import json
import uuid
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import get_current_user
from app.core.database import get_db
from app.core.deps import get_optional_user
from app.core.redis_cache import get_redis
from app.models.pg.models import ExternalDBConnector, ImportJob, PlatformLink, User
from app.models.schemas import ImportJobResponse, ImportTriggerRequest
from app.tasks.import_games import import_external_db_games, import_platform_games

router = APIRouter(prefix="/import", tags=["import"])


async def _check_active_job(db: AsyncSession, user_id: UUID, source: str) -> None:
    result = await db.execute(
        select(ImportJob).where(
            ImportJob.user_id == user_id,
            ImportJob.source == source,
            ImportJob.status.in_(["pending", "running"]),
        )
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="An import is already running for this source",
        )


@router.post("/trigger", response_model=ImportJobResponse)
async def trigger_import(
    body: ImportTriggerRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if body.platform in ("lichess", "chessdotcom"):
        link_result = await db.execute(
            select(PlatformLink).where(
                PlatformLink.user_id == user.id,
                PlatformLink.platform == body.platform,
            )
        )
        if link_result.scalar_one_or_none() is None:
            raise HTTPException(status_code=404, detail=f"{body.platform} not linked")
        source = body.platform
    elif body.connector_id:
        connector = await db.get(ExternalDBConnector, body.connector_id)
        if connector is None or connector.user_id != user.id:
            raise HTTPException(status_code=404, detail="Connector not found")
        source = f"external_db:{body.connector_id}"
    else:
        raise HTTPException(status_code=400, detail="Invalid import source")

    await _check_active_job(db, user.id, source)

    job = ImportJob(user_id=user.id, source=source, status="pending")
    db.add(job)
    await db.commit()
    await db.refresh(job)

    if body.platform in ("lichess", "chessdotcom"):
        import_platform_games.delay(str(user.id), body.platform, str(job.id), body.full_import)
    else:
        import_external_db_games.delay(str(user.id), str(body.connector_id), str(job.id))

    return job


@router.get("/jobs", response_model=list[ImportJobResponse])
async def list_jobs(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(ImportJob).where(ImportJob.user_id == user.id).order_by(ImportJob.started_at.desc()).limit(50)
    )
    return list(result.scalars().all())


@router.get("/{job_id}/status", response_model=ImportJobResponse)
async def import_status(
    job_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    job = await db.get(ImportJob, job_id)
    if job is None or job.user_id != user.id:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.get("/{job_id}/stream")
async def import_stream(
    job_id: UUID,
    user: User = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    job = await db.get(ImportJob, job_id)
    if job is None or job.user_id != user.id:
        raise HTTPException(status_code=404, detail="Job not found")

    async def event_generator():
        redis = get_redis()
        pubsub = redis.pubsub()
        await pubsub.subscribe(f"import:{job_id}")

        if job.status in ("completed", "failed"):
            payload = {
                "event": "completed" if job.status == "completed" else "error",
                "games_imported": job.games_imported,
                "games_found": job.games_found,
                "games_skipped": job.games_skipped,
            }
            yield f"data: {json.dumps(payload)}\n\n"
            await pubsub.unsubscribe(f"import:{job_id}")
            return

        timeout = 120
        elapsed = 0
        while elapsed < timeout:
            message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
            if message and message["type"] == "message":
                data = message["data"]
                if isinstance(data, bytes):
                    data = data.decode()
                yield f"data: {data}\n\n"
                parsed = json.loads(data)
                if parsed.get("event") in ("completed", "error"):
                    break
            elapsed += 1
            await asyncio.sleep(0.1)

        await pubsub.unsubscribe(f"import:{job_id}")

    return StreamingResponse(event_generator(), media_type="text/event-stream")
