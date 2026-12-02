from datetime import date

from analysis.incident_grouper import group_incidents


def test_groups_anomalies_within_window():
    anomalies = [
        {
            "metric_name": "website_visits",
            "record_date": date(2026, 9, 25),
            "actual_value": 3000,
            "severity": "high",
            "direction": "down"
        },
        {
            "metric_name": "orders",
            "record_date": date(2026, 9, 26),
            "actual_value": 100,
            "severity": "medium",
            "direction": "down"
        },
        {
            "metric_name": "revenue",
            "record_date": date(2026, 9, 27),
            "actual_value": 5000,
            "severity": "high",
            "direction": "down"
        }
    ]

    incidents = group_incidents(anomalies)

    assert len(incidents) == 1
    assert incidents[0]["anomaly_count"] == 3
    assert incidents[0]["affected_metrics"] == [
        "orders",
        "revenue",
        "website_visits"
    ]

def test_separates_anomalies_outside_window():
    anomalies = [
        {
            "metric_name": "website_visits",
            "record_date": date(2026, 9, 25),
            "actual_value": 3000,
            "severity": "high",
            "direction": "down"
        },
        {
            "metric_name": "revenue",
            "record_date": date(2026, 10, 5),
            "actual_value": 5000,
            "severity": "high",
            "direction": "down"
        }
    ]

    incidents = group_incidents(anomalies, window_days=3)

    assert len(incidents) == 2
    assert incidents[0]["anomaly_count"] == 1
    assert incidents[1]["anomaly_count"] == 1

def test_sorts_anomalies_chronologically():
    anomalies = [
        {
            "metric_name": "revenue",
            "record_date": date(2026, 9, 27),
            "actual_value": 5000,
            "severity": "high",
            "direction": "down"
        },
        {
            "metric_name": "website_visits",
            "record_date": date(2026, 9, 25),
            "actual_value": 3000,
            "severity": "high",
            "direction": "down"
        }
    ]

    incidents = group_incidents(anomalies)

    assert len(incidents) == 1
    assert incidents[0]["start_date"] == "2026-09-25"
    assert incidents[0]["end_date"] == "2026-09-27"

def test_does_not_allow_incident_to_grow_indefinitely():
    anomalies = [
        {
            "metric_name": "website_visits",
            "record_date": date(2026, 9, 25),
            "actual_value": 3000,
            "severity": "high",
            "direction": "down"
        },
        {
            "metric_name": "orders",
            "record_date": date(2026, 9, 27),
            "actual_value": 100,
            "severity": "medium",
            "direction": "down"
        },
        {
            "metric_name": "revenue",
            "record_date": date(2026, 9, 29),
            "actual_value": 5000,
            "severity": "high",
            "direction": "down"
        }
    ]

    incidents = group_incidents(anomalies, window_days=3)

    assert len(incidents) == 2
    assert incidents[0]["anomaly_count"] == 2
    assert incidents[1]["anomaly_count"] == 1