from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class UserRegister(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    email: EmailStr
    password: str = Field(min_length=8)


class UserLogin(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: UUID
    username: str
    email: str
    elo_rating: int
    created_at: datetime

    model_config = {"from_attributes": True}


class GameCreate(BaseModel):
    opponent_id: UUID | None = None
    room_id: str | None = None


class GameResponse(BaseModel):
    id: UUID
    white_id: UUID
    black_id: UUID
    pgn: str
    result: str
    white_elo_delta: int
    black_elo_delta: int
    played_at: datetime
    source_platform: str = "caissaminds"
    external_id: str | None = None

    model_config = {"from_attributes": True}


class PlatformLinkResponse(BaseModel):
    id: UUID
    platform: str
    external_username: str
    last_synced_at: datetime | None
    last_game_id: str | None
    sync_enabled: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class PlatformLinkUpdate(BaseModel):
    sync_enabled: bool | None = None


class ChessdotcomLinkRequest(BaseModel):
    username: str = Field(min_length=1, max_length=128)


class ImportJobResponse(BaseModel):
    id: UUID
    source: str
    status: str
    games_found: int
    games_imported: int
    games_skipped: int
    error_message: str | None
    started_at: datetime
    finished_at: datetime | None

    model_config = {"from_attributes": True}


class ImportTriggerRequest(BaseModel):
    platform: str
    full_import: bool = False
    connector_id: UUID | None = None


class ConnectorCreateRequest(BaseModel):
    label: str
    db_type: str
    connection_string: str
    field_mapping: dict = Field(default_factory=dict)


class ConnectorTestRequest(BaseModel):
    db_type: str
    connection_string: str
    table_name: str | None = None


class ConnectorMappingUpdate(BaseModel):
    field_mapping: dict


class ConnectorResponse(BaseModel):
    id: UUID
    label: str
    db_type: str
    field_mapping: dict
    last_synced_at: datetime | None
    sync_enabled: bool
    created_at: datetime
    status: str = "connected"


class SuggestMappingRequest(BaseModel):
    sample_rows: list[dict]
    columns: list[str]


class BlunderResponse(BaseModel):
    id: UUID
    game_id: UUID
    player_id: UUID
    move_number: int
    uci: str
    fen_before: str
    eval_drop_centipawns: int
    coaching_text: str

    model_config = {"from_attributes": True}


class AnalysisStatusResponse(BaseModel):
    game_id: UUID
    status: str
    blunder_count: int = 0


class OpeningTreeNode(BaseModel):
    fen: str
    hash: str


class OpeningTreeEdge(BaseModel):
    uci: str
    san: str
    play_count: int


class OpeningTreePath(BaseModel):
    nodes: list[OpeningTreeNode]
    edges: list[OpeningTreeEdge]
    counts: list[int]
