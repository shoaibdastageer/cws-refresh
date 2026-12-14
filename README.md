## Centre for Wildlife Studies (CWS) — Repeatable Data Refresh MVP

A lightweight, repeatable ETL refresh script built for the **Centre for Wildlife Studies (CWS)** Media and Outreach team to consolidate cross-channel communications and fundraising metrics without manual spreadsheet copy-pasting.

### What This Repository Does
- **Repeatable One-Command Refresh (`refresh.py`):** Updates normalized channel metrics into `data/latest_metrics.json` and appends a plain-English status entry to `data/sync_audit_log.csv`.
- **Transparent Data Provenance:** Every record includes its ingestion source (`AUTO_API_SIMULATED` / `MANUAL_CSV_SIMULATED`), refresh timestamp in IST, and an explicit banner/label distinguishing simulated Week-1 test-route outputs from live CWS data.
- **In-Memory PII Firewall:** Strips donor names, email addresses, phone numbers, and payment IDs in RAM before aggregating and saving donation totals.
- **Zero-Secret Configuration:** Keeps all environment settings and future read-only API credentials outside Git via `.env.example`.

### Quick Start (3 Steps to Rerun)
1. `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
2. `cp .env.example .env`
3. `python refresh.py`
