"""Request bodies accepted by the API."""
import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from .scoring.features import FIRM_TYPES, SOURCES

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _clean_email(value: str) -> str:
    value = value.strip().lower()
    if not _EMAIL.match(value):
        raise ValueError("not a valid email address")
    return value


class Submission(BaseModel):
    submission_id: str = Field(min_length=1, max_length=100)
    email: str
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    company: str = Field(min_length=1, max_length=200)
    source: Literal[SOURCES]
    region: Literal["northeast", "southeast", "central", "west"]

    email_ok = field_validator("email")(_clean_email)


class Enrichment(BaseModel):
    matched: bool
    firm_size: int | None = Field(default=None, ge=0)
    aum_usd: float | None = Field(default=None, ge=0)
    firm_type: Literal[FIRM_TYPES] | None = None


class CrmRecord(BaseModel):
    hubspot_contact_id: str


class Handoff(BaseModel):
    channel: str = "slack"


class LifecycleChange(BaseModel):
    email: str
    stage: Literal["contacted", "qualified", "converted", "lost"]

    email_ok = field_validator("email")(_clean_email)
