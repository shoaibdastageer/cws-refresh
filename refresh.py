import csv
import json
import os
from datetime import datetime, timezone, timedelta
from pathlib import Path
import pandas as pd
import requests
from dotenv import load_dotenv

load_dotenv()

IST = timezone(timedelta(hours=5, minutes=30))

# Non-negotiable Rule 1: Strict allow-list for Razorpay / Flodesk ingestion.
# Any donor name, email, phone, or payment_id is dropped in RAM and never saved.
RAZORPAY_ALLOWED_FIELDS = {"created_at", "amount_inr", "status", "campaign_tag", "programme"}


def now_ist_iso() -> str:
    return datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S IST")


def sanitize_razorpay_rows(raw_rows: list[dict]) -> dict:
    """In-memory PII firewall: strips all non-allow-listed fields and aggregates totals."""
    safe_rows = []
    for row in raw_rows:
        filtered = {k: row[k] for k in RAZORPAY_ALLOWED_FIELDS if k in row}
        if filtered.get("status") == "captured":
            safe_rows.append(filtered)

    total_inr = sum(float(r.get("amount_inr", 0)) for r in safe_rows)
    return {
        "captured_donations_count": len(safe_rows),
        "total_donations_inr": round(total_inr, 2),
        "pii_fields_discarded": True,
    }


def fetch_simulated_test_route(run_ts: str) -> list[dict]:
    """
    Approved offline test route for Week-1 verification.
    All values are explicitly labeled as SIMULATED PLACEHOLDERS—not verified CWS data.
    """
    # Simulated raw Razorpay rows containing PII to prove in-memory stripping
    raw_razorpay_sample = [
        {
            "payment_id": "pay_TEST_DO_NOT_STORE_01",
            "donor_name": "Test Donor A",
            "donor_email": "donor.a@example.org",
            "donor_phone": "+919000000001",
            "amount_inr": 2500,
            "status": "captured",
            "campaign_tag": "wild_seve_monsoon_test",
            "programme": "Wild Seve",
            "created_at": "2026-12-14",
        },
        {
            "payment_id": "pay_TEST_DO_NOT_STORE_02",
            "donor_name": "Test Donor B",
            "donor_email": "donor.b@example.org",
            "donor_phone": "+919000000002",
            "amount_inr": 5000,
            "status": "captured",
            "campaign_tag": "wild_shaale_annual_test",
            "programme": "Wild Shaale",
            "created_at": "2026-12-14",
        },
    ]
    clean_donations = sanitize_razorpay_rows(raw_razorpay_sample)

    return [
        {
            "platform": "Google Analytics (GA4)",
            "ingestion_type": "AUTO_API_SIMULATED",
            "is_simulated_placeholder": True,
            "data_label": "SIMULATED TEST ROUTE — NOT LIVE CWS DATA",
            "refreshed_at": run_ts,
            "metrics": {"active_users_7d": 1420, "campaign_sessions_7d": 390},
        },
        {
            "platform": "YouTube",
            "ingestion_type": "AUTO_API_SIMULATED",
            "is_simulated_placeholder": True,
            "data_label": "SIMULATED TEST ROUTE — NOT LIVE CWS DATA",
            "refreshed_at": run_ts,
            "metrics": {"views_7d": 3180, "subscribers_gained_7d": 44},
        },
        {
            "platform": "Razorpay (Aggregated)",
            "ingestion_type": "MANUAL_CSV_SIMULATED",
            "is_simulated_placeholder": True,
            "data_label": "SIMULATED TEST ROUTE — NOT LIVE CWS DATA",
            "refreshed_at": run_ts,
            "metrics": clean_donations,
        },
    ]


def fetch_live_youtube(run_ts: str) -> dict:
    """Example live read-only API route (active only when REFRESH_MODE=LIVE_API)."""
    api_key = os.getenv("YOUTUBE_API_KEY", "").strip()
    channel_id = os.getenv("YOUTUBE_CHANNEL_ID", "").strip()
    if not api_key or not channel_id:
        raise ValueError("Missing YOUTUBE_API_KEY or YOUTUBE_CHANNEL_ID in environment.")

    url = "https://www.googleapis.com/youtube/v3/channels"
    params = {"part": "statistics", "id": channel_id, "key": api_key}
    resp = requests.get(url, params=params, timeout=15)
    resp.raise_for_status()
    items = resp.json().get("items", [])
    if not items:
        raise ValueError("No YouTube channel statistics returned for configured channel ID.")

    stats = items[0]["statistics"]
    return {
        "platform": "YouTube",
        "ingestion_type": "AUTO_API_LIVE",
        "is_simulated_placeholder": False,
        "data_label": "LIVE PLATFORM API",
        "refreshed_at": run_ts,
        "metrics": {
            "total_views": int(stats.get("viewCount", 0)),
            "subscriber_count": int(stats.get("subscriberCount", 0)),
            "video_count": int(stats.get("videoCount", 0)),
        },
    }


def append_audit_log(log_path: Path, run_ts: str, mode: str, status: str, summary: str) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    file_exists = log_path.exists()
    with log_path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["refreshed_at_ist", "refresh_mode", "status", "plain_english_summary"])
        writer.writerow([run_ts, mode, status, summary])


def run_refresh() -> dict:
    run_ts = now_ist_iso()
    mode = os.getenv("REFRESH_MODE", "SIMULATED_TEST_ROUTE").strip().upper()
    out_json = Path(os.getenv("OUTPUT_JSON_PATH", "data/latest_metrics.json"))
    audit_csv = Path(os.getenv("AUDIT_LOG_CSV_PATH", "data/sync_audit_log.csv"))

    try:
        if mode == "SIMULATED_TEST_ROUTE":
            records = fetch_simulated_test_route(run_ts)
            banner = "SIMULATED TEST DATA — Do not present as live CWS figures."
        elif mode == "LIVE_API":
            records = [fetch_live_youtube(run_ts)]
            banner = "LIVE API DATA — Verified platform pull."
        else:
            raise ValueError(f"Unsupported REFRESH_MODE: {mode}")

        payload = {
            "project": "Centre for Wildlife Studies (CWS) — Communications Analytics",
            "refresh_mode": mode,
            "banner_warning": banner,
            "last_refreshed_ist": run_ts,
            "record_count": len(records),
            "channels": records,
        }

        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(payload, indent=2), encoding="utf-8")

        summary = f"Updated {len(records)} channel records in {out_json} ({banner})"
        append_audit_log(audit_csv, run_ts, mode, "SUCCESS", summary)
        print(f"[OK] {run_ts} | {summary}")
        return payload

    except Exception as exc:
        err_msg = f"Refresh failed: {exc}"
        append_audit_log(audit_csv, run_ts, mode, "ERROR", err_msg)
        print(f"[ERROR] {run_ts} | {err_msg}")
        raise


if __name__ == "__main__":
    run_refresh()