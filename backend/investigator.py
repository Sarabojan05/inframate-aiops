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
        "root_cause_status": evidence.get(
            "root_cause_status",
            "requires_verification",
        ),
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

        summary["findings"].append(
            f"Total demo log files found: {disk['file_count']}."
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

    elif "nginx" in title or "nginx" in description:

        summary["findings"].append(
            "Nginx service availability has not yet been verified."
        )

        summary["findings"].append(
            "No service status or configuration evidence "
            "has been collected during this investigation."
        )

        summary["recommended_next_steps"] = [
            "Check the Nginx service status.",
            "Validate the Nginx configuration.",
            "Review relevant service logs.",
            "Obtain human approval before restarting the service.",
        ]

    else:

        summary["findings"].append(
            "The incident has been registered and its description "
            "has been reviewed."
        )

        summary["findings"].append(
            "Additional service-specific evidence is required "
            "to establish the root cause."
        )

        summary["recommended_next_steps"] = [
            "Identify the affected infrastructure component.",
            "Collect relevant service and monitoring evidence.",
            "Compare the findings with the original alert.",
            "Review relevant runbooks before selecting remediation.",
        ]

    return summary



def calculate_confidence(evidence):
    """
    Calculate investigation confidence from collected evidence.
    This measures evidence strength, not AI certainty.
    """

    status = evidence.get("root_cause_status")
    checks = evidence.get("checks", [])

    if status == "supported_by_evidence":
        score = 90
    elif status == "not_confirmed":
        score = 45
    else:
        score = 25

    if not checks:
        score = min(score, 25)

    if any(
        check.get("status") in ("not_checked", "pending")
        for check in checks
    ):
        score = min(score, 45)

    if status == "requires_verification":
        score = min(score, 35)

    level = (
        "High" if score >= 75
        else "Medium" if score >= 40
        else "Low"
    )

    return {
        "confidence_score": score,
        "confidence_level": level,
        "confidence_basis": (
            "Calculated from evidence collection and "
            "root-cause verification status."
        ),
    }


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
        "root_cause_status": "requires_verification",
        "evidence": {},
        "recommended_runbooks": runbooks,
    }

    # --------------------------------------------------
    # DISK INVESTIGATION
    # --------------------------------------------------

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

            evidence["root_cause_status"] = "supported_by_evidence"

        else:

            evidence["possible_cause"] = (
                "The current demo logs folder size is below "
                "the configured threshold. The original alert "
                "may refer to an earlier condition or another "
                "storage location. Further verification is required."
            )

            evidence["root_cause_status"] = "not_confirmed"

    # --------------------------------------------------
    # NGINX INVESTIGATION
    # --------------------------------------------------

    elif "nginx" in title or "nginx" in description:

        evidence["checks"].append({
            "check": "Nginx service",
            "purpose": "Verify whether the web service is running.",
            "status": "not_checked",
        })

        evidence["checks"].append({
            "check": "Port 8080",
            "purpose": "Verify application availability.",
            "status": "not_checked",
        })

        evidence["possible_cause"] = (
            "Nginx availability is a possible cause, "
            "but service status and application connectivity "
            "have not yet been verified."
        )

        evidence["root_cause_status"] = "not_confirmed"

    # --------------------------------------------------
    # GENERAL INCIDENT INVESTIGATION
    # --------------------------------------------------

    else:

        evidence["checks"].append({
            "check": "Incident description",
            "result": incident["description"],
            "status": "reviewed",
        })

        evidence["checks"].append({
            "check": "Service-specific evidence",
            "result": "Additional investigation required",
            "status": "pending",
        })

        evidence["possible_cause"] = (
            "The root cause cannot yet be established from "
            "the available incident information."
        )

        evidence["root_cause_status"] = "requires_verification"

    # --------------------------------------------------
    # BUILD RULE-BASED FALLBACK SUMMARY
    # --------------------------------------------------

    fallback_summary = build_investigation_summary(
        incident,
        evidence,
    )

    # --------------------------------------------------
    # LOCAL AI ANALYSIS
    # --------------------------------------------------

    try:

        ai_summary = generate_ai_summary(
            incident,
            evidence,
            runbooks,
        )

    except Exception as error:

        print(f"AI investigation unavailable: {error}")
        ai_summary = None

    if ai_summary:

        evidence["investigation_summary"] = ai_summary
        evidence["ai_status"] = "success"

    else:

        evidence["investigation_summary"] = fallback_summary
        evidence["ai_status"] = "fallback_rule_based"

    evidence.update(calculate_confidence(evidence))

    return evidence
