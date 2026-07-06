from collections.abc import AsyncIterator

import httpx

LICHESS_BASE = "https://lichess.org/api"


async def fetch_games(
    username: str,
    access_token: str,
    since_ms: int | None = None,
    max_games: int = 200,
) -> AsyncIterator[str]:
    params: dict = {
        "max": max_games,
        "pgnInJson": False,
        "clocks": True,
        "evals": False,
        "opening": True,
    }
    if since_ms:
        params["since"] = since_ms

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Accept": "application/x-chess-pgn",
    }

    async with httpx.AsyncClient(timeout=60) as client:
        async with client.stream(
            "GET",
            f"{LICHESS_BASE}/games/user/{username}",
            params=params,
            headers=headers,
        ) as response:
            response.raise_for_status()
            buffer = ""
            async for chunk in response.aiter_text():
                buffer += chunk
                while "\n\n\n" in buffer:
                    game_pgn, buffer = buffer.split("\n\n\n", 1)
                    if game_pgn.strip():
                        yield game_pgn.strip()
            if buffer.strip():
                yield buffer.strip()


async def exchange_token(code: str, code_verifier: str, redirect_uri: str, client_id: str) -> dict:
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(
            f"{LICHESS_BASE}/token",
            data={
                "grant_type": "authorization_code",
                "code": code,
                "code_verifier": code_verifier,
                "redirect_uri": redirect_uri,
                "client_id": client_id,
            },
        )
        r.raise_for_status()
        return r.json()


async def fetch_account(access_token: str) -> dict:
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.get(
            f"{LICHESS_BASE}/account",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        r.raise_for_status()
        return r.json()
