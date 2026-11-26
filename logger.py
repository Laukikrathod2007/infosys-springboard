"""
Root Logger Proxy for Artery Segmentation & Stenosis Detection Project
Provides top-level imports and utilities for tracking all development and operational steps.
"""
import sys
from pathlib import Path

# Add project root and backend to sys.path
root_dir = Path(__file__).resolve().parent
backend_dir = root_dir / "backend"
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from backend.app.core.logger import log_development_action  # noqa: E402

if __name__ == "__main__":
    log_development_action(
        milestone="M1_INIT",
        module="LOGGER_CORE",
        action_description="Logger initialized and verified across file sinks.",
        status="SUCCESS"
    )
    print("Logger initialized successfully. Logs written to ./logs/development_activity.log")
