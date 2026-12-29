"""Entry point for Streamlit Community Cloud, which runs one process per app.

Locally, api.py and app.py run in two terminals. Here the API runs in a background thread
of the Streamlit process, and app.py talks to it on 127.0.0.1 exactly as it does locally.
On the first start with an empty database, the catalogue and the demo data are loaded.

Settings come from the app's Secrets (see the list in REQUIRED).
"""

import os
import runpy
import sys
import threading
import time
from pathlib import Path

import requests
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
HEALTH = "http://127.0.0.1:8000/health"
REQUIRED = ("OPENROUTER_API_KEY", "REDIS_URL", "DATABASE_URL")


def load_secrets() -> None:
    """Copy top-level secrets into the environment, where elfdesk/config.py reads its settings."""
    try:
        secrets = dict(st.secrets)
    except FileNotFoundError:  # No secrets saved: use the environment or .env.
        return
    for name, value in secrets.items():
        if isinstance(value, (str, int, float)):
            os.environ[name] = str(value)


def api_is_up() -> bool:
    try:
        return requests.get(HEALTH, timeout=2).ok
    except requests.RequestException:
        return False


def seed_if_empty() -> None:
    """Load the demo data once. The orders are written last, so they mark a finished load."""
    from elfdesk.db import pool

    with pool.connection() as conn:
        if conn.execute("SELECT to_regclass('public.orders') AS t").fetchone()["t"] and conn.execute(
            "SELECT 1 FROM orders WHERE user_id = 'customer_001'"
        ).fetchone():
            return
    runpy.run_module("scripts.seed_memories", run_name="__main__")
    runpy.run_module("scripts.seed", run_name="__main__")


@st.cache_resource(show_spinner=False)
def start_api() -> None:
    """Start the API once per process, however many people open the app."""
    if api_is_up():  # Still running from before a code reload.
        return
    seed_if_empty()

    import uvicorn

    from api import app

    threading.Thread(
        target=uvicorn.run, args=(app,), kwargs={"host": "127.0.0.1", "port": 8000}, daemon=True
    ).start()
    for _ in range(60):
        if api_is_up():
            return
        time.sleep(0.5)
    raise RuntimeError("The API did not start. Check the app logs.")


load_secrets()
missing = [name for name in REQUIRED if not os.getenv(name)]
if missing and not (ROOT / ".env").exists():
    st.error("Add these in the app's Settings, under Secrets: " + ", ".join(missing))
    st.stop()

start_api()

from elfdesk.db import pool  # noqa: E402  (needs the secrets loaded above)

pool.check()  # A free database sleeps when idle: replace any connection it has dropped.
runpy.run_path(str(ROOT / "app.py"), run_name="__main__")
