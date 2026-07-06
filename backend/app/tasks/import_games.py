import asyncio
import uuid
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import get_settings
from app.core.encryption import decrypt
from app.core.external_db import ExternalDBAdapter
from app.core.redis_cache import init_redis, publish_import
from app.models.pg.models import ExternalDBAuditLog, ExternalDBConnector, Game, ImportJob, PlatformLink, User
from app.services.chessdotcom_client import fetch_games_since
from app.services.lichess_client import fetch_games
from app.services.pgn_normaliser import NormalisedGame, parse_pgn
from app.tasks.celery_app import celery_app
from app.tasks.post_game import post_game_analysis


def _run_async(coro):
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


async def _get_or_create_user(db: AsyncSession, username: str, platform: str) -> User:
    result = await db.execute(select(User).where(User.username == username))
    user = result.scalar_one_or_none()
    if user:
        return user
    user = User(
        username=username[:64],
        email=f"{username[:40]}+{platform}@imported.caissaminds.local",
        hashed_password="imported",
    )
    db.add(user)
    await db.flush()
    return user


async def _game_exists(db: AsyncSession, external_id: str, platform: str) -> bool:
    result = await db.execute(
        select(Game.id).where(Game.external_id == external_id, Game.source_platform == platform)
    )
    return result.scalar_one_or_none() is not None


async def _insert_game(
    db: AsyncSession,
    norm: NormalisedGame,
    owner_id: UUID,
    owner_platform_username: str | None = None,
) -> Game | None:
    if await _game_exists(db, norm.external_id, norm.platform):
        return None

    white_user = await _get_or_create_user(db, norm.white_username, norm.platform)
    black_user = await _get_or_create_user(db, norm.black_username, norm.platform)

    if owner_platform_username:
        owner = await db.get(User, owner_id)
        if owner:
            if norm.white_username.lower() == owner_platform_username.lower():
                white_user = owner
            if norm.black_username.lower() == owner_platform_username.lower():
                black_user = owner

    game = Game(
        white_id=white_user.id,
        black_id=black_user.id,
        pgn=norm.pgn,
        result=norm.result,
        played_at=norm.played_at,
        source_platform=norm.platform,
        external_id=norm.external_id,
    )
    db.add(game)
    await db.flush()
    return game


async def _publish_progress(job_id: str, event: str, **kwargs) -> None:
    await publish_import(job_id, {"event": event, **kwargs})


async def _run_platform_import(user_id: str, platform: str, full_import: bool, job_id: str) -> dict:
    settings = get_settings()
    await init_redis()
    engine = create_async_engine(settings.DATABASE_URL)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async with session_factory() as db:
        job = await db.get(ImportJob, UUID(job_id))
        if job is None:
            return {"status": "error"}

        job.status = "running"
        await db.commit()

        try:
            link_result = await db.execute(
                select(PlatformLink).where(
                    PlatformLink.user_id == UUID(user_id),
                    PlatformLink.platform == platform,
                )
            )
            link = link_result.scalar_one_or_none()
            if link is None:
                raise ValueError(f"No {platform} link found")

            owner = await db.get(User, UUID(user_id))
            if owner is None:
                raise ValueError("User not found")

            since_ms = None
            since_dt = None
            if not full_import and link.last_synced_at:
                since_ms = int(link.last_synced_at.timestamp() * 1000)
                since_dt = link.last_synced_at

            imported = 0
            skipped = 0
            found = 0
            last_external_id = link.last_game_id

            if platform == "lichess":
                token = decrypt(link.access_token)
                async for pgn in fetch_games(
                    link.external_username,
                    token,
                    since_ms=since_ms,
                    max_games=settings.PLATFORM_SYNC_MAX_GAMES_PER_RUN,
                ):
                    found += 1
                    norm = parse_pgn(pgn, "lichess", link.external_username)
                    if norm is None:
                        skipped += 1
                        continue
                    game = await _insert_game(db, norm, UUID(user_id), link.external_username)
                    if game is None:
                        skipped += 1
                    else:
                        imported += 1
                        last_external_id = norm.external_id
                        post_game_analysis.delay(str(game.id))
                    await _publish_progress(job_id, "progress", games_found=found, games_imported=imported, games_skipped=skipped)
                    await asyncio.sleep(0.05)

            elif platform == "chessdotcom":
                async for pgn in fetch_games_since(
                    link.external_username,
                    since_dt=since_dt,
                    max_games=settings.PLATFORM_SYNC_MAX_GAMES_PER_RUN,
                ):
                    found += 1
                    norm = parse_pgn(pgn, "chessdotcom", link.external_username)
                    if norm is None:
                        skipped += 1
                        continue
                    game = await _insert_game(db, norm, UUID(user_id), link.external_username)
                    if game is None:
                        skipped += 1
                    else:
                        imported += 1
                        last_external_id = norm.external_id
                        post_game_analysis.delay(str(game.id))
                    await _publish_progress(job_id, "progress", games_found=found, games_imported=imported, games_skipped=skipped)

            link.last_synced_at = datetime.now(timezone.utc)
            link.last_game_id = last_external_id
            job.games_found = found
            job.games_imported = imported
            job.games_skipped = skipped
            job.status = "completed"
            job.finished_at = datetime.now(timezone.utc)
            await db.commit()

            await _publish_progress(
                job_id, "completed", total_imported=imported, analysis_queued=imported
            )
            await engine.dispose()
            return {"status": "completed", "imported": imported}

        except Exception as exc:
            job.status = "failed"
            job.error_message = str(exc)[:500]
            job.finished_at = datetime.now(timezone.utc)
            await db.commit()
            await _publish_progress(job_id, "error", message=str(exc)[:200])
            await engine.dispose()
            raise


