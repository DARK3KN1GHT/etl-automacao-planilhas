"""Tests for local SQLite-backed schedules."""

from datetime import datetime
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest

from etl_planilhas import scheduler


def test_daily_next_run_is_future():
    now = datetime(2026, 12, 9, 10, 0, tzinfo=ZoneInfo("UTC"))
    due = scheduler.next_due("daily", "09:00", 60, now)
    assert due.date().isoformat() == "2026-12-10"
    assert due.hour == 9


def test_interval_next_run():
    now = datetime(2026, 12, 9, 10, 0, tzinfo=ZoneInfo("UTC"))
    assert scheduler.next_due("interval", "09:00", 15, now).minute == 15


@pytest.mark.parametrize("time", ["99:00", "9:99", "missing"])
def test_invalid_time(time):
    with pytest.raises(ValueError):
        scheduler.next_due("daily", time, 60, scheduler.local_now())


def test_create_pause_resume(tmp_path):
    database = tmp_path / "jobs.sqlite3"
    job_id = scheduler.add_schedule("Daily sales", "daily", "09:00", db=database)
    assert scheduler.list_schedules(database)[0]["id"] == job_id
    scheduler.set_enabled(job_id, False, database)
    assert scheduler.list_schedules(database)[0]["enabled"] == 0
    scheduler.set_enabled(job_id, True, database)
    assert scheduler.list_schedules(database)[0]["enabled"] == 1


def test_manual_run_records_result(tmp_path, monkeypatch):
    database = tmp_path / "jobs.sqlite3"
    job_id = scheduler.add_schedule("Daily sales", "daily", "09:00", db=database)
    monkeypatch.setattr(
        scheduler.subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(returncode=0, stdout="OK", stderr=""),
    )
    result = scheduler.run_schedule(job_id, db=database)
    assert result["status"] == "SUCCESS"
    assert scheduler.list_runs(database)[0]["trigger"] == "manual"


def test_nonexistent_schedule(tmp_path):
    with pytest.raises(ValueError, match="not found"):
        scheduler.set_enabled(999, True, tmp_path / "jobs.sqlite3")
