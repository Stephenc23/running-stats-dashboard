"""Garmin connection schemas."""
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, StringConstraints


class GarminConnect(BaseModel):
    """A Personal API key created by the user on Garmin Connect."""

    api_key: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4096, pattern=r"^[!-~]+$")]


class GarminStatus(BaseModel):
    """Whether Garmin is connected, and when every run was last checked."""

    available: bool  # False where Garmin refuses this server
    connected: bool
    synced_at: datetime | None
    retry_at: datetime | None  # Garmin asked us to wait until then


class GarminSyncResult(BaseModel):
    """Outcome of one page of imports."""

    added: int
    next_start: int | None  # None when there is nothing left to import
    retry_at: datetime | None  # set when Garmin asked us to wait before the next page
