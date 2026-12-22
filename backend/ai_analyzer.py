import json
import os
from pathlib import Path

import ollama
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:1b")


def extract_response_content(response):

    # Support dictionary responses.
    if isinstance(response, dict):
        message = response.get("message", {})

        if isinstance(message, dict):
            return message.get("content", "")

        return getattr(message, "content", "")

    # Support Ollama response objects.
    message = getattr(response, "message", None)

    if message is not None:
        return getattr(message, "content", "")

    return ""


def validate_ai_summary(result):

    if not isinstance(result, dict):
        return False

    required_fields = {
        "incident_overview": str,
        "findings": list,
        "possible_root_cause": str,
        "recommended_next_steps": list,
    }

    for field, expected_type in required_fields.items():

        if not isinstance(result.get(field), expected_type):
            return False

    if not all(
        isinstance(item, str)
        for item in result["findings"]
    ):
        return False

    if not all(
        isinstance(item, str)
        for item in result["recommended_next_steps"]
    ):
        return False

    if not result["incident_overview"].strip():
        return False

    if not result["possible_root_cause"].strip():
        return False

    return True


def generate_ai_summary(incident, evidence, runbooks):

    context = {
        "incident": incident,
        "collected_evidence": evidence,
        "relevant_runbooks": [
            {
                "filename": item["metadata"]["filename"],
                "content": item["content"],
            }
            for item in runbooks
        ],
    }

    prompt = f"""
You are InfraMate, an infrastructure incident investigation assistant.

Analyse the supplied incident, collected evidence and relevant runbooks.

STRICT RULES:

1. Use only the supplied evidence.
2. Never invent investigation results.
3. Clearly distinguish confirmed findings from possible causes.
4. Do not recommend cleanup if the measured storage threshold
   has not been exceeded.
5. Do not claim a service is stopped unless evidence confirms it.
6. Do not execute commands or perform remediation.
7. Human approval is mandatory for every remediation.
8. If evidence is insufficient, explicitly say further
   investigation is required.
9. Keep findings and recommendations clear and concise.

Return valid JSON with exactly these keys:

incident_overview: string
findings: array of strings
possible_root_cause: string
recommended_next_steps: array of strings
approval_required: boolean
remediation_executed: boolean
analysis_type: string

Incident information:

{json.dumps(context, indent=2, default=str)}
"""

    try:

        print(
            f"InfraMate AI: Requesting analysis using {OLLAMA_MODEL}"
        )

        response = ollama.chat(
            model=OLLAMA_MODEL,
            messages=[
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
            format="json",
            options={
                "temperature": 0.1,
            },
        )

        content = extract_response_content(response)

        if not content:
            print("InfraMate AI: Ollama returned empty content.")
            return None

        result = json.loads(content)

        if not validate_ai_summary(result):
            print("InfraMate AI: Invalid response structure.")
            return None

        # Reject unsupported findings when no evidence or runbooks exist.
        collected = evidence.get("evidence", evidence)

        has_evidence = bool(collected) and any(
            value is not None and value != [] and value != {}
            for value in collected.values()
        )

        if not runbooks and not has_evidence:
            print(
                "InfraMate AI: Insufficient evidence. "
                "Returning a safe investigation result."
            )

            result["findings"] = [
                "No supporting infrastructure evidence was collected."
            ]
            result["possible_root_cause"] = (
                "Root cause cannot be determined from the available evidence."
            )
            result["recommended_next_steps"] = [
                "Collect relevant infrastructure metrics and service status.",
                "Verify the original alert details.",
                "Run the investigation again after collecting evidence.",
            ]

        # Prevent actual cleanup instructions when threshold is normal.
        disk = evidence.get(
            "evidence", {}
        ).get("disk_usage")

        if disk and not disk.get("threshold_exceeded", False):

            risky_phrases = (
                "delete files",
                "remove files",
                "delete logs",
                "remove logs",
                "clean up the logs",
                "clean up files",
                "perform cleanup",
                "run cleanup",
            )

            recommendations = " ".join(
                result["recommended_next_steps"]
            ).lower()

            print(
                "InfraMate AI recommendations:",
                recommendations
            )

            if any(
                phrase in recommendations
                for phrase in risky_phrases
            ):
                print(
                    "InfraMate AI: Unsafe cleanup instruction rejected."
                )
                return None

        # Evidence-based output quality and safety checks.
        disk = evidence.get(
            "evidence", {}
        ).get("disk_usage")

        def remove_duplicates(items):
            cleaned = []
            seen = set()

            for item in items:
                value = item.strip()
                key = value.casefold()

                if value and key not in seen:
                    seen.add(key)
                    cleaned.append(value)

            return cleaned

        result["findings"] = remove_duplicates(
            result["findings"]
        )

        result["recommended_next_steps"] = remove_duplicates(
            result["recommended_next_steps"]
        )

        if disk and not disk.get("threshold_exceeded", False):

            # Reject claims that contradict measured disk evidence.
            contradiction_phrases = (
                "has exceeded the configured",
                "has exceeded the threshold",
                "threshold has been exceeded",
                "threshold was exceeded",
                "above the configured threshold",
            )

            result["findings"] = [
                finding
                for finding in result["findings"]
                if not any(
                    phrase in finding.lower()
                    for phrase in contradiction_phrases
                )
                and not (
                    "demo logs folder" in finding.lower()
                    and "exceeded" in finding.lower()
                )
            ]

            # Never recommend file removal when usage is normal.
            risky_words = (
                "delete",
                "remove",
                "cleanup",
                "clean up",
                "purge",
                "truncate",
            )

            safe_recommendations = [
                item
                for item in result["recommended_next_steps"]
                if not any(
                    word in item.lower()
                    for word in risky_words
                )
            ]

            result["recommended_next_steps"] = safe_recommendations

            if not result["recommended_next_steps"]:
                result["recommended_next_steps"] = [
                    "Verify the original alert and its timestamp.",
                    "Check whether another storage location triggered the alert.",
                    "Continue monitoring the demo logs folder.",
                ]

        # Enforce safety fields in application code.
        result["approval_required"] = True
        result["remediation_executed"] = False
        result["analysis_type"] = "local_llm_analysis"

        print("InfraMate AI: Analysis completed successfully.")

        return result

    except json.JSONDecodeError as error:

        print(f"InfraMate AI: Invalid JSON response: {error}")
        return None

    except Exception as error:

        print(
            f"InfraMate AI unavailable: "
            f"{type(error).__name__}: {error}"
        )

        return None
