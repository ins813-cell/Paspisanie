from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterable

from .db import get_connection


def export_schedule_csv(output_path: Path, filter_clause: str = "", params: tuple = ()) -> None:
    connection = get_connection()
    cursor = connection.cursor()
    query = _base_schedule_query()
    if filter_clause:
        query += f" WHERE {filter_clause}"
    cursor.execute(query, params)
    rows = cursor.fetchall()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(
            [
                "Дата",
                "Слот",
                "Курс",
                "Группа",
                "Преподаватель",
                "Кабинет",
            ]
        )
        for row in rows:
            writer.writerow(row)
    connection.close()


def export_schedule_pdf(output_path: Path, filter_clause: str = "", params: tuple = ()) -> bool:
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle
    except ImportError:
        return False

    connection = get_connection()
    cursor = connection.cursor()
    query = _base_schedule_query()
    if filter_clause:
        query += f" WHERE {filter_clause}"
    cursor.execute(query, params)
    rows = cursor.fetchall()
    connection.close()

    output_path.parent.mkdir(parents=True, exist_ok=True)
    document = SimpleDocTemplate(str(output_path), pagesize=A4)
    data = [
        [
            "Дата",
            "Слот",
            "Курс",
            "Группа",
            "Преподаватель",
            "Кабинет",
        ]
    ]
    data.extend(rows)
    table = Table(data, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("FONT", (0, 0), (-1, 0), "Helvetica-Bold"),
            ]
        )
    )
    document.build([table])
    return True


def _base_schedule_query() -> str:
    return (
        """
        SELECT
            schedule_entries.date,
            time_slots.label || ' ' || time_slots.start_time || '-' || time_slots.end_time AS slot,
            courses.name,
            groups.name,
            teachers.full_name,
            rooms.name
        FROM schedule_entries
        JOIN time_slots ON time_slots.id = schedule_entries.slot_id
        JOIN courses ON courses.id = schedule_entries.course_id
        JOIN groups ON groups.id = schedule_entries.group_id
        JOIN teachers ON teachers.id = schedule_entries.teacher_id
        JOIN rooms ON rooms.id = schedule_entries.room_id
        """
    )
