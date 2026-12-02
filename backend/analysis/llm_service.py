
import os
import json
from pathlib import Path

from dotenv import load_dotenv
from google import genai
import time
import httpx

from google.genai.errors import APIError


# Load environment variables from project root
PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env", override=True)

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
MAX_RETRIES = 3

RETRYABLE_STATUS_CODES = {
    408,  # Request timeout
    429,  # Rate limit
    500,  # Internal server error
    502,  # Bad gateway
    503,  # Service unavailable
    504   # Gateway timeout
}


class GeminiServiceError(Exception):
    """Raised when Gemini API requests fail."""
    pass


# Define the structure Gemini must return
RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "incident_title": {
            "type": "string"
        },
        "executive_summary": {
            "type": "string"
        },
        "key_findings": {
            "type": "array",
            "items": {"type": "string"}
        },
        "possible_explanations": {
            "type": "array",
            "items": {"type": "string"}
        },
        "recommendations": {
            "type": "array",
            "items": {"type": "string"}
        }
    },
    "required": [
        "incident_title",
        "executive_summary",
        "key_findings",
        "possible_explanations",
        "recommendations"
    ]
}


def validate_analysis(analysis: object) -> dict:
    """
    Validate Gemini's response before accepting it.

    Checks:
    - Response must be a dictionary.
    - Exactly the expected five fields must exist.
    - Text fields must contain non-empty strings.
    - List fields must contain non-empty strings.
    - key_findings and recommendations cannot be empty.
    - possible_explanations is allowed to be empty.
    """

    if not isinstance(analysis, dict):
        raise ValueError("Gemini response must be a JSON object")

    required_fields = set(RESPONSE_SCHEMA["required"])
    received_fields = set(analysis.keys())

    # Check for missing fields
    missing_fields = required_fields - received_fields

    if missing_fields:
        raise ValueError(
            f"Gemini response missing fields: {sorted(missing_fields)}"
        )

    # Reject unexpected fields
    unexpected_fields = received_fields - required_fields

    if unexpected_fields:
        raise ValueError(
            f"Gemini response contains unexpected fields: "
            f"{sorted(unexpected_fields)}"
        )

    # Validate individual text fields
    text_fields = [
        "incident_title",
        "executive_summary"
    ]

    for field in text_fields:
        value = analysis[field]

        if not isinstance(value, str):
            raise ValueError(
                f"Gemini field '{field}' must be a string"
            )

        if not value.strip():
            raise ValueError(
                f"Gemini field '{field}' cannot be empty"
            )

    # Validate list fields
    list_fields = [
        "key_findings",
        "possible_explanations",
        "recommendations"
    ]

    for field in list_fields:
        value = analysis[field]

        if not isinstance(value, list):
            raise ValueError(
                f"Gemini field '{field}' must be a list"
            )

        # Findings and recommendations must contain at least
        # one item. Possible explanations may legitimately
        # be empty if the evidence does not support a hypothesis.
        if field in ["key_findings", "recommendations"] and not value:
            raise ValueError(
                f"Gemini field '{field}' cannot be an empty list"
            )

        for index, item in enumerate(value):
            if not isinstance(item, str):
                raise ValueError(
                    f"Gemini field '{field}' item {index} "
                    f"must be a string"
                )

            if not item.strip():
                raise ValueError(
                    f"Gemini field '{field}' item {index} "
                    f"cannot be empty"
                )

    return analysis


def generate_with_retries(client, prompt: str):
    """
    Call Gemini with limited retries for temporary API
    and network failures.

    Maximum attempts: 3
    Delays: 1 second, then 2 seconds.
    """

    for attempt in range(1, MAX_RETRIES + 1):

        try:
            interaction = client.interactions.create(
                model=MODEL_NAME,
                input=prompt,
                response_format={
                    "type": "text",
                    "mime_type": "application/json",
                    "schema": RESPONSE_SCHEMA
                }
            )

            return interaction

        except APIError as error:

            status_code = getattr(error, "code", None)

            # Permanent API errors should not be retried.
            if status_code not in RETRYABLE_STATUS_CODES:
                raise GeminiServiceError(
                    f"Gemini API failed with status {status_code}: {error}"
                ) from error

            # Stop after the final attempt.
            if attempt == MAX_RETRIES:
                raise GeminiServiceError(
                    f"Gemini API failed after {MAX_RETRIES} attempts: {error}"
                ) from error

            delay = 2 ** (attempt - 1)

            print(
                f"Gemini temporarily unavailable "
                f"(HTTP {status_code}). "
                f"Retrying in {delay} seconds..."
            )

            time.sleep(delay)

        except httpx.TransportError as error:

            if attempt == MAX_RETRIES:
                raise GeminiServiceError(
                    f"Gemini network request failed after "
                    f"{MAX_RETRIES} attempts: {error}"
                ) from error

            delay = 2 ** (attempt - 1)

            print(
                f"Gemini network error. "
                f"Retrying in {delay} seconds..."
            )

            time.sleep(delay)

    raise GeminiServiceError("Gemini request failed unexpectedly")


