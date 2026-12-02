"""Mock holidays and leave for local development and tests."""

from __future__ import annotations

from datetime import date, timedelta

from app.integrations.bamboohr.calendar_client import BambooHRCalendarClient, ListOption, SourceHoliday, SourceLeave


class MockBambooHRCalendarClient(BambooHRCalendarClient):
    def list_holidays(self, start: date, end: date) -> list[SourceHoliday]:
        day = date.today() + timedelta(days=10)
        return [
            SourceHoliday("h-lk", day, day, ("LK",), "ALL_EMPLOYEES"),
            SourceHoliday("h-qld", day + timedelta(days=1), day + timedelta(days=1), ("AU",), "FILTERED", (9001,)),
            SourceHoliday("h-odd", day + timedelta(days=2), day + timedelta(days=2), ("AU",), "FILTERED", (777,)),
        ]

    def list_list_options(self) -> list[ListOption]:
        return [ListOption(9001, "location", "Location", "Brisbane")]

    def list_approved_leave(self, start: date, end: date) -> list[SourceLeave]:
        day = date.today() + timedelta(days=3)
        return [SourceLeave("lv-1", "wf-202", "DAYS", ((day, 1.0),))]
