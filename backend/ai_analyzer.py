import json
import os
from pathlib import Path

import ollama
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:1b")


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

Analyse the supplied incident, evidence and runbooks.

Strict rules:
- Use only supplied evidence.
- Never invent investigation results.
- Clearly separate confirmed findings from possible causes.
- Do not recommend cleanup when the measured threshold is not exceeded.
- Do not execute commands or perform remediation.
- Human approval is mandatory for every remediation.

Return valid JSON with exactly these keys:
incident_overview: string
findings: array of strings
possible_root_cause: string
recommended_next_steps: array of strings
approval_required: boolean
remediation_executed: boolean
analysis_type: string

Incident information:
{json.dumps(context, indent=2)}
"""

    try:
        response = ollama.chat(
            model=OLLAMA_MODEL,
            messages=[
                {"role": "user", "content": prompt}
            ],
            format="json",
            options={"temperature": 0.1},
        )

        result = json.loads(
            response["message"]["content"]
        )

        # Validate the response structure.
        if not isinstance(result, dict):
            return None

        if not isinstance(result.get("incident_overview"), str):
            return None

        if not isinstance(result.get("findings"), list):
            return None

        if not all(
            isinstance(item, str)
            for item in result["findings"]
        ):
            return None

        if not isinstance(result.get("possible_root_cause"), str):
            return None

        if not isinstance(result.get("recommended_next_steps"), list):
            return None

        if not all(
            isinstance(item, str)
            for item in result["recommended_next_steps"]
        ):
            return None

        # Prevent cleanup recommendations when threshold is normal.
        disk = evidence.get("evidence", {}).get("disk_usage")

        if disk and not disk["threshold_exceeded"]:
            risky_words = (
                "delete",
                "remove",
                "cleanup",
                "clean up",
            )

            recommendations = " ".join(
                result["recommended_next_steps"]
            ).lower()

            if any(word in recommendations for word in risky_words):
                return None

        # Enforce safety fields in application code.
        result["approval_required"] = True
        result["remediation_executed"] = False
        result["analysis_type"] = "local_llm_analysis"

        return result

    except Exception as error:
        print(f"Local AI analysis unavailable: {error}")
        return None
