from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
import sqlite3

from .db import get_connection


@dataclass
class ScheduleResult:
    scheduled: int
    unplaced: int


def generate_schedule(
    template_id: int,
    period_start: date,
    period_end: date,
) -> ScheduleResult:
    connection = get_connection()
    connection.row_factory = sqlite3.Row
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT id, group_id, course_id, sessions_count, preferred_teacher_id
        FROM study_plan
        ORDER BY group_id, course_id
        """
    )
    plan_rows = cursor.fetchall()

    cursor.execute(
        """
        SELECT id, slot_index
        FROM time_slots
        WHERE template_id = ?
        ORDER BY slot_index
        """,
        (template_id,),
    )
    slots = cursor.fetchall()

    cursor.execute("SELECT id FROM teachers ORDER BY id")
    teachers = [row[0] for row in cursor.fetchall()]

    cursor.execute("SELECT id FROM rooms ORDER BY id")
    rooms = [row[0] for row in cursor.fetchall()]

    if not slots or not teachers or not rooms:
        connection.close()
        return ScheduleResult(scheduled=0, unplaced=len(plan_rows))

    scheduled_count = 0
    unplaced_count = 0

    dates = []
    current = period_start
    while current <= period_end:
        if current.weekday() < 5:
            dates.append(current)
        current += timedelta(days=1)

    for plan in plan_rows:
        remaining = plan["sessions_count"]
        while remaining > 0:
            placed = False
            for day in dates:
                if placed:
                    break
                for slot in slots:
                    if placed:
                        break
                    teacher_id = plan["preferred_teacher_id"] or _find_available_teacher(
                        cursor, teachers, day, slot["id"]
                    )
                    if not teacher_id:
                        continue
                    room_id = _find_available_room(cursor, rooms, day, slot["id"])
                    if not room_id:
                        continue
                    if _has_conflict(cursor, day, slot["id"], plan["group_id"], teacher_id, room_id):
                        continue

                    cursor.execute(
                        """
                        INSERT INTO schedule_entries
                            (date, slot_id, course_id, group_id, teacher_id, room_id)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (
                            day.isoformat(),
                            slot["id"],
                            plan["course_id"],
                            plan["group_id"],
                            teacher_id,
                            room_id,
                        ),
                    )
                    remaining -= 1
                    scheduled_count += 1
                    placed = True
            if not placed:
                reason = "Нет доступных слотов, преподавателей или кабинетов"
                cursor.execute(
                    """
                    INSERT INTO unplaced_entries
                        (group_id, course_id, sessions_remaining, reason, period_start, period_end, template_id)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        plan["group_id"],
                        plan["course_id"],
                        remaining,
                        reason,
                        period_start.isoformat(),
                        period_end.isoformat(),
                        template_id,
                    ),
                )
                unplaced_count += remaining
                remaining = 0

    connection.commit()
    connection.close()
    return ScheduleResult(scheduled=scheduled_count, unplaced=unplaced_count)


def _has_conflict(
    cursor: sqlite3.Cursor,
    day: date,
    slot_id: int,
    group_id: int,
    teacher_id: int,
    room_id: int,
) -> bool:
    cursor.execute(
        """
        SELECT 1
        FROM schedule_entries
        WHERE date = ?
          AND slot_id = ?
          AND (group_id = ? OR teacher_id = ? OR room_id = ?)
        LIMIT 1
        """,
        (day.isoformat(), slot_id, group_id, teacher_id, room_id),
    )
    return cursor.fetchone() is not None


def _find_available_teacher(
    cursor: sqlite3.Cursor, teacher_ids: list[int], day: date, slot_id: int
) -> int | None:
    for teacher_id in teacher_ids:
        cursor.execute(
            """
            SELECT 1 FROM schedule_entries
            WHERE date = ? AND slot_id = ? AND teacher_id = ?
            LIMIT 1
            """,
            (day.isoformat(), slot_id, teacher_id),
        )
        if cursor.fetchone() is None:
            return teacher_id
    return None


def _find_available_room(
    cursor: sqlite3.Cursor, room_ids: list[int], day: date, slot_id: int
) -> int | None:
    for room_id in room_ids:
        cursor.execute(
            """
            SELECT 1 FROM schedule_entries
            WHERE date = ? AND slot_id = ? AND room_id = ?
            LIMIT 1
            """,
            (day.isoformat(), slot_id, room_id),
        )
        if cursor.fetchone() is None:
            return room_id
    return None
