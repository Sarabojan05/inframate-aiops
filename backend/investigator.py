from datetime import datetime, timezone

from backend.knowledge_base import search_runbooks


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
        "recommended_runbooks": runbooks,
    }

    if "nginx" in title or "nginx" in description:
        evidence["checks"].append({
            "check": "Nginx service",
            "purpose": "Verify whether the web service is running",
        })

        evidence["checks"].append({
            "check": "Port 8080",
            "purpose": "Verify application availability",
        })

        evidence["possible_cause"] = (
            "The Nginx service may be stopped or unavailable."
        )

    if "disk" in title or "disk" in description:
        evidence["checks"].append({
            "check": "Disk usage",
            "purpose": "Check available disk space",
        })

        evidence["checks"].append({
            "check": "Demo logs folder",
            "purpose": "Check whether the demo logs folder "
                       "exceeds its configured threshold",
        })

        evidence["possible_cause"] = (
            "The demo logs folder may have exceeded "
            "its configured storage threshold."
        )

    return evidence