def analyze_incident(context: dict) -> dict:
    """
    Send incident context to Gemini and return
    a structured business analysis.
    """

    if not API_KEY:
        raise ValueError("GEMINI_API_KEY is missing")

    if not isinstance(context, dict):
        raise TypeError("Incident context must be a dictionary")

    client = genai.Client(api_key=API_KEY)

    prompt = f"""
You are MetricWatch, a business analytics assistant that analyzes
anomalies in business metrics.

Your task is to produce an accurate, evidence-based analysis of the
supplied incident.

STRICT ANALYSIS RULES:

A. EVIDENCE AND ACCURACY

1. Use ONLY the information provided in INCIDENT DATA.
2. Analyze every observation across the entire incident period.
3. Identify patterns that persist across multiple dates.
4. Compare affected metrics and identify movements that occur
   during the same period.
5. Distinguish isolated anomalies from sustained patterns.
6. Never invent numerical values, dates, metrics, units, or business
   context.
7. Never change or reinterpret the severity classifications
   supplied by the anomaly detector.
8. Do not describe a metric as increasing or decreasing unless
   supported by its observations.
9. When describing incident severity, distinguish the incident's
   maximum severity from the severity of individual anomalies.
   Never imply that every anomaly has the maximum severity.
10. When the context provides individual anomaly severity values,
    preserve those distinctions when discussing severity by date.

B. UNITS AND NUMERICAL VALUES

9. Never assume a currency, unit, or measurement scale.
10. Use a unit or currency symbol ONLY if it is explicitly supplied
    for that metric in INCIDENT DATA.
11. If a unit is missing or null, report numerical values without
    adding any currency symbol or measurement unit.
12. Do not convert, round, or otherwise modify numerical values
    unless necessary for readability. Any calculated percentage
    must be derived from supplied values.
13. Never assume that a metric named "revenue" is measured in
    dollars, rupees, or any particular currency.
    14. Prefer supplied change_percent values when explaining the
    magnitude of a change.
15. Avoid unnecessarily long decimal values. Round displayed
    values to at most two decimal places for readability.
16. Do not change the underlying values or severity classifications.

C. POSSIBLE EXPLANATIONS

14. Clearly distinguish observed facts from possible explanations.
15. Possible explanations are hypotheses, NOT confirmed root causes.
16. Do not claim that simultaneous metric movements prove
    causation.
17. Do not invent events such as server outages, marketing
    campaign changes, payment failures, or tracking problems.
18. You may suggest these as investigation possibilities only
    when relevant, and must clearly label them as unverified.
19. If the supplied data cannot establish a plausible explanation,
    explicitly state that the root cause cannot be determined
    from the available data.

D. RECOMMENDATIONS

20. Recommend specific investigations based on the affected
    metrics and observed patterns.
21. Do not claim that an investigation has already been performed.
22. Do not recommend actions based on events that have not
    been established by the supplied data.

E. OUTPUT QUALITY

23. Use clear, concise language suitable for a business manager.
24. Avoid repeating the same observation across multiple findings.
25. Prioritize the most significant findings.
26. Do not include unsupported assumptions merely to make
    the analysis sound more comprehensive.

OUTPUT FIELD GUIDANCE:

- incident_title: A concise title describing the incident.
- executive_summary: A short overview of the incident, its
  duration, affected metrics, and severity.
- key_findings: Evidence-based observations supported by the
  supplied data.
- possible_explanations: Unverified hypotheses, clearly identified
  as possibilities.
- recommendations: Specific investigations or checks.

If no reasonable explanation can be proposed from the available
evidence, return an empty possible_explanations array rather
than inventing one.

INCIDENT DATA:
{json.dumps(context, indent=2)}
"""

    interaction = generate_with_retries(client, prompt)

    if not interaction.output_text:
        raise ValueError("Gemini returned an empty response")

    analysis = json.loads(interaction.output_text)

    analysis = validate_analysis(analysis)

    return analysis
