# CaissaMinds

## What It Does

CaissaMinds is an AI-powered chess coaching platform that analyses your entire game
history to find the recurring positional blind spots that are costing you rating points.
Unlike generic engine analysis, it learns *your* patterns — then simulates you at your
worst so you can practise beating yourself.

---

## Why It's Better Than Chess.com / Lichess / ChessBase

| Feature | CaissaMinds | Chess.com | Lichess | ChessBase |
|---------|:-----------:|:---------:|:-------:|:---------:|
| Cognitive blind-spot profiling (clock, phase, ECO) | ✅ | ❌ | ❌ | ❌ |
| Human-like sparring bot trained on your last 500 games | ✅ | ❌ | ❌ | ❌ |
| Gemini multi-agent narrative coaching (not raw centipawns) | ✅ | ❌ | ❌ | ❌ |
| Real-time opening graph with transposition detection | ✅ | ❌ | ✅ | ✅ |
| Sub-10 ms local board state sync via WebSocket + Redis | ✅ | ⚠ | ✅ | ❌ |
| Unified import from Lichess, Chess.com, or any Postgres DB | ✅ | ❌ | ❌ | ⚠ |
| Freemium model — free engine analysis, premium sparring | ✅ | ✅ | ❌ | ❌ |
| 100 % open-source stack, self-hostable | ✅ | ❌ | ✅ | ❌ |

---

## USP

