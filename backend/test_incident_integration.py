from ingestion.pipeline import prepare_dataset
from detection.anomaly_detector import (
    detect_anomalies,
    detect_sustained_drops
)
from analysis.incident_grouper import group_incidents
from analysis.context_builder import build_incident_context

# 1. Load and process the dataset
result = prepare_dataset(
    file_path=r"D:\Download\metricwatch_test_data.csv",
    date_column="date",
    metric_columns=[
        "website_visits",
        "orders",
        "revenue",
        "conversion_rate",
        "ad_spend"
    ]
)

df = result["cleaned_df"]

# 2. Get metric columns
metric_columns = [
    "website_visits",
    "orders",
    "revenue",
    "conversion_rate",
    "ad_spend"
]

# 3. Run both detectors
all_anomalies = []

for metric in metric_columns:
    all_anomalies.extend(detect_anomalies(df, metric))
    all_anomalies.extend(detect_sustained_drops(df, metric))

# 4. Remove duplicate metric/date events
combined = {}

for anomaly in all_anomalies:
    key = (anomaly["metric_name"], anomaly["record_date"])

    existing = combined.get(key)

    if existing is None or abs(anomaly["change_percent"] or 0) > abs(existing["change_percent"] or 0):
        combined[key] = anomaly

unique_anomalies = list(combined.values())

# 5. Group incidents
incidents = group_incidents(unique_anomalies, window_days=3)

print("Total anomalies:", len(unique_anomalies))
print("Total incidents:", len(incidents))

print("\n========== GEMINI CONTEXT PREVIEW ==========")

for incident in incidents:
    context = build_incident_context(incident)

    print(f"\nIncident {context['incident_id']}")
    print(context)

for incident in incidents:
    print("\nIncident:", incident["incident_id"])
    print("Period:", incident["start_date"], "to", incident["end_date"])
    print("Metrics:", incident["affected_metrics"])
    print("Anomalies:", incident["anomaly_count"])
    print("Maximum severity:", incident["max_severity"])
    print("Overall direction:", incident["overall_direction"])

from analysis.llm_service import analyze_incident

# Select Incident 5
incident = incidents[4]

# Convert it into LLM-ready context
context = build_incident_context(incident)

# Generate AI analysis
analysis = analyze_incident(context)

print("\n========== GEMINI INCIDENT ANALYSIS ==========")

for key, value in analysis.items():
    print(f"\n{key}:")
    print(value)