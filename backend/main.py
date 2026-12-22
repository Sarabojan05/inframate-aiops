import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.database import (
    initialize_database,
    initialize_history_table,
)
from backend.incidents import (
    IncidentCreate,
    create_incident,
    get_all_incidents,
    get_incident,
)
from backend.investigator import investigate_incident
from backend.status_manager import (
    update_incident_status,
    get_incident_history,
)
from backend.remediation_manager import (
    initialize_remediation_table,
    run_approved_remediation,
    get_remediation_history,
)

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

APP_NAME = os.getenv("APP_NAME", "InfraMate")
APP_ENV = os.getenv("APP_ENV", "development")

# Initialize database tables.
initialize_database()
initialize_history_table()
initialize_remediation_table()

app = FastAPI(
    title=APP_NAME,
    description="AI-powered Infrastructure Operations Assistant",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class IncidentStatusUpdate(BaseModel):
    status: str


class RemediationRequest(BaseModel):
    playbook_name: str
    confirmation: str


@app.get("/")
def home():
    return {
        "message": "Welcome to InfraMate!",
        "description": "AI-powered Infrastructure Operations Assistant",
        "tagline": "Detect. Investigate. Approve. Resolve.",
        "status": "running",
    }


@app.get("/health")
def health_check():
    return {
        "application": APP_NAME,
        "environment": APP_ENV,
        "database": "connected",
        "status": "healthy",
    }


@app.post("/incidents", status_code=201)
def add_incident(data: IncidentCreate):

    allowed_severities = [
        "low",
        "medium",
        "high",
        "critical",
    ]

    if data.severity.lower() not in allowed_severities:
        raise HTTPException(
            status_code=400,
            detail="Severity must be low, medium, high, or critical",
        )

    data.severity = data.severity.lower()

    return create_incident(data)


@app.get("/incidents")
def list_incidents():

    all_incidents = get_all_incidents()

    return {
        "total": len(all_incidents),
        "incidents": all_incidents,
    }


@app.get("/incidents/{incident_id}")
def incident_details(incident_id: str):

    incident = get_incident(incident_id)

    if not incident:
        raise HTTPException(
            status_code=404,
            detail="Incident not found",
        )

    return incident


@app.post("/incidents/{incident_id}/investigate")
def investigate(incident_id: str):

    incident = get_incident(incident_id)

    if not incident:
        raise HTTPException(
            status_code=404,
            detail="Incident not found",
        )

    return investigate_incident(incident)


@app.patch("/incidents/{incident_id}/status")
def change_incident_status(
    incident_id: str,
    data: IncidentStatusUpdate,
):

    allowed_statuses = [
        "open",
        "investigating",
        "approved",
        "resolved",
        "rejected",
    ]

    new_status = data.status.lower()

    if new_status not in allowed_statuses:
        raise HTTPException(
            status_code=400,
            detail="Invalid incident status",
        )

    updated_incident = update_incident_status(
        incident_id,
        new_status,
    )

    if not updated_incident:
        raise HTTPException(
            status_code=404,
            detail="Incident not found",
        )

    return {
        "message": "Incident status updated successfully",
        "incident": updated_incident,
    }


@app.get("/incidents/{incident_id}/history")
def incident_history(incident_id: str):

    incident = get_incident(incident_id)

    if not incident:
        raise HTTPException(
            status_code=404,
            detail="Incident not found",
        )

    history = get_incident_history(incident_id)

    return {
        "incident_id": incident_id,
        "total_changes": len(history),
        "history": history,
    }


# --------------------------------------------------
# Remediation Execution
# --------------------------------------------------

@app.post("/incidents/{incident_id}/remediate")
def remediate_incident(
    incident_id: str,
    data: RemediationRequest,
):

    incident = get_incident(incident_id)

    if not incident:
        raise HTTPException(
            status_code=404,
            detail="Incident not found",
        )

    if incident["status"] != "approved":
        raise HTTPException(
            status_code=403,
            detail="Incident must be approved before remediation",
        )

    if data.confirmation != "EXECUTE":
        raise HTTPException(
            status_code=400,
            detail="Explicit EXECUTE confirmation is required",
        )

    try:

        result = run_approved_remediation(
            incident_id,
            data.playbook_name,
        )

        return {
            "message": "Remediation execution completed",
            "result": result,
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    except PermissionError as error:
        raise HTTPException(
            status_code=403,
            detail=str(error),
        )

    except FileNotFoundError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error),
        )


@app.get("/incidents/{incident_id}/remediation-history")
def remediation_history(incident_id: str):

    incident = get_incident(incident_id)

    if not incident:
        raise HTTPException(
            status_code=404,
            detail="Incident not found",
        )

    history = get_remediation_history(incident_id)

    return {
        "incident_id": incident_id,
        "total_executions": len(history),
        "history": history,
    }