async def _run_external_db_import(user_id: str, connector_id: str, job_id: str) -> dict:
    settings = get_settings()
    await init_redis()
    engine = create_async_engine(settings.DATABASE_URL)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    adapter = ExternalDBAdapter()

    async with session_factory() as db:
        job = await db.get(ImportJob, UUID(job_id))
        connector = await db.get(ExternalDBConnector, UUID(connector_id))
        if job is None or connector is None or str(connector.user_id) != user_id:
            return {"status": "error"}

        job.status = "running"
        await db.commit()

        imported = 0
        skipped = 0
        found = 0

        try:
            owner = await db.get(User, UUID(user_id))
            since = None if job.source.endswith(":full") else connector.last_synced_at

            async for norm in adapter.stream_games(connector, owner.username, since):
                found += 1
                norm.platform = f"external_db"
                game = await _insert_game(db, norm, UUID(user_id))
                if game is None:
                    skipped += 1
                else:
                    imported += 1
                    post_game_analysis.delay(str(game.id))
                await _publish_progress(job_id, "progress", games_found=found, games_imported=imported, games_skipped=skipped)

            connector.last_synced_at = datetime.now(timezone.utc)
            audit = ExternalDBAuditLog(connector_id=connector.id, rows_fetched=found, success=True)
            db.add(audit)
            job.games_found = found
            job.games_imported = imported
            job.games_skipped = skipped
            job.status = "completed"
            job.finished_at = datetime.now(timezone.utc)
            await db.commit()
            await _publish_progress(job_id, "completed", total_imported=imported, analysis_queued=imported)
            await engine.dispose()
            return {"status": "completed"}

        except Exception as exc:
            audit = ExternalDBAuditLog(connector_id=connector.id, rows_fetched=found, success=False)
            db.add(audit)
            job.status = "failed"
            job.error_message = "Import failed"
            job.finished_at = datetime.now(timezone.utc)
            await db.commit()
            await _publish_progress(job_id, "error", message="Import failed")
            await engine.dispose()
            raise


@celery_app.task(bind=True, max_retries=3, rate_limit="10/m")
def import_platform_games(self, user_id: str, platform: str, job_id: str, full_import: bool = False):
    try:
        return _run_async(_run_platform_import(user_id, platform, full_import, job_id))
    except Exception as exc:
        raise self.retry(exc=exc, countdown=2 ** self.request.retries)


@celery_app.task(bind=True, max_retries=3, rate_limit="10/m")
def import_external_db_games(self, user_id: str, connector_id: str, job_id: str):
    try:
        return _run_async(_run_external_db_import(user_id, connector_id, job_id))
    except Exception as exc:
        raise self.retry(exc=exc, countdown=2 ** self.request.retries)


@celery_app.task
def sync_all_active_users():
    async def _sync():
        settings = get_settings()
        engine = create_async_engine(settings.DATABASE_URL)
        session_factory = async_sessionmaker(engine, expire_on_commit=False)
        async with session_factory() as db:
            result = await db.execute(
                select(PlatformLink).where(PlatformLink.sync_enabled.is_(True))
            )
            links = list(result.scalars().all())
            for link in links:
                active = await db.execute(
                    select(ImportJob).where(
                        ImportJob.user_id == link.user_id,
                        ImportJob.source == link.platform,
                        ImportJob.status.in_(["pending", "running"]),
                    )
                )
                if active.scalar_one_or_none():
                    continue
                job = ImportJob(user_id=link.user_id, source=link.platform, status="pending")
                db.add(job)
                await db.flush()
                import_platform_games.delay(str(link.user_id), link.platform, str(job.id), False)
            await db.commit()
        await engine.dispose()

    return _run_async(_sync())
