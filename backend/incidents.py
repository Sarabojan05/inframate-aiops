from datetime import datetime, timezone, timedelta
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
    now = datetime.now(timezone.utc)

    # Prevent identical incidents created within five minutes.
    existing_incidents = fetch_all_incidents()

    for existing in existing_incidents:
        if (
            existing["title"].strip().casefold()
            == data.title.strip().casefold()
            and existing["description"].strip().casefold()
            == data.description.strip().casefold()
            and existing["severity"].lower()
            == data.severity.lower()
            and existing["source"].lower()
            == data.source.lower()
        ):
            try:
                created_at = datetime.fromisoformat(
                    existing["created_at"]
                )

                if created_at.tzinfo is None:
                    created_at = created_at.replace(
                        tzinfo=timezone.utc
                    )

                if now - created_at <= timedelta(minutes=5):
                    return Incident(**existing)

            except (ValueError, TypeError):
                continue

    incident = Incident(
        **data.model_dump(),
        incident_id=f"INC-{uuid4().hex[:8].upper()}",
        created_at=now.isoformat(),
    )

    save_incident(incident)
    return incident


def get_all_incidents():
    return fetch_all_incidents()


def get_incident(incident_id: str):
    return fetch_incident(incident_id)
