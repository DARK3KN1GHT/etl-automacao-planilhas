"""SQLite-backed local automation schedules for SheetFlow."""

import argparse
import sqlite3
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / "data/runtime/schedules.sqlite3"
CONFIG = ROOT / "config/pipeline.json"


def local_now() -> datetime:
    return datetime.now().astimezone()


def next_due(frequency: str, minute: str, interval: int, now: datetime) -> datetime:
    if frequency == "interval":
        if not 1 <= interval <= 10080:
            raise ValueError("Interval must be 1 to 10080 minutes.")
        return now + timedelta(minutes=interval)
    if frequency != "daily":
        raise ValueError("Frequency must be daily or interval.")
    try:
        hour, minute_part = minute.split(":")
        hour, minute_part = int(hour), int(minute_part)
        if not (0 <= hour <= 23 and 0 <= minute_part <= 59):
            raise ValueError
    except (ValueError, AttributeError) as exc:
        raise ValueError("Daily time must be HH:MM.") from exc
    target = now.replace(hour=hour, minute=minute_part, second=0, microsecond=0)
    if target <= now:
        target += timedelta(days=1)
    return target


def connect(db: Path = DB) -> sqlite3.Connection:
    db = Path(db)
    db.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db, timeout=20)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA busy_timeout=20000")
    connection.execute("""CREATE TABLE IF NOT EXISTS schedules (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        frequency TEXT NOT NULL CHECK (frequency IN ('daily', 'interval')),
        daily_time TEXT NOT NULL,
        interval_minutes INTEGER NOT NULL,
        enabled INTEGER NOT NULL DEFAULT 1,
        next_run TEXT NOT NULL,
        created_at TEXT NOT NULL
    )""")
    connection.execute("""CREATE TABLE IF NOT EXISTS schedule_runs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        schedule_id INTEGER NOT NULL,
        started_at TEXT NOT NULL,
        finished_at TEXT,
        trigger TEXT NOT NULL,
        status TEXT NOT NULL,
        details TEXT NOT NULL DEFAULT '',
        FOREIGN KEY(schedule_id) REFERENCES schedules(id)
    )""")
    connection.commit()
    return connection


def add_schedule(
    name: str,
    frequency: str,
    daily_time: str = "09:00",
    interval_minutes: int = 60,
    db: Path = DB,
) -> int:
    name = name.strip()
    if not (1 <= len(name) <= 70):
        raise ValueError("Name must contain 1 to 70 characters.")
    now = local_now()
    due = next_due(frequency, daily_time, interval_minutes, now)
    with connect(db) as conn:
        cursor = conn.execute(
            """INSERT INTO schedules
            (name, frequency, daily_time, interval_minutes, enabled, next_run, created_at)
            VALUES (?, ?, ?, ?, 1, ?, ?)""",
            (
                name,
                frequency,
                daily_time,
                interval_minutes,
                due.isoformat(),
                now.isoformat(),
            ),
        )
        return int(cursor.lastrowid)


def list_schedules(db: Path = DB) -> list[dict]:
    with connect(db) as conn:
        return [
            dict(x) for x in conn.execute("SELECT * FROM schedules ORDER BY id DESC")
        ]


def list_runs(db: Path = DB, limit: int = 30) -> list[dict]:
    with connect(db) as conn:
        return [
            dict(x)
            for x in conn.execute(
                """SELECT r.id, s.name, r.started_at,
            r.finished_at, r.trigger, r.status, r.details
            FROM schedule_runs r JOIN schedules s ON s.id = r.schedule_id
            ORDER BY r.id DESC LIMIT ?""",
                (limit,),
            )
        ]


def set_enabled(schedule_id: int, enabled: bool, db: Path = DB) -> None:
    with connect(db) as conn:
        job = conn.execute(
            "SELECT * FROM schedules WHERE id=?", (schedule_id,)
        ).fetchone()
        if job is None:
            raise ValueError("Schedule not found.")
        future = next_due(
            job["frequency"], job["daily_time"], job["interval_minutes"], local_now()
        )
        conn.execute(
            "UPDATE schedules SET enabled=?, next_run=? WHERE id=?",
            (int(enabled), future.isoformat(), schedule_id),
        )


def run_schedule(schedule_id: int, trigger: str = "manual", db: Path = DB) -> dict:
    if trigger not in {"manual", "scheduled"}:
        raise ValueError("Invalid trigger.")
    with connect(db) as conn:
        conn.execute("BEGIN IMMEDIATE")
        job = conn.execute(
            "SELECT * FROM schedules WHERE id=?", (schedule_id,)
        ).fetchone()
        if job is None:
            raise ValueError("Schedule not found.")
        running = conn.execute(
            """SELECT 1 FROM schedule_runs
            WHERE schedule_id=? AND status='RUNNING' LIMIT 1""",
            (schedule_id,),
        ).fetchone()
        if running:
            raise RuntimeError("This schedule is already running.")
        if trigger == "scheduled":
            if (
                not job["enabled"]
                or datetime.fromisoformat(job["next_run"]) > local_now()
            ):
                raise RuntimeError("Schedule is not due or is paused.")
            due = next_due(
                job["frequency"],
                job["daily_time"],
                job["interval_minutes"],
                local_now(),
            )
            conn.execute(
                "UPDATE schedules SET next_run=? WHERE id=?",
                (due.isoformat(), schedule_id),
            )
        cursor = conn.execute(
            """INSERT INTO schedule_runs
            (schedule_id, started_at, trigger, status) VALUES (?, ?, ?, 'RUNNING')""",
            (schedule_id, local_now().isoformat(), trigger),
        )
        run_id = int(cursor.lastrowid)

    try:
        proc = subprocess.run(
            [sys.executable, "-m", "etl_planilhas.cli", "--config", str(CONFIG)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=600,
            check=False,
        )
        status = "SUCCESS" if proc.returncode == 0 else "FAILED"
        details = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()[-3000:]
    except Exception as exc:
        status = "FAILED"
        details = f"{type(exc).__name__}: {exc}"[-3000:]

    with connect(db) as conn:
        conn.execute(
            """UPDATE schedule_runs SET status=?, details=?, finished_at=?
            WHERE id=?""",
            (status, details, local_now().isoformat(), run_id),
        )
    return {"run_id": run_id, "status": status, "details": details}


def run_due(db: Path = DB) -> int:
    now = local_now().isoformat()
    with connect(db) as conn:
        ids = [
            x[0]
            for x in conn.execute(
                """SELECT id FROM schedules
            WHERE enabled=1 AND next_run <= ? ORDER BY next_run""",
                (now,),
            )
        ]
    count = 0
    for schedule_id in ids:
        try:
            run_schedule(schedule_id, "scheduled", db)
            count += 1
        except RuntimeError:
            continue
    return count


def main() -> None:
    parser = argparse.ArgumentParser(description="SheetFlow local scheduler")
    parser.add_argument("command", choices=["serve", "once", "list"])
    args = parser.parse_args()
    if args.command == "list":
        for item in list_schedules():
            print(item)
    elif args.command == "once":
        print(f"Scheduled jobs executed: {run_due()}")
    else:
        print("SheetFlow scheduler is running. Press Ctrl+C to stop.", flush=True)
        try:
            while True:
                run_due()
                time.sleep(5)
        except KeyboardInterrupt:
            print("Scheduler stopped.")


if __name__ == "__main__":
    main()
