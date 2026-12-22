import os
from pathlib import Path
from datetime import datetime, timezone
from collections import Counter

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.database import (
    create_notification,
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

    incident = create_incident(data)

    create_notification(
        incident.incident_id,
        "New incident detected",
        f"{incident.title} was created.",
        "incident",
    )

    return incident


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
    new_status = data.status.lower()

    if new_status not in {
        "open", "investigating", "approved",
        "resolved", "rejected",
    }:
        raise HTTPException(
            status_code=400,
            detail="Invalid incident status",
        )

    existing = get_incident(incident_id)

    if not existing:
        raise HTTPException(
            status_code=404,
            detail="Incident not found",
        )

    try:
        updated_incident = update_incident_status(
            incident_id,
            new_status,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error),
        )

    if new_status == "resolved" and existing["status"] != "resolved":
        create_notification(
            incident_id,
            "Incident resolved",
            f"Incident {incident_id} has been successfully resolved.",
            "resolution",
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
# REMEDIATION EXECUTION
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
        raise HTTPException(status_code=400, detail=str(error))

    except PermissionError as error:
        raise HTTPException(status_code=403, detail=str(error))

    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error))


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


# --------------------------------------------------
# INCIDENT PDF REPORT
# --------------------------------------------------

@app.get("/incidents/{incident_id}/report")
def download_incident_report(incident_id: str):
    from fastapi.responses import FileResponse
    from backend.pdf_report import generate_incident_pdf

    incident = get_incident(incident_id)

    if not incident:
        raise HTTPException(
            status_code=404,
            detail="Incident not found",
        )

    investigation = investigate_incident(incident)
    history = get_incident_history(incident_id)
    remediation = get_remediation_history(incident_id)

    report_path = generate_incident_pdf(
        incident,
        investigation,
        history,
        remediation,
    )

    return FileResponse(
        path=str(report_path),
        media_type="application/pdf",
        filename=f"{incident_id}_report.pdf",
    )


# --------------------------------------------------
# PROJECT KPI METRICS
# --------------------------------------------------

@app.get("/metrics")
def get_project_metrics():

    def parse_time(value):
        if not value:
            return None

        try:
            result = datetime.fromisoformat(
                str(value).replace("Z", "+00:00")
            )

            if result.tzinfo:
                result = result.astimezone(
                    timezone.utc
                ).replace(tzinfo=None)

            return result

        except (ValueError, TypeError):
            return None

    incidents = get_all_incidents()

    total = len(incidents)
    resolved = 0
    resolution_minutes = []
    approved_decisions = 0
    rejected_decisions = 0
    all_remediations = []

    titles = Counter(
        str(item.get("title", "")).strip().lower()
        for item in incidents
        if item.get("title")
    )

    recurring_count = sum(
        count - 1
        for count in titles.values()
        if count > 1
    )

    status_breakdown = Counter(
        str(item.get("status", "open")).lower()
        for item in incidents
    )

    severity_breakdown = Counter(
        str(item.get("severity", "unknown")).lower()
        for item in incidents
    )

    for incident in incidents:
        incident_id = incident["incident_id"]
        history = get_incident_history(incident_id)

        for entry in history:
            new_status = entry.get("new_status")

            if new_status == "approved":
                approved_decisions += 1
            elif new_status == "rejected":
                rejected_decisions += 1

        resolved_entries = [
            entry for entry in history
            if entry.get("new_status") == "resolved"
        ]

        if resolved_entries:
            resolved += 1

            created = parse_time(incident.get("created_at"))
            completed = parse_time(
                resolved_entries[-1].get("changed_at")
            )

            if created and completed and completed >= created:
                resolution_minutes.append(
                    (completed - created).total_seconds() / 60
                )

        remediation = get_remediation_history(incident_id)
        all_remediations.extend(remediation)

    decisions = approved_decisions + rejected_decisions

    successful_remediations = sum(
        1 for item in all_remediations
        if item.get("verification_status") == "SUCCESS"
    )

    average_resolution = (
        round(
            sum(resolution_minutes) / len(resolution_minutes),
            2,
        )
        if resolution_minutes else None
    )

    return {
        "total_incidents": total,
        "resolved_incidents": resolved,
        "average_resolution_minutes": average_resolution,
        "approval_rate_percent": (
            round(approved_decisions / decisions * 100, 2)
            if decisions else None
        ),
        "remediation_executions": len(all_remediations),
        "remediation_success_rate_percent": (
            round(
                successful_remediations / len(all_remediations) * 100,
                2,
            )
            if all_remediations else None
        ),
        "recurring_incidents": recurring_count,
        "status_breakdown": dict(status_breakdown),
        "severity_breakdown": dict(severity_breakdown),
    }


