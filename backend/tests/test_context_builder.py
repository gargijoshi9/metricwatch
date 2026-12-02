import json
from datetime import date

from analysis.context_builder import build_incident_context
import pytest


def test_rejects_missing_incident_field():
    incident = {
        "incident_id": 1,
        "anomalies": []
    }

    with pytest.raises(ValueError, match="Missing incident field"):
        build_incident_context(incident)

def test_rejects_empty_anomaly_list():
    incident = {
        "incident_id": 1,
        "start_date": "2026-09-25",
        "end_date": "2026-09-25",
        "anomaly_count": 0,
        "affected_metrics": [],
        "max_severity": "low",
        "overall_direction": "mixed",
        "anomalies": []
    }

    with pytest.raises(ValueError, match="at least one anomaly"):
        build_incident_context(incident)


def test_builds_incident_context():
    incident = {
        "incident_id": 1,
        "start_date": "2026-09-25",
        "end_date": "2026-09-25",
        "anomaly_count": 2,
        "affected_metrics": ["orders", "revenue"],
        "max_severity": "high",
        "overall_direction": "decline",
        "anomalies": [
            {
                "metric_name": "orders",
                "record_date": date(2026, 9, 25),
                "actual_value": 100,
                "baseline_value": 180,
                "change_percent": -44.4,
                "direction": "down",
                "severity": "high",
                "detection_method": "median_deviation"
            },
            {
                "metric_name": "revenue",
                "record_date": date(2026, 9, 25),
                "actual_value": 5000,
                "baseline_value": 9500,
                "change_percent": -47.4,
                "direction": "down",
                "severity": "high",
                "detection_method": "zscore"
            }
        ]
    }

    context = build_incident_context(incident)

    assert context["incident_id"] == 1
    assert context["anomaly_count"] == 2
    assert context["max_severity"] == "high"
    assert len(context["observations"]) == 2

    assert context["observations"][0]["metric"] == "orders"
    assert context["observations"][0]["date"] == "2026-09-25"

    # Ensure the output can be serialized into JSON
    json_output = json.dumps(context)

    assert isinstance(json_output, str)