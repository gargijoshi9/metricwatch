from analysis.llm_service import analyze_incident

test_context = {
    "incident_id": 5,
    "period": {
        "start": "2026-09-25",
        "end": "2026-09-27"
    },
    "affected_metrics": [
        "orders",
        "revenue",
        "website_visits"
    ],
    "anomaly_count": 9,
    "max_severity": "high",
    "overall_direction": "decline",
    "observations": [
        {
            "metric": "website_visits",
            "date": "2026-09-25",
            "actual_value": 2997,
            "baseline_value": 4897.5,
            "change_percent": -38.8,
            "direction": "down",
            "severity": "medium",
            "detection_method": "median_deviation"
        },
        {
            "metric": "orders",
            "date": "2026-09-25",
            "actual_value": 120,
            "baseline_value": 219.28,
            "change_percent": -45.3,
            "direction": "down",
            "severity": "high",
            "detection_method": "zscore"
        },
        {
            "metric": "revenue",
            "date": "2026-09-25",
            "actual_value": 7654.41,
            "baseline_value": 14930.08,
            "change_percent": -48.7,
            "direction": "down",
            "severity": "high",
            "detection_method": "zscore"
        }
    ]
}

analysis = analyze_incident(test_context)

print("\nGEMINI ANALYSIS")
print("================")

for key, value in analysis.items():
    print(f"\n{key}:")
    print(value)