from datetime import datetime, timezone
from uuid import uuid4

from pydantic import BaseModel, Field

from backend.database import (
    save_incident,
    fetch_all_incidents,
    fetch_incident,
)


class IncidentCreate(BaseModel):
    title: str = Field(min_length=3, max_length=150)
    description: str = Field(min_length=5)
    severity: str = Field(default="medium")
    source: str = Field(default="manual")


class Incident(BaseModel):
    incident_id: str
    title: str
    description: str
    severity: str
    source: str
    status: str = "open"
    created_at: str


def create_incident(data: IncidentCreate):
    incident = Incident(
        **data.model_dump(),
        incident_id=f"INC-{uuid4().hex[:8].upper()}",
        created_at=datetime.now(timezone.utc).isoformat(),
    )

    save_incident(incident)
    return incident


def get_all_incidents():
    return fetch_all_incidents()


def get_incident(incident_id: str):
    return fetch_incident(incident_id)