# --------------------------------------------------
# PROMETHEUS ALERT WEBHOOK
# --------------------------------------------------

@app.post("/alerts")
def receive_prometheus_alert(payload: dict):

    created = []
    skipped = []

    for alert in payload.get("alerts", []):

        if alert.get("status") != "firing":
            continue

        labels = alert.get("labels", {})
        annotations = alert.get("annotations", {})

        title = labels.get(
            "alertname",
            "Infrastructure Alert",
        )

        severity = labels.get("severity", "medium").lower()

        if severity == "warning":
            severity = "medium"

        if severity not in ["low", "medium", "high", "critical"]:
            severity = "medium"

        description = annotations.get(
            "description",
            annotations.get(
                "summary",
                "Prometheus detected an issue.",
            ),
        )

        existing = get_all_incidents()

        duplicate = any(
            item.get("source") == "prometheus"
            and item.get("title") == title
            and item.get("status") not in ["resolved", "rejected"]
            for item in existing
        )

        if duplicate:
            skipped.append(title)
            continue

        incident_data = IncidentCreate(
            title=title,
            description=description,
            severity=severity,
            source="prometheus",
        )

        incident = create_incident(incident_data)

        created.append(incident.incident_id)

        create_notification(
            incident.incident_id,
            "Infrastructure alert detected",
            f"Prometheus detected: {title}",
            "alert",
        )

    return {
        "message": "Prometheus alerts processed",
        "created_incidents": created,
        "skipped_duplicates": skipped,
    }


# --------------------------------------------------
# PROMETHEUS COMPATIBLE METRICS
# --------------------------------------------------

@app.get("/prometheus-metrics")
def prometheus_compatible_metrics():
    from fastapi.responses import Response

    metrics = get_project_metrics()

    output = [
        "# HELP inframate_total_incidents Total incidents",
        "# TYPE inframate_total_incidents gauge",
        f"inframate_total_incidents {metrics['total_incidents']}",
        "# HELP inframate_resolved_incidents Resolved incidents",
        "# TYPE inframate_resolved_incidents gauge",
        f"inframate_resolved_incidents {metrics['resolved_incidents']}",
        "# HELP inframate_approval_rate_percent Approval rate",
        "# TYPE inframate_approval_rate_percent gauge",
        f"inframate_approval_rate_percent {metrics['approval_rate_percent'] or 0}",
        "# HELP inframate_remediation_executions Remediation executions",
        "# TYPE inframate_remediation_executions gauge",
        f"inframate_remediation_executions {metrics['remediation_executions']}",
    ]

    return Response(
        content="\n".join(output) + "\n",
        media_type="text/plain; version=0.0.4",
    )


# --------------------------------------------------
# NOTIFICATION CENTRE
# --------------------------------------------------

@app.get("/notifications")
def list_notifications():
    from backend.database import fetch_notifications
    return fetch_notifications()


@app.patch("/notifications/{notification_id}/read")
def read_notification(notification_id: int):
    from backend.database import mark_notification_read

    updated = mark_notification_read(notification_id)

    if not updated:
        raise HTTPException(
            status_code=404,
            detail="Notification not found",
        )

    return {"message": "Notification marked as read"}


@app.patch("/notifications/read-all")
def read_all_notifications():
    from backend.database import mark_all_notifications_read

    updated = mark_all_notifications_read()

    return {
        "message": "All notifications marked as read",
        "updated_count": updated,
    }
