"""BambooHRWorkforceClient interface — the provider seam behind the generic
Workforce Directory. Separate from ``client.BambooHRClient`` so the
Birthday-oriented Employee contract is never touched by workforce changes.
Never writes to BambooHR."""

from abc import ABC, abstractmethod

from app.integrations.bamboohr.workforce_schemas import BambooHRWorkforceRecord


class BambooHRWorkforceClient(ABC):
    @abstractmethod
    def list_workforce_records(self) -> list[BambooHRWorkforceRecord]:
        """Every employee record, Active and Inactive — no status or
        birthday filtering."""
        ...


    def list_work_patterns(self) -> dict[str, list[tuple[str | None, str | None]]]:
        """Rows of the Work Pattern table per BambooHR id: (work pattern, holiday calendar).
        Raises ``WorkforceSourceFetchError`` when the table cannot be read."""
        raise WorkforceSourceFetchError("Work patterns are not available from this source")


class WorkforceSourceNotConfiguredError(Exception):
    """Raised by the live workforce client when no BambooHR credential is
    configured."""


class WorkforceSourceFetchError(Exception):
    """Raised when a workforce directory fetch fails (network/auth/5xx from
    the provider). Messages carry no employee data."""
