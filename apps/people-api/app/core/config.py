from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    database_url: str = "sqlite:///./people.db"

    # BambooHR is the ONLY external provider this service owns (Architecture
    # Completion Plan §3). Never write to BambooHR.
    integrations_mode: str = "mock"
    bamboohr_api_key: str = ""
    bamboohr_subdomain: str = ""
    bamboohr_base_url_template: str = "https://api.bamboohr.com/api/gateway.php/{subdomain}/v1"
    # BambooHR is LIVE PRODUCTION from every environment. Creating an employee's own time-off
    # request is the only write this service can make, and only when BOTH are set: the switch,
    # and the BambooHR ids explicitly approved for a controlled test (comma-separated).
    bamboohr_leave_writes_enabled: bool = False
    bamboohr_leave_write_employee_ids: str = ""
    # Owner-approved general availability (HR confirmed): with the switch on, every employee may
    # create their OWN time-off request. Off by default; the allowlist still works when this is off.
    bamboohr_leave_write_all_employees: bool = False

    def leave_write_allowed(self, bamboohr_id: str) -> bool:
        if not self.bamboohr_leave_writes_enabled:
            return False
        return self.bamboohr_leave_write_all_employees or bamboohr_id in self.leave_write_allowlist

    @property
    def leave_write_allowlist(self) -> frozenset[str]:
        return frozenset(x.strip() for x in self.bamboohr_leave_write_employee_ids.split(",") if x.strip())

    api_cors_origins: str = (
        "http://localhost:3000,http://localhost:3001,http://localhost:3002,"
        "http://127.0.0.1:3000,http://127.0.0.1:3001,http://127.0.0.1:3002"
    )

    platform_jwt_secret: str = "dev-only-insecure-secret-change-me"
    jwt_algorithm: str = "HS256"

    platform_api_url: str = "http://localhost:8000"
    internal_service_secret: str = "dev-only-internal-secret-change-me"

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.api_cors_origins.split(",") if origin.strip()]

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    return Settings()
