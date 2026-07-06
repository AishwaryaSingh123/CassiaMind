import base64
import hashlib
import secrets
import uuid
from urllib.parse import urlencode
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import RedirectResponse
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.core.auth import get_current_user
from app.core.deps import get_optional_user
from app.core.database import get_db
from app.core.encryption import encrypt
from app.core.redis_cache import get_oauth_pkce, set_oauth_pkce
from app.models.pg.models import PlatformLink, User
from app.models.schemas import (
    ChessdotcomLinkRequest,
    PlatformLinkResponse,
    PlatformLinkUpdate,
)
from app.services.chessdotcom_client import verify_username
from app.services.lichess_client import exchange_token, fetch_account

router = APIRouter(prefix="/platforms", tags=["platforms"])


def _pkce_pair() -> tuple[str, str]:
    verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).rstrip(b"=").decode()
    challenge = base64.urlsafe_b64encode(
        hashlib.sha256(verifier.encode()).digest()
    ).rstrip(b"=").decode()
    return verifier, challenge


@router.get("/lichess/auth")
async def lichess_auth(user: User = Depends(get_optional_user)):
    settings = get_settings()
    state = str(uuid.uuid4())
    verifier, challenge = _pkce_pair()
    await set_oauth_pkce(state, verifier, str(user.id))

    redirect_uri = f"{settings.BACKEND_PUBLIC_URL}/api/v1/platforms/lichess/callback"
    params = urlencode(
        {
            "response_type": "code",
            "client_id": settings.LICHESS_CLIENT_ID,
            "redirect_uri": redirect_uri,
            "scope": "preference:read",
            "state": state,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
        }
    )
    return RedirectResponse(f"https://lichess.org/oauth?{params}")


@router.get("/lichess/callback")
async def lichess_callback(
    code: str = Query(...),
    state: str = Query(...),
    db: AsyncSession = Depends(get_db),
):
    settings = get_settings()
    pkce = await get_oauth_pkce(state)
    if pkce is None:
        raise HTTPException(status_code=400, detail="Invalid or expired OAuth state")

    redirect_uri = f"{settings.BACKEND_PUBLIC_URL}/api/v1/platforms/lichess/callback"
    token_data = await exchange_token(
        code, pkce["code_verifier"], redirect_uri, settings.LICHESS_CLIENT_ID
    )
    access_token = token_data.get("access_token", "")
    account = await fetch_account(access_token)
    username = account.get("username", "unknown")

    result = await db.execute(
        select(PlatformLink).where(
            PlatformLink.user_id == UUID(pkce["user_id"]),
            PlatformLink.platform == "lichess",
        )
    )
    link = result.scalar_one_or_none()
    if link is None:
        link = PlatformLink(
            user_id=UUID(pkce["user_id"]),
            platform="lichess",
            external_username=username,
        )
        db.add(link)

    link.external_username = username
    link.access_token = encrypt(access_token)
    link.sync_enabled = True
    await db.commit()

    return RedirectResponse(f"{settings.FRONTEND_PUBLIC_URL}/settings/integrations?linked=lichess")


@router.post("/chessdotcom/link", response_model=PlatformLinkResponse)
async def chessdotcom_link(
    body: ChessdotcomLinkRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not await verify_username(body.username):
        raise HTTPException(status_code=404, detail="Chess.com username not found")

    result = await db.execute(
        select(PlatformLink).where(
            PlatformLink.user_id == user.id,
            PlatformLink.platform == "chessdotcom",
        )
    )
    link = result.scalar_one_or_none()
    if link is None:
        link = PlatformLink(
            user_id=user.id,
            platform="chessdotcom",
            external_username=body.username,
            access_token="",
            sync_enabled=True,
        )
        db.add(link)
    else:
        link.external_username = body.username

    await db.commit()
    await db.refresh(link)
    return link


@router.get("/links", response_model=list[PlatformLinkResponse])
async def list_links(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(PlatformLink).where(PlatformLink.user_id == user.id))
    return list(result.scalars().all())


@router.patch("/links/{link_id}", response_model=PlatformLinkResponse)
async def update_link(
    link_id: UUID,
    body: PlatformLinkUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    link = await db.get(PlatformLink, link_id)
    if link is None or link.user_id != user.id:
        raise HTTPException(status_code=404, detail="Link not found")
    if body.sync_enabled is not None:
        link.sync_enabled = body.sync_enabled
    await db.commit()
    await db.refresh(link)
    return link


@router.delete("/links/{link_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_link(
    link_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    link = await db.get(PlatformLink, link_id)
    if link is None or link.user_id != user.id:
        raise HTTPException(status_code=404, detail="Link not found")
    await db.delete(link)
    await db.commit()


@router.get("/links/{link_id}/stats")
async def link_stats(
    link_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    link = await db.get(PlatformLink, link_id)
    if link is None or link.user_id != user.id:
        raise HTTPException(status_code=404, detail="Link not found")

    from app.models.pg.models import Game

    count_result = await db.execute(
        select(func.count())
        .select_from(Game)
        .where(Game.source_platform == link.platform)
    )
    return {
        "platform": link.platform,
        "external_username": link.external_username,
        "last_synced_at": link.last_synced_at,
        "sync_enabled": link.sync_enabled,
        "total_games_imported": count_result.scalar() or 0,
    }
