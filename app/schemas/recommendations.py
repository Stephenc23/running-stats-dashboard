"""Training advice schemas."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class NextRun(BaseModel):
    """What to do next. Distance, time and pace are empty on a rest day."""

    kind: Literal["rest", "easy", "long", "tempo"]
    title: str
    detail: str
    reason: str
    distance_km: float | None = None
    minutes: int | None = None
    # Minutes per km, quickest first. Empty when there is no recent best to work from.
    pace_from: float | None = None
    pace_to: float | None = None


class TrainingPaces(BaseModel):
    """Paces in minutes per km, and the best time they come from."""

    easy_from: float
    easy_to: float
    tempo: float
    distance_m: float
    seconds: float
    run_id: int
    treadmill: bool
    started_at: datetime


class RecommendationsResponse(BaseModel):
    """The next run, and the recent training it is based on."""

    next: NextRun
    week_km: float
    usual_week_km: float | None
    last_long_at: datetime | None
    last_hard_at: datetime | None
    paces: TrainingPaces | None
