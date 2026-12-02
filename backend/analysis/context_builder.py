def build_incident_context(incident):
    """
    Convert an incident into a structured context for LLM analysis.
    """

    required_incident_fields = [
        "incident_id",
        "start_date",
        "end_date",
        "anomaly_count",
        "affected_metrics",
        "max_severity",
        "overall_direction",
        "anomalies"
    ]

    for field in required_incident_fields:
        if field not in incident:
            raise ValueError(f"Missing incident field: {field}")

    if not incident["anomalies"]:
        raise ValueError("Incident must contain at least one anomaly")

    observations = []

    for anomaly in incident["anomalies"]:
        required_anomaly_fields = [
        "metric_name",
        "record_date",
        "actual_value",
        "baseline_value",
        "change_percent",
        "direction",
        "severity",
        "detection_method"
        ]

        for field in required_anomaly_fields:
            if field not in anomaly:
                raise ValueError(f"Missing anomaly field: {field}")
            
        observations.append({
            "metric": anomaly["metric_name"],
            "date": anomaly["record_date"].isoformat(),
            "actual_value": anomaly["actual_value"],
            "baseline_value": anomaly["baseline_value"],
            "change_percent": anomaly["change_percent"],
            "direction": anomaly["direction"],
            "severity": anomaly["severity"],
            "detection_method": anomaly["detection_method"]
        })

    context = {
        "incident_id": incident["incident_id"],
        "period": {
            "start": incident["start_date"],
            "end": incident["end_date"]
        },
        "affected_metrics": incident["affected_metrics"],
        "anomaly_count": incident["anomaly_count"],
        "max_severity": incident["max_severity"],
        "overall_direction": incident["overall_direction"],
        "observations": observations
    }

    return context