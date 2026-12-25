"""Public precomputed GeoAI prediction request/response contract."""
from datetime import date
import math
import re
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictFloat, field_validator, model_validator

Task = Literal["flood_risk", "landcover_change"]
Version = Annotated[str, Field(pattern=r"^v[0-9]{1,6}\.[0-9]{1,6}\.[0-9]{1,6}$")]
STUDY_BBOX = (51.05, 35.50, 51.75, 35.90)


def validate_date(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("Expected Gregorian ISO date YYYY-MM-DD")
    parsed = date.fromisoformat(value)
    if not date(2015, 6, 23) <= parsed <= date.today():
        raise ValueError("Date outside supported range")
    return value


class PredictionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    lat: StrictFloat = Field(ge=35.50, le=35.90, allow_inf_nan=False)
    lon: StrictFloat = Field(ge=51.05, le=51.75, allow_inf_nan=False)
    task: Task
    model_version: Version | None = None
    target_date: str | None = Field(default=None, description="Gregorian ISO date YYYY-MM-DD")

    @field_validator("target_date", mode="before")
    @classmethod
    def date_format(cls, value):
        return None if value is None else validate_date(value)


class PredictionRecord(BaseModel):
    """One published cell of a precomputed prediction, not a training model."""
    model_config = ConfigDict(extra="forbid")
    task: Task
    model_version: Version
    target_date: str
    processing_version: str = Field(min_length=1, max_length=80)
    cell_id: str = Field(min_length=1, max_length=100)
    bbox: tuple[StrictFloat, StrictFloat, StrictFloat, StrictFloat]
    value: StrictFloat = Field(ge=0, le=1, allow_inf_nan=False)
    label: str = Field(min_length=1, max_length=80)
    source: str = Field(min_length=1, max_length=300)
    provenance: str = Field(min_length=1, max_length=500)
    synthetic: bool

    @field_validator("target_date", mode="before")
    @classmethod
    def date_format(cls, value):
        return validate_date(value)

    @model_validator(mode="after")
    def check_bbox(self):
        west, south, east, north = self.bbox
        if not all(math.isfinite(x) for x in self.bbox):
            raise ValueError("Nonfinite cell bounds")
        if not (STUDY_BBOX[0] <= west < east <= STUDY_BBOX[2] and
                STUDY_BBOX[1] <= south < north <= STUDY_BBOX[3]):
            raise ValueError("Cell bounds must be inside the study area")
        return self


class PredictionResponse(BaseModel):
    success: Literal[True] = True
    data: PredictionRecord


class ModelDescriptor(BaseModel):
    task: Task
    model_version: Version
    processing_version: str
    target_dates: list[str]
    source: str
    provenance: str
    synthetic: bool


class ModelsResponse(BaseModel):
    success: Literal[True] = True
    data: list[ModelDescriptor]
