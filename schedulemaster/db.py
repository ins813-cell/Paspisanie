from __future__ import annotations

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "schedulemaster.db"


def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database() -> None:
    connection = get_connection()
    cursor = connection.cursor()

    cursor.executescript(
        """
        CREATE TABLE IF NOT EXISTS teachers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            specialization TEXT
        );

        CREATE TABLE IF NOT EXISTS rooms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            capacity INTEGER,
            equipment TEXT
        );

        CREATE TABLE IF NOT EXISTS courses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS groups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS course_groups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_id INTEGER NOT NULL,
            group_id INTEGER NOT NULL,
            FOREIGN KEY(course_id) REFERENCES courses(id) ON DELETE CASCADE,
            FOREIGN KEY(group_id) REFERENCES groups(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS study_plan (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            course_id INTEGER NOT NULL,
            sessions_count INTEGER NOT NULL,
            preferred_teacher_id INTEGER,
            FOREIGN KEY(group_id) REFERENCES groups(id) ON DELETE CASCADE,
            FOREIGN KEY(course_id) REFERENCES courses(id) ON DELETE CASCADE,
            FOREIGN KEY(preferred_teacher_id) REFERENCES teachers(id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS day_templates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS time_slots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            template_id INTEGER NOT NULL,
            slot_index INTEGER NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            label TEXT,
            FOREIGN KEY(template_id) REFERENCES day_templates(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS schedule_entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            slot_id INTEGER NOT NULL,
            course_id INTEGER NOT NULL,
            group_id INTEGER NOT NULL,
            teacher_id INTEGER NOT NULL,
            room_id INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'planned',
            FOREIGN KEY(slot_id) REFERENCES time_slots(id) ON DELETE CASCADE,
            FOREIGN KEY(course_id) REFERENCES courses(id) ON DELETE CASCADE,
            FOREIGN KEY(group_id) REFERENCES groups(id) ON DELETE CASCADE,
            FOREIGN KEY(teacher_id) REFERENCES teachers(id) ON DELETE CASCADE,
            FOREIGN KEY(room_id) REFERENCES rooms(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS unplaced_entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            course_id INTEGER NOT NULL,
            sessions_remaining INTEGER NOT NULL,
            reason TEXT NOT NULL,
            period_start TEXT NOT NULL,
            period_end TEXT NOT NULL,
            template_id INTEGER NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(group_id) REFERENCES groups(id) ON DELETE CASCADE,
            FOREIGN KEY(course_id) REFERENCES courses(id) ON DELETE CASCADE,
            FOREIGN KEY(template_id) REFERENCES day_templates(id) ON DELETE CASCADE
        );
        """
    )

    connection.commit()
    seed_templates(connection)
    connection.close()


def seed_templates(connection: sqlite3.Connection) -> None:
    cursor = connection.cursor()
    cursor.execute("SELECT COUNT(*) FROM day_templates")
    if cursor.fetchone()[0] > 0:
        return

    cursor.execute("INSERT INTO day_templates (name) VALUES (?)", ("Стандартный",))
    standard_id = cursor.lastrowid
    slots = [
        (1, "09:05", "09:50", "1 пара"),
        (2, "09:55", "10:40", "2 пара"),
        (3, "10:55", "11:40", "3 пара"),
        (4, "11:45", "12:30", "4 пара"),
        (5, "13:30", "14:15", "5 пара"),
        (6, "14:20", "15:05", "6 пара"),
        (7, "15:20", "16:05", "7 пара"),
        (8, "16:10", "16:50", "8 пара"),
    ]
    cursor.executemany(
        """
        INSERT INTO time_slots (template_id, slot_index, start_time, end_time, label)
        VALUES (?, ?, ?, ?, ?)
        """,
        [(standard_id, *slot) for slot in slots],
    )

    cursor.execute("INSERT INTO day_templates (name) VALUES (?)", ("Ранний",))
    early_id = cursor.lastrowid
    early_slots = [
        (1, "08:15", "09:00", "1 пара"),
        (2, "09:05", "09:50", "2 пара"),
        (3, "10:05", "10:50", "3 пара"),
        (4, "10:55", "11:40", "4 пара"),
        (5, "11:55", "12:40", "5 пара"),
        (6, "12:45", "13:30", "6 пара"),
    ]
    cursor.executemany(
        """
        INSERT INTO time_slots (template_id, slot_index, start_time, end_time, label)
        VALUES (?, ?, ?, ?, ?)
        """,
        [(early_id, *slot) for slot in early_slots],
    )

    cursor.execute("INSERT INTO day_templates (name) VALUES (?)", ("Поздний",))
    late_id = cursor.lastrowid
    late_slots = [
        (1, "10:00", "10:45", "1 пара"),
        (2, "11:00", "11:45", "2 пара"),
        (3, "12:00", "12:45", "3 пара"),
        (4, "13:00", "13:45", "4 пара"),
        (5, "14:00", "14:45", "5 пара"),
        (6, "15:00", "15:45", "6 пара"),
        (7, "16:00", "16:45", "7 пара"),
        (8, "17:00", "17:45", "8 пара"),
    ]
    cursor.executemany(
        """
        INSERT INTO time_slots (template_id, slot_index, start_time, end_time, label)
        VALUES (?, ?, ?, ?, ?)
        """,
        [(late_id, *slot) for slot in late_slots],
    )

    connection.commit()
