cws-refresh-mvp/
├── .env.example          # Template for secrets (never commit real .env)
├── requirements.txt      # Minimal Python dependencies
├── refresh.py            # Repeatable refresh + PII firewall + JSON/CSV saver
├── data/
│   ├── latest_metrics.json   # Overwritten on each run (dashboard reads this)
│   └── sync_audit_log.csv    # Append-only plain-English run log for CWS staff
└── README.md             # 3-step runbook for teammates & CWS non-programmers