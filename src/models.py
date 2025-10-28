from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, field_validator


class IssueType(str, Enum):
    billing = "billing"
    technical = "technical"
    account = "account"
    general = "general"


class Urgency(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


class Channel(str, Enum):
    phone = "phone"
    email = "email"
    chat = "chat"
    unknown = "unknown"


class StatusSuggestion(str, Enum):
    open = "open"
    in_progress = "in_progress"
    resolved = "resolved"


class Entities(BaseModel):
    model_config = ConfigDict(extra="forbid")

    amount: Optional[float] = None
    invoice_period: Optional[str] = None
    ticket_id: Optional[str] = None
    device: Optional[str] = None
    address_move: Optional[bool] = None

    @field_validator("amount", mode="before")
    @classmethod
    def coerce_amount(cls, v):
        if v is None or v == "":
            return None
        if isinstance(v, (int, float)):
            return float(v)
        if isinstance(v, str):
            s = v.strip().replace(",", ".")
            # Remove currency symbols and spaces
            for token in ["$", "€", "£", "₺", "TRY", "USD", "EUR"]:
                s = s.replace(token, "")
            try:
                return float(s)
            except ValueError:
                return None
        return None

    @field_validator("address_move", mode="before")
    @classmethod
    def coerce_bool(cls, v):
        if v is None or v == "":
            return None
        if isinstance(v, bool):
            return v
        if isinstance(v, (int, float)):
            return bool(v)
        if isinstance(v, str):
            s = v.strip().lower()
            if s in {"yes", "y", "true", "1", "evet", "doğru"}:
                return True
            if s in {"no", "n", "false", "0", "hayır", "yanlış"}:
                return False
        return None


class TicketExtraction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    issue_type: IssueType
    urgency: Urgency
    channel: Channel
    entities: Entities
    summary: str
    status_suggestion: StatusSuggestion


