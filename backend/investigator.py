from datetime import datetime, timezone

from backend.knowledge_base import search_runbooks
from backend.evidence_collector import collect_disk_evidence
from backend.ai_analyzer import generate_ai_summary


def build_investigation_summary(incident, evidence):

    title = incident["title"].lower()
    description = incident["description"].lower()

    summary = {
        "incident_overview": incident["title"],
        "reported_issue": incident["description"],
        "findings": [],
        "possible_root_cause": evidence["possible_cause"],
        "recommended_next_steps": [],
        "approval_required": True,
        "remediation_executed": False,
        "analysis_type": "evidence_based_rule_analysis",
    }

    if "disk" in title or "disk" in description:

        disk = evidence["evidence"]["disk_usage"]

        summary["findings"].append(
            f"Current demo logs folder usage is "
            f"{disk['total_size_mb']} MB."
        )

        if disk["threshold_exceeded"]:
            summary["findings"].append(
                f"The configured threshold of "
                f"{disk['threshold_mb']} MB has been exceeded."
            )

            summary["recommended_next_steps"] = [
                "Review the largest demo log files.",
                "Identify files that are no longer required.",
                "Obtain human approval before removing any files.",
                "Verify folder size after approved cleanup.",
            ]

        else:
            summary["findings"].append(
                f"The configured threshold of "
                f"{disk['threshold_mb']} MB has not been exceeded."
            )

            summary["recommended_next_steps"] = [
                "Verify the original alert and its timestamp.",
                "Check whether the alert refers to another storage location.",
                "Continue monitoring the demo logs folder.",
            ]

    if "nginx" in title or "nginx" in description:

        summary["findings"].append(
            "Nginx service status has not yet been checked."
        )

        summary["recommended_next_steps"] = [
            "Check the Nginx service status.",
            "Validate the Nginx configuration.",
            "Review relevant service logs.",
            "Obtain human approval before restarting the service.",
        ]

    return summary


def investigate_incident(incident):

    title = incident["title"].lower()
    description = incident["description"].lower()

    search_query = f"{title}. {description}"
    runbooks = search_runbooks(search_query)

    evidence = {
        "investigated_at": datetime.now(timezone.utc).isoformat(),
        "incident_id": incident["incident_id"],
        "incident_title": incident["title"],
        "checks": [],
        "possible_cause": "Further investigation required",
        "evidence": {},
        "recommended_runbooks": runbooks,
    }

    if "disk" in title or "disk" in description:

        disk_data = collect_disk_evidence()

        evidence["evidence"]["disk_usage"] = disk_data

        evidence["checks"].append({
            "check": "Demo logs folder size",
            "result": f"{disk_data['total_size_mb']} MB",
            "status": (
                "warning"
                if disk_data["threshold_exceeded"]
                else "normal"
            ),
        })

        evidence["checks"].append({
            "check": "Configured storage threshold",
            "result": f"{disk_data['threshold_mb']} MB",
            "status": (
                "exceeded"
                if disk_data["threshold_exceeded"]
                else "not exceeded"
            ),
        })

        evidence["checks"].append({
            "check": "Demo log files",
            "result": f"{disk_data['file_count']} files found",
            "status": "collected",
        })

        if disk_data["threshold_exceeded"]:
            evidence["possible_cause"] = (
                "The demo logs folder currently exceeds "
                "the configured storage threshold."
            )
        else:
            evidence["possible_cause"] = (
                "The current demo logs folder size is below "
                "the configured threshold. The original alert "
                "may refer to an earlier condition or another "
                "storage location. Further verification is required."
            )

    if "nginx" in title or "nginx" in description:

        evidence["checks"].append({
            "check": "Nginx service",
            "purpose": "Verify whether the web service is running.",
        })

        evidence["checks"].append({
            "check": "Port 8080",
            "purpose": "Verify application availability.",
        })

        evidence["possible_cause"] = (
            "The Nginx service may be stopped or unavailable."
        )

    # First build a safe fallback summary.
    fallback_summary = build_investigation_summary(
        incident,
        evidence,
    )

    # Ask the local LLM to analyse the incident.
    ai_summary = generate_ai_summary(
        incident,
        evidence,
        runbooks,
    )

    if ai_summary:
        evidence["investigation_summary"] = ai_summary
        evidence["ai_status"] = "success"
    else:
        evidence["investigation_summary"] = fallback_summary
        evidence["ai_status"] = "fallback_rule_based"

    return evidence
