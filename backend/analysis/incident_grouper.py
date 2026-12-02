from datetime import timedelta

def create_incident(incident_id, anomalies):

    severities = [a["severity"] for a in anomalies]

    severity_rank = {
        "low": 1,
        "medium": 2,
        "high": 3
    }

    max_severity = max(
        severities,
        key=lambda severity: severity_rank[severity]
    )

    directions = {a["direction"] for a in anomalies}

    if directions == {"down"}:
        overall_direction = "decline"
    elif directions == {"up"}:
        overall_direction = "increase"
    else:
        overall_direction = "mixed"

    dates = [anomaly["record_date"] for anomaly in anomalies]

    affected_metrics = sorted({
        anomaly["metric_name"]
        for anomaly in anomalies
    })

    return {
        "incident_id": incident_id,
        "start_date": min(dates).isoformat(),
        "end_date": max(dates).isoformat(),
        "anomaly_count": len(anomalies),
        "affected_metrics": affected_metrics,
        "anomalies": anomalies,
        "max_severity": max_severity,
        "overall_direction": overall_direction,
    }

    


def group_incidents(anomalies, window_days=3):
    if not anomalies:
        return []

    sorted_anomalies = sorted(
        anomalies,
        key=lambda anomaly: anomaly["record_date"]
    )

    incidents = []
    current_incident = [sorted_anomalies[0]]

    for anomaly in sorted_anomalies[1:]:
        incident_start_date = current_incident[0]["record_date"]
        previous_date = current_incident[-1]["record_date"]
        current_date = anomaly["record_date"]

        if (current_date - incident_start_date).days <= window_days:
            current_incident.append(anomaly)
        else:
            incidents.append(
                create_incident(len(incidents) + 1, current_incident)
            )
            current_incident = [anomaly]

    incidents.append(
        create_incident(len(incidents) + 1, current_incident)
    )

    return incidents