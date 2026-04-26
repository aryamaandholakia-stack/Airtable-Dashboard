"""Environment configuration. Loaded once at process start."""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    airtable_token: str = ""
    airtable_base_id: str = "appc1pfs1g0tWXnTV"
    deals_table_id: str = "tblAzn92SlqoWonpS"

    google_oauth_client_id: str = ""
    google_oauth_client_secret: str = ""
    google_sheets_service_account_json: str = ""
    google_sheet_id: str = "1xskEOC33BeqRNb_dh0ZIehMNyFZ9dIzEzqS5K-jUPOM"
    google_sheet_tab_name: str = "Copy of Deal Sourcing Quarterly Report Data Sheet"

    session_secret: str = "dev-secret-change-me"
    redis_url: str = ""

    writer_emails: str = ""
    allowed_domain: str = "becocapital.com"

    frontend_origin: str = "http://localhost:5173"

    airtable_cache_ttl: int = 300

    dubai_tz: str = "Asia/Dubai"

    @property
    def writer_email_set(self) -> set[str]:
        return {e.strip().lower() for e in self.writer_emails.split(",") if e.strip()}


@lru_cache
def get_settings() -> Settings:
    return Settings()
