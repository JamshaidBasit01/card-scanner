from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Kind = Literal["email", "phone", "website", "social"]


class ContactIn(BaseModel):
    kind: Kind
    label: str | None = Field(default=None, max_length=60)
    value: str = Field(min_length=1, max_length=300)


class ContactOut(ContactIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    normalized: str | None = None


class CardOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str | None
    job_title: str | None
    company: str | None
    department: str | None
    address: str | None
    notes: str | None
    extra: dict[str, str] = {}
    raw_text: str | None
    image_url: str
    confidence: float
    extractor: str
    review: list[str] = []
    created_at: datetime
    updated_at: datetime
    contacts: list[ContactOut] = []
    # only filled by the scan endpoint
    is_duplicate: bool = False
    similar_card_ids: list[int] = []


class CardUpdate(BaseModel):
    full_name: str | None = None
    job_title: str | None = None
    company: str | None = None
    department: str | None = None
    address: str | None = None
    notes: str | None = None
    extra: dict[str, str] | None = None
    contacts: list[ContactIn] | None = None  # when sent, replaces all contacts


class Stats(BaseModel):
    cards: int
    companies: int
    emails: int
    phones: int
    needs_review: int


class QueryIn(BaseModel):
    sql: str = Field(min_length=1, max_length=4000)


class CardList(BaseModel):
    items: list[CardOut]
    total: int
