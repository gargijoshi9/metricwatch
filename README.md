# MetricWatch

**CSV-powered business anomaly detection and incident analysis.**

MetricWatch analyzes business metrics from uploaded CSV files, identifies unusual patterns, groups related anomalies into incidents, and uses Google Gemini to generate explanations and actionable recommendations.

## Screenshots

### Application Overview
![MetricWatch Overview](screenshots/overview.png)

### CSV Upload
![CSV Upload](screenshots/upload.png)

### AI-Generated Incident Reports
![Incident Reports](screenshots/incident-reports.png)

### Results Dashboard
![Results Dashboard](screenshots/dashboard.png)

### CSV Anomaly Inspector
![CSV Inspector](screenshots/csv-inspector.png)

## Problem Statement

Business datasets often contain unusual changes in important metrics such as revenue, orders, website visits, and advertising expenditure.

Identifying these changes manually can be time-consuming. Furthermore, detecting an anomaly does not automatically explain its potential business significance.

MetricWatch aims to simplify this process by combining statistical anomaly detection, incident grouping, contextual analysis, and AI-generated explanations.

## Features

- **CSV Upload:** Upload business datasets for automated analysis.
- **Data Processing:** Load, profile, clean, and normalize uploaded data.
- **Anomaly Detection:** Identify unusual metric values using statistical and sustained-deviation detection methods.
- **Incident Grouping:** Group related anomalies into incidents based on their occurrence dates.
- **Cross-Metric Context:** Examine related metric behaviour to provide additional context.
- **AI-Powered Explanations:** Generate incident summaries, key findings, possible explanations, and recommendations using Google Gemini.
- **Results Dashboard:** View detected anomalies, incidents, and generated reports.
- **CSV Inspector:** Inspect uploaded data and identify anomalous cells.

## How It Works

1. **Upload:** The user uploads a CSV dataset.
2. **Ingestion:** The backend loads and profiles the dataset.
3. **Preprocessing:** Data is cleaned, normalized, and mapped to relevant metrics.
4. **Detection:** Statistical methods identify unusual values and sustained deviations.
5. **Incident Grouping:** Related anomalies are grouped into incidents.
6. **Context Building:** Metric relationships and anomaly details are assembled.
7. **AI Analysis:** Gemini generates explanations and recommendations using the supplied analysis results.
8. **Persistence:** Datasets, anomalies, incidents, and reports are stored in PostgreSQL.
9. **Visualization:** The frontend displays the analysis results and incident reports.

## Architecture

```text
                 React + Vite Frontend
                          |
                          v
                    FastAPI Backend
                          |
              +-----------+-----------+
              |           |           |
              v           v           v
          Ingestion   Detection   Intelligence
              |           |           |
              +-----------+-----------+
                          |
                          v
                   Incident Grouping
                          |
                          v
                    Context Builder
                          |
                          v
                    Google Gemini
                          |
                          v
                  Incident Reports
                          |
                          v
                   Neon PostgreSQL
                          |
                          v
                    Results Dashboard
```

**Important design decision:** Anomalies are detected through statistical methods. Gemini is used to explain the findings, not to decide whether an anomaly exists. AI-generated explanations are presented as possible explanations, not verified causes.

## Tech Stack

| Component | Technology |
|---|---|
| Frontend | React 19, Vite |
| Styling | Tailwind CSS 4 |
| Icons | Lucide React |
| Backend | Python, FastAPI |
| Data Processing | Pandas |
| Database | Neon PostgreSQL |
| ORM | SQLAlchemy |
| Migrations | Alembic |
| AI Integration | Google Gemini API |
| Testing | Pytest |

## Project Structure

```text
MetricWatch/
|
├── backend/
│   ├── alembic/
│   ├── analysis/
│   ├── api/
│   ├── data/
│   ├── database/
│   ├── delivery/
│   ├── detection/
│   ├── ingestion/
│   ├── intelligence/
│   ├── tests/
│   ├── main.py
│   └── requirements.txt
|
├── frontend/
│   ├── src/
│   ├── package.json
│   └── ...
|
├── screenshots/
├── .env.example
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.10+
- Node.js and npm
- PostgreSQL database (Neon PostgreSQL supported)
- Google Gemini API key

### 1. Clone the Repository

```bash
git clone https://github.com/gargijoshi9/metricwatch.git
cd metricwatch
```

### 2. Configure Environment Variables

Create a `.env` file in the project root using `.env.example` as a template.

```env
GEMINI_API_KEY=your_gemini_api_key
DATABASE_URL=your_neon_database_url
CORS_ORIGINS=http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173,http://127.0.0.1:3000
```

Replace the placeholder values with your own credentials.

**Never commit your actual `.env` file or API keys.**

### 3. Set Up the Backend

Open a terminal in the project root:

```powershell
cd backend

python -m venv .venv

.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

Apply database migrations:

```powershell
alembic upgrade head
```

Start the FastAPI server:

```powershell
python -m uvicorn main:app --reload
```

Backend runs at:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/docs`

Health check:

`http://127.0.0.1:8000/health`

### 4. Set Up the Frontend

Open another terminal in the project root:

```powershell
npm --prefix frontend install

npm --prefix frontend run dev
```

Frontend runs at:

`http://localhost:5173`

### 5. Run Tests

From the backend directory with the virtual environment activated:

```powershell
pytest
```

## AI Analysis

MetricWatch integrates the Google Gemini API to generate structured incident reports containing:

- Incident title
- Executive summary
- Key findings
- Possible explanations
- Recommendations

The AI receives contextual information produced by the analysis pipeline. Statistical detection remains independent of the language model.

## Current Scope and Limitations

- Analysis is initiated through CSV uploads; continuous background monitoring is not currently implemented.
- Email alert delivery is not currently implemented.
- Gemini explanations are hypotheses and should not be treated as confirmed root causes.
- Dashboard state is not automatically restored after a browser refresh.
- Uploaded datasets must follow the supported CSV format and size constraints.

## Future Improvements

- Historical analysis and dashboard restoration.
- Continuous monitoring of connected data sources.
- Configurable anomaly detection thresholds.
- Automated notification and alert delivery.
- More advanced cross-metric correlation analysis.

## Contributors

**Gargi Joshi** - https://github.com/gargijoshi9

**Siddhesh Akolkhedkar** - https://github.com/siddheshakolkhedkar