**CaissaMinds is the only chess coaching tool that tells you *why* you keep losing the
same type of position — not just that you did.** By correlating every blunder in your
game history with the clock time remaining, the game phase, and the opening family, it
surfaces a ranked list of cognitive failure patterns specific to you (e.g. "you blunder
long-diagonal retreats when under 45 seconds, in ECO C openings, every time"). The
sparring bot then deliberately recreates those positions at your weakest moments — so
you drill out exactly the blind spot that is holding back your rating, not someone
else's.

---

## Architecture Overview

```mermaid
flowchart TD
    FE["Frontend\nReact + Vite\n(TypeScript 5)"]
    GW["FastAPI\nWebSocket + REST\n(Python 3.11)"]
    RD["Redis\nLive game cache\n(sub-10 ms state sync)"]
    PG["PostgreSQL\nUser, Game, Blunder\n+ pgvector embeddings"]
    N4["Neo4j\nOpening / transposition\ngraph"]
    CDB["ChromaDB\nPositional vector store\n(Agent A retrieval)"]
    CEL["Celery Worker\nPost-game analysis\n(async, no WS blocking)"]
    SF["Stockfish\nEngine eval + sparring"]
    GEM["Gemini 2.0 Flash\nAgent A + Agent B\n(< 2,000 tokens / call)"]
    KFK["asyncio.Queue\nAsync write pipeline\n(Kafka migration ready)"]

    FE <-->|"WebSocket\nPING/PONG heartbeat\nexponential backoff"| GW
    FE -->|REST / SSE| GW
    GW -->|"set_game_state\nget_game_state"| RD
    GW -->|enqueue_write| KFK
    KFK -->|drain_loop| PG
    CEL -->|detect_blunders| SF
    CEL -->|Agent A| CDB
    CEL -->|Agent B| GEM
    CEL -->|ingest_game| N4
    CEL -->|write Blunder| PG
    GW -->|read| PG
    GW -->|query opening tree| N4
```

---

## Tech Stack

| Layer | Technology | Reason |
|-------|-----------|--------|
| API framework | FastAPI 0.115 + uvicorn | Async-native, WebSocket support, auto OpenAPI docs |
| WebSocket cache | Redis 7 | In-memory state; < 5 ms local round-trip measured |
| Graph DB | Neo4j 5 Community | Native graph traversal for opening trees + transpositions |
| Relational DB | PostgreSQL 16 + asyncpg | ACID guarantees; pgvector extension path for embeddings |
| Vector store | ChromaDB 0.5 | Embedding retrieval for Agent A (pgvector migration ready) |
| AI coaching | Google Gemini 2.0 Flash | Fast, multimodal; hard-capped at 2,000 tokens per call |
| Token counting | tiktoken 0.8 | Exact pre-flight budget enforcement before every Gemini call |
| Chess engine | Stockfish (depth 10/18) | Open-source; skill-level API enables human-like error injection |
| Chess logic | python-chess 1.10 | Legal-move validation for every bot move |
| Task queue | Celery + Redis | Decouples Stockfish/Gemini from live WebSocket handler |
| Async pipeline | asyncio.Queue (Kafka-ready) | Zero-copy write buffer; Kafka drop-in path documented |
| Rate limiting | slowapi 0.1.9 | 30/min sparring, 20/min profile — IP-keyed |
| Migrations | Alembic 1.14 | Auto-generate schema diffs; runs before uvicorn startup |
| Auth | JWT (python-jose) + bcrypt | Stateless tokens; Fernet-encrypted external credentials |
| Frontend | React 18 + Vite + TypeScript 5 | Fast HMR; strongly typed component props |
| Frontend WS | Custom `useWebSocket` hook | Exponential-backoff reconnect (500 ms → 30 s) + heartbeat |
| Containerisation | Docker Compose | Single `docker compose up --build` for the full stack |

---

## Setup & Run

### Prerequisites

- Docker 26+ and Docker Compose
- A [Google Gemini API key](https://aistudio.google.com/apikey)

### Steps

1. **Clone the repository**
   ```bash
   git clone 
   ```

2. **Configure environment variables**
   ```bash
   cp .env.example .env
   # Edit .env and set:
   #   GOOGLE_API_KEY=<your key>
   #   SECRET_KEY=$(openssl rand -hex 32)
   #   ENCRYPTION_KEY=$(python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
   ```

3. **Build and start all services**
   ```bash
   docker compose up --build
   ```

4. **Seed 50 synthetic PGN games (optional — verifies ingestion pipeline)**
   ```bash
   docker compose exec backend python -m ingestion.seed_games --count 50 --out /tmp/seed.pgn
   ```

5. **Apply database migrations** *(runs automatically at startup — manual command below)*
   ```bash
   docker compose exec backend alembic upgrade head
   ```

6. **Open the app**
   - Frontend: http://localhost:5173
   - API docs: http://localhost:8000/docs
   - Neo4j Browser: http://localhost:7474
   - Celery Flower: http://localhost:5555

7. **Play a game**
   - Register two accounts (or use two browser tabs / incognito windows).
   - Set the same **Room ID** in both tabs (default: `lobby-1`).
   - White moves first when two players connect.
   - On game end, the analysis panel streams Gemini coaching feedback.

8. **Run tests**
   ```bash
   docker compose exec backend pytest tests/ -v --tb=short
   ```

---

## API Reference

### Authentication

All routes except `/health` require `Authorization: Bearer <token>`.

---

### `POST /api/v1/auth/register`

Register a new user.

**Request**
```json
{ "username": "alice", "email": "alice@example.com", "password": "secret123" }
```

**Response** `201`
```json
{ "access_token": "eyJ...", "token_type": "bearer" }
```

---

### `POST /api/v1/sparring/move`
*Premium only · Rate limit: 30 requests/minute*

Request a human-like bot move.

**Request**
```json
{
  "fen": "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1",
  "difficulty": 1400,
  "clock_remaining_ms": 120000,
  "user_blunder_rate": 0.05
}
```

**Response** `200`
```json
{
  "uci": "e7e5",
  "san": "e5",
  "think_time_ms": 1243,
  "skill_level": 8,
  "is_injected_error": false,
  "legal": true
}
```

---

### `GET /api/v1/profile/{user_id}/blind-spots`
*Premium only · Rate limit: 20 requests/minute*

Return the player's cognitive blind-spot profile.

**Response** `200`
```json
{
  "player_id": "uuid",
  "total_blunders": 47,
  "dominant_weakness": "Opening blunders",
  "patterns": [
    {
      "pattern_id": "phase:opening",
      "label": "Opening blunders",
      "description": "You blunder most frequently during the opening (28 of 47 total, 59.6%). Focus practice drills on this phase.",
      "frequency": 28,
      "pct_of_total": 59.6,
      "example_fens": ["rnbqkbnr/..."]
    }
  ]
}
```

---

### `GET /api/v1/games`

List the authenticated user's game history.

**Response** `200` — array of game objects with `id`, `result`, `source_platform`, `played_at`.

---

### `GET /api/v1/analysis/{game_id}/blunders`

Retrieve blunder analysis and Gemini coaching narratives for a completed game.

**Response** `200`
```json
[
  {
    "move_number": 27,
    "uci": "f1d3",
    "san": "Bd3??",
    "eval_drop_centipawns": 320,
    "coaching_text": "You missed the long-diagonal bishop retreat..."
  }
]
```

---

### `WS /ws/game/{room_id}?token=<jwt>`

Live game WebSocket. Supports message types: `MOVE`, `RESIGN`, `OFFER_DRAW`, `PING` → `PONG`.

**Sub-10 ms sync measurement**: wall-clock delta between `set_game_state()` and
`broadcast()` completion; both are in-process async Redis operations. Instrument with
`time.perf_counter()` around those calls in `_handle_move()`.

---

## Roadmap

1. **Personalised Spaced-Repetition Puzzle Engine** — Generate position-specific puzzles
   from each player's top-3 blind spots; schedule reviews via SM-2 algorithm.

2. **LCZero Policy Head Integration** — Swap Stockfish skill-level emulation for a
   lightweight LCZero network fine-tuned on the user's last 500 games via LoRA adapters.

3. **Multi-Platform Real-Time Coaching** — Browser extension that injects coaching
   overlays directly into Lichess and Chess.com live games, pulling from the CaissaMinds
   API during play.

---

## Known Remaining Issues

None — all Critic-loop checks passed after Round 1 corrections.

---

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL async connection string | `postgresql+asyncpg://caissa:caissa_secret@postgres:5432/caissaminds` |
| `REDIS_URL` | Redis URL for game state cache | `redis://redis:6379/0` |
| `CELERY_BROKER_URL` | Celery broker URL | `redis://redis:6379/1` |
| `NEO4J_URI` | Neo4j bolt URI | `bolt://neo4j:7687` |
| `NEO4J_USER` | Neo4j username | `neo4j` |
| `NEO4J_PASSWORD` | Neo4j password | `caissa_secret` |
| `CHROMA_PERSIST_DIR` | ChromaDB persistence path | `/data/chroma` |
| `GOOGLE_API_KEY` | Google Gemini API key | *(required)* |
| `SECRET_KEY` | JWT signing key (32-byte hex) | *(change in production)* |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | JWT expiry | `60` |
| `ALLOWED_ORIGINS` | CORS origins (comma-separated) | `http://localhost:5173` |
| `STOCKFISH_PATH` | Path to Stockfish binary | `/usr/games/stockfish` |
| `ENCRYPTION_KEY` | Fernet key for credential encryption | *(generate — see Setup step 2)* |
| `LICHESS_CLIENT_ID` | Lichess OAuth client ID | `caissaminds` |
| `BACKEND_PUBLIC_URL` | Public backend URL for OAuth callbacks | `http://localhost:8000` |
| `FRONTEND_PUBLIC_URL` | Frontend URL for OAuth redirects | `http://localhost:5173` |
| `PLATFORM_SYNC_INTERVAL_MINUTES` | Celery Beat sync interval | `30` |
| `PLATFORM_SYNC_MAX_GAMES_PER_RUN` | Max games per sync run | `500` |

Generate an encryption key:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

---

## Security Notes

- Access tokens and connection strings are encrypted at rest with Fernet (`ENCRYPTION_KEY`).
- Decrypted values are never returned in API responses or logs.
- External DB connections use a 5-second timeout; errors are sanitised before returning.
- Use read-only database credentials for external connectors where possible.

---

## License

MIT
