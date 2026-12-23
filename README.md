# InfraMate – AI-Powered Infrastructure Operations Assistant

**Detect. Investigate. Approve. Resolve.**

InfraMate is an AI-powered infrastructure operations assistant for monitoring, incident investigation, and controlled remediation.

## Features
- Infrastructure monitoring with Prometheus and Grafana
- FastAPI incident management
- AI investigation using Ollama
- Runbook knowledge retrieval using ChromaDB
- Evidence collection and incident analysis
- Human-approved Ansible remediation
- PDF incident reports
- Incident analytics and MTTR tracking
- Streamlit dashboard and notifications

## Technology Stack
- Python and FastAPI
- Streamlit
- Ollama – Llama 3.2 1B
- ChromaDB and SQLite
- Prometheus and Grafana
- Node Exporter and Blackbox Exporter
- Alertmanager
- Ansible and Docker Compose

## Run the Project
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
docker compose up -d
uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

In another terminal, start the dashboard:
```bash
streamlit run frontend/app.py
```

## Application URLs
- Dashboard: http://localhost:8501
- API: http://localhost:8000
- API documentation: http://localhost:8000/docs
- Grafana: http://localhost:3002
- Prometheus: http://localhost:9092
- Alertmanager: http://localhost:9093

## Safety
- Human approval is required before remediation.
- Only allowlisted playbooks are supported.
- AI does not automatically execute remediation.

## Project Benefits
- Reduces repetitive investigation work.
- Centralizes incident management.
- Improves operational visibility.
- Tracks incident resolution performance.
- Maintains human control over remediation.

## GitHub
https://github.com/Sarabojan05/inframate-aiops
