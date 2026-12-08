"""
Clinical & Development Audit Logger Module
Provides structured, HIPAA/GDPR-compliant non-PII logging for:
1. Active engineering and development milestones tracking.
2. Clinical DICOM pipeline processing & AI model inference telemetry.
3. System security and role-based audit trail.
"""

import json
import os
import sys
from pathlib import Path
import logging
from datetime import datetime, timezone

# Setup log directory
LOG_DIR = Path(__file__).resolve().parent.parent.parent.parent / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

DEV_LOG_PATH = LOG_DIR / "development_activity.log"
AUDIT_LOG_PATH = LOG_DIR / "clinical_audit.log"
SYSTEM_LOG_PATH = LOG_DIR / "system.log"

# Define Custom Formatter
FORMAT_STR = "%(asctime)s | %(levelname)-8s | [%(name)s:%(funcName)s:%(lineno)d] - %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

class ClinicalAuditFilter(logging.Filter):
    """Ensures no raw Patient Health Information (PHI) accidentally leaks into logs."""
    FORBIDDEN_KEYS = ["patient_name", "ssn", "date_of_birth", "mrn", "patient_address"]

    def filter(self, record: logging.LogRecord) -> bool:
        msg = record.getMessage().lower()
        for key in self.FORBIDDEN_KEYS:
            if f"{key}=" in msg or f'"{key}"' in msg:
                record.msg = f"[REDACTED POTENTIAL PHI] Message contained sensitive key: {key}"
                break
        return True

class JsonFormatter(logging.Formatter):
    """One JSON object per line, for log collectors (Grafana Loki, CloudWatch, etc.)."""

    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "ts": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        for key in ("request_id", "method", "route", "status", "duration_ms"):
            if hasattr(record, key):
                entry[key] = getattr(record, key)
        if record.exc_info:
            entry["exc"] = self.formatException(record.exc_info)
        return json.dumps(entry, ensure_ascii=False)


def setup_logger(name: str = "artery_stenosis_platform") -> logging.Logger:
    """Configures multi-sink logger for development and clinical operations."""
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)

    if not logger.handlers:
        # 1. Console Stream Handler (Development tracking)
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_formatter = logging.Formatter(FORMAT_STR, datefmt=DATE_FORMAT)
        # Read from the environment directly: importing settings here would create an import cycle.
        json_console = os.environ.get("LOG_FORMAT", "text").lower() == "json"
        console_handler.setFormatter(JsonFormatter() if json_console else console_formatter)
        console_handler.addFilter(ClinicalAuditFilter())
        logger.addHandler(console_handler)

        # 2. Development Activity File Handler (All debug/info updates)
        dev_file_handler = logging.FileHandler(DEV_LOG_PATH, encoding="utf-8")
        dev_file_handler.setLevel(logging.DEBUG)
        dev_file_handler.setFormatter(console_formatter)
        logger.addHandler(dev_file_handler)

        # 3. Clinical Audit & Security File Handler
        audit_file_handler = logging.FileHandler(AUDIT_LOG_PATH, encoding="utf-8")
        audit_file_handler.setLevel(logging.INFO)
        audit_file_handler.setFormatter(console_formatter)
        audit_file_handler.addFilter(ClinicalAuditFilter())
        logger.addHandler(audit_file_handler)

    return logger

# Singleton instances
logger = setup_logger("artery_stenosis_platform")

def log_development_action(milestone: str, module: str, action_description: str, status: str = "IN_PROGRESS") -> None:
    """Explicitly logs development actions to track build progress across milestones."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = f"[DEV_MILESTONE: {milestone}] [MODULE: {module}] [STATUS: {status}] - {action_description}"
    logger.info(entry)

    # Also append to markdown log for quick visual human review
    md_log_path = Path(__file__).resolve().parent.parent.parent.parent / "DEVELOPMENT_LOG.md"
    if md_log_path.exists():
        try:
            with open(md_log_path, "a", encoding="utf-8") as f:
                f.write(f"\n- **{timestamp}** | `{milestone}` | `{module}` | **{status}**: {action_description}")
        except Exception:
            pass

def log_clinical_audit(user_id: str, role: str, action: str, case_id: str, details: str = "") -> None:
    """Logs clinician and researcher actions to the log file and the audit_logs table."""
    audit_entry = f"[AUDIT_EVENT] User='{user_id}' Role='{role}' Action='{action}' CaseID='{case_id}' Details='{details}'"
    logger.info(audit_entry)
    try:
        # Imported lazily: the models module imports the database layer, which imports settings.
        from backend.app.core.database import SessionLocal
        from backend.app.models.database_models import AuditLog

        with SessionLocal() as session:
            session.add(AuditLog(
                user_id=str(user_id), user_role=str(role), action=str(action),
                case_id=str(case_id), details=details[:2000],
            ))
            session.commit()
    except Exception as exc:  # audit persistence must never break the request path
        logger.error(f"Audit log persistence failed: {exc}")
