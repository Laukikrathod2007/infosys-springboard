"""
CardioVasc AI: 100% Local Platform Launcher
Runs the complete platform locally on 127.0.0.1:8000 with zero external dependencies.
"""

import sys
import webbrowser
import threading
import time

def check_environment():
    print("=" * 70)
    print("🫀 CardioVasc AI | Artery Segmentation & CAD-RADS Decision Support")
    print("=" * 70)
    print(f"[*] Python Runtime: {sys.version.split()[0]} on {sys.platform}")

    # 1. Initialize local SQLite schemas and seed demo users
    try:
        from backend.app.core.database import engine, Base, auth_engine, AuthBase, ensure_schema
        from backend.app.api.v1.auth import seed_default_users

        ensure_schema(engine, Base)
        ensure_schema(auth_engine, AuthBase)
        seed_default_users()
        print("[+] Local SQLite Databases Verified (artery_platform.db & auth_users.db)")
    except Exception as e:
        print(f"[!] Warning during DB verification: {e}")

    # 2. Print Local Credentials
    print("\n[✓] Standard Demo Accounts Pre-Configured (100% Offline):")
    print("    • Lead Radiologist : dr.laukik@cardio.ai   | Password: Password123!")
    print("    • Medical Researcher: researcher@cardio.ai  | Password: Password123!")
    print("    • Data Scientist    : ai.scientist@cardio.ai | Password: Password123!")
    print("\n[+] Serving Local Endpoints:")
    print("    • Clinician Dashboard : http://127.0.0.1:8000/")
    print("    • Interactive Swagger : http://127.0.0.1:8000/api/v1/docs")
    print("=" * 70)

def open_browser():
    time.sleep(1.5)
    try:
        webbrowser.open("http://127.0.0.1:8000/")
    except Exception:
        pass

def main():
    check_environment()

    # Open local browser in background thread
    threading.Thread(target=open_browser, daemon=True).start()

    import uvicorn
    uvicorn.run("backend.app.main:app", host="127.0.0.1", port=8000, reload=False)

if __name__ == "__main__":
    main()
