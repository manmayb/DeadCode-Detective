"""Fixture: mixed Python + React project with intentional dead code."""

import os
from pathlib import Path

from app.api import router
from app.services import UsedService, used_fn

from fastapi import FastAPI

app = FastAPI()
app.include_router(router)

ROOT = Path(__file__).resolve().parent.parent
API_KEY = os.getenv("API_KEY")
DB_HOST = os.environ["DB_HOST"]


def load_active_users_sql() -> str:
    return (ROOT / "queries" / "active_users.sql").read_text(encoding="utf-8")


def load_settings() -> str:
    return (ROOT / "config" / "settings.yaml").read_text(encoding="utf-8")


def main():
    used_fn()
    load_active_users_sql()
    load_settings()
    return UsedService()
