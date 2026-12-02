"""Mock time off for local development and tests. Never touches the network."""

from __future__ import annotations

from datetime import UTC, datetime
from itertools import count

from app.integrations.bamboohr.timeoff_client import (
    Balance,
    BambooHRTimeOffClient,
    LeaveType,
    TimeOffRejected,
    TimeOffRequest,
)

_ids = count(9000)


class MockBambooHRTimeOffClient(BambooHRTimeOffClient):
    requests: list[TimeOffRequest] = []

    def leave_types(self):
        hours = {d: 8.0 for d in ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday")} | {"Saturday": 0.0, "Sunday": 0.0}
        return [LeaveType("77", "Leave", "hours"), LeaveType("78", "TOIL", "hours"),
                LeaveType("79", "Paternity", "days")], hours

    def balances(self, employee_id, as_of):
        return [Balance("77", "Leave", "hours", 102.67, "accruing"), Balance("78", "TOIL", "hours", 0.0, "accruing"),
                Balance("79", "Paternity", "days", 0.0, "discretionary")]

    def list_requests(self, start, end, employee_id=None):
        return [r for r in self.requests if r.end >= start and r.start <= end
                and (employee_id is None or r.employee_id == employee_id)]

    def create_request(self, employee_id, category_id, start, end, daily, note):
        if category_id not in {"77", "78", "79"}:
            raise TimeOffRejected(404, "HTTP_404")
        created = TimeOffRequest(str(next(_ids)), employee_id, category_id, start, end, "REQUESTED",
                                 sum(a for _, a in daily), "HOURS", tuple(daily), datetime.now(UTC))
        self.requests.append(created)
        return created
