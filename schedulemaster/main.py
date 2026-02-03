from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path
import shutil
import sys

from PySide6 import QtCore, QtGui, QtSql, QtWidgets

from .db import DB_PATH, initialize_database
from .exporter import export_schedule_csv, export_schedule_pdf
from .scheduler import generate_schedule


class MainWindow(QtWidgets.QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("ScheduleMaster EDU")
        self.resize(1200, 800)
        self._database = self._open_database()

        self.tabs = QtWidgets.QTabWidget()
        self.setCentralWidget(self.tabs)

        self._setup_menu()

        self.tabs.addTab(self._create_simple_crud_tab("teachers", "Преподаватели"), "Преподаватели")
        self.tabs.addTab(self._create_simple_crud_tab("rooms", "Кабинеты"), "Кабинеты")
        self.tabs.addTab(self._create_simple_crud_tab("courses", "Курсы"), "Курсы")
        self.tabs.addTab(self._create_simple_crud_tab("groups", "Группы"), "Группы")

        self.tabs.addTab(self._create_study_plan_tab(), "Учебный план")
        self.tabs.addTab(self._create_templates_tab(), "Шаблоны")
        self.tabs.addTab(self._create_schedule_tab(), "Расписание")
        self.tabs.addTab(self._create_reports_tab(), "Экспорт и отчеты")
        self.tabs.addTab(self._create_conflicts_tab(), "Контроль и отчеты")

    def _open_database(self) -> QtSql.QSqlDatabase:
        initialize_database()
        db = QtSql.QSqlDatabase.addDatabase("QSQLITE")
        db.setDatabaseName(str(DB_PATH))
        if not db.open():
            raise RuntimeError(db.lastError().text())
        return db

    def _setup_menu(self) -> None:
        menu = self.menuBar()
        file_menu = menu.addMenu("Файл")
        backup_action = QtGui.QAction("Сделать резервную копию", self)
        backup_action.triggered.connect(self._create_backup)
        file_menu.addAction(backup_action)

    def _create_simple_crud_tab(self, table_name: str, title: str) -> QtWidgets.QWidget:
        widget = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(widget)

        model = QtSql.QSqlTableModel(self, self._database)
        model.setTable(table_name)
        model.setEditStrategy(QtSql.QSqlTableModel.OnFieldChange)
        model.select()

        view = QtWidgets.QTableView()
        view.setModel(model)
        view.setEditTriggers(QtWidgets.QAbstractItemView.DoubleClicked | QtWidgets.QAbstractItemView.SelectedClicked)
        view.horizontalHeader().setStretchLastSection(True)

        toolbar = QtWidgets.QHBoxLayout()
        add_button = QtWidgets.QPushButton("Добавить")
        remove_button = QtWidgets.QPushButton("Удалить")
        refresh_button = QtWidgets.QPushButton("Обновить")
        toolbar.addWidget(add_button)
        toolbar.addWidget(remove_button)
        toolbar.addWidget(refresh_button)
        toolbar.addStretch()

        add_button.clicked.connect(lambda: self._add_row(model))
        remove_button.clicked.connect(lambda: self._remove_selected_row(model, view))
        refresh_button.clicked.connect(model.select)

        layout.addLayout(toolbar)
        layout.addWidget(view)
        return widget

    def _create_study_plan_tab(self) -> QtWidgets.QWidget:
        widget = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(widget)

        model = QtSql.QSqlTableModel(self, self._database)
        model.setTable("study_plan")
        model.setEditStrategy(QtSql.QSqlTableModel.OnFieldChange)
        model.select()

        view = QtWidgets.QTableView()
        view.setModel(model)
        view.horizontalHeader().setStretchLastSection(True)

        toolbar = QtWidgets.QHBoxLayout()
        add_button = QtWidgets.QPushButton("Добавить")
        remove_button = QtWidgets.QPushButton("Удалить")
        import_csv_button = QtWidgets.QPushButton("Импорт CSV")
        import_excel_button = QtWidgets.QPushButton("Импорт Excel")
        toolbar.addWidget(add_button)
        toolbar.addWidget(remove_button)
        toolbar.addWidget(import_csv_button)
        toolbar.addWidget(import_excel_button)
        toolbar.addStretch()

        add_button.clicked.connect(lambda: self._add_row(model))
        remove_button.clicked.connect(lambda: self._remove_selected_row(model, view))
        import_csv_button.clicked.connect(lambda: self._import_plan_csv(model))
        import_excel_button.clicked.connect(lambda: self._import_plan_excel(model))

        layout.addLayout(toolbar)
        layout.addWidget(view)
        return widget

    def _create_templates_tab(self) -> QtWidgets.QWidget:
        widget = QtWidgets.QWidget()
        layout = QtWidgets.QHBoxLayout(widget)

        templates_model = QtSql.QSqlTableModel(self, self._database)
        templates_model.setTable("day_templates")
        templates_model.setEditStrategy(QtSql.QSqlTableModel.OnFieldChange)
        templates_model.select()

        templates_view = QtWidgets.QTableView()
        templates_view.setModel(templates_model)
        templates_view.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        templates_view.horizontalHeader().setStretchLastSection(True)

        slots_model = QtSql.QSqlTableModel(self, self._database)
        slots_model.setTable("time_slots")
        slots_model.setEditStrategy(QtSql.QSqlTableModel.OnFieldChange)
        slots_model.select()

        slots_view = QtWidgets.QTableView()
        slots_view.setModel(slots_model)
        slots_view.horizontalHeader().setStretchLastSection(True)

        templates_toolbar = QtWidgets.QVBoxLayout()
        add_template = QtWidgets.QPushButton("Добавить шаблон")
        remove_template = QtWidgets.QPushButton("Удалить")
        templates_toolbar.addWidget(add_template)
        templates_toolbar.addWidget(remove_template)
        templates_toolbar.addStretch()

        slots_toolbar = QtWidgets.QVBoxLayout()
        add_slot = QtWidgets.QPushButton("Добавить слот")
        remove_slot = QtWidgets.QPushButton("Удалить слот")
        slots_toolbar.addWidget(add_slot)
        slots_toolbar.addWidget(remove_slot)
        slots_toolbar.addStretch()

        templates_container = QtWidgets.QVBoxLayout()
        templates_container.addLayout(templates_toolbar)
        templates_container.addWidget(templates_view)

        slots_container = QtWidgets.QVBoxLayout()
        slots_container.addLayout(slots_toolbar)
        slots_container.addWidget(slots_view)

        layout.addLayout(templates_container, 1)
        layout.addLayout(slots_container, 2)

        add_template.clicked.connect(lambda: self._add_row(templates_model))
        remove_template.clicked.connect(lambda: self._remove_selected_row(templates_model, templates_view))
        add_slot.clicked.connect(lambda: self._add_row(slots_model))
        remove_slot.clicked.connect(lambda: self._remove_selected_row(slots_model, slots_view))

        templates_view.selectionModel().selectionChanged.connect(
            lambda: self._filter_slots(templates_view, slots_model)
        )
        return widget

    def _create_schedule_tab(self) -> QtWidgets.QWidget:
        widget = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(widget)

        controls = QtWidgets.QHBoxLayout()
        controls.addWidget(QtWidgets.QLabel("Шаблон:"))
        template_combo = QtWidgets.QComboBox()
        controls.addWidget(template_combo)
        controls.addWidget(QtWidgets.QLabel("Период с:"))
        start_date = QtWidgets.QDateEdit(QtCore.QDate.currentDate())
        start_date.setCalendarPopup(True)
        controls.addWidget(start_date)
        controls.addWidget(QtWidgets.QLabel("по:"))
        end_date = QtWidgets.QDateEdit(QtCore.QDate.currentDate().addDays(30))
        end_date.setCalendarPopup(True)
        controls.addWidget(end_date)
        generate_button = QtWidgets.QPushButton("Сгенерировать")
        refresh_button = QtWidgets.QPushButton("Обновить")
        clear_button = QtWidgets.QPushButton("Очистить расписание")
        controls.addWidget(generate_button)
        controls.addWidget(refresh_button)
        controls.addWidget(clear_button)
        controls.addStretch()

        schedule_model = QtSql.QSqlQueryModel(self)
        schedule_view = QtWidgets.QTableView()
        schedule_view.setModel(schedule_model)
        schedule_view.horizontalHeader().setStretchLastSection(True)

        edit_layout = QtWidgets.QHBoxLayout()
        edit_button = QtWidgets.QPushButton("Изменить выбранное")
        delete_button = QtWidgets.QPushButton("Удалить выбранное")
        edit_layout.addWidget(edit_button)
        edit_layout.addWidget(delete_button)
        edit_layout.addStretch()

        layout.addLayout(controls)
        layout.addWidget(schedule_view)
        layout.addLayout(edit_layout)

        self._populate_templates_combo(template_combo)
        self._refresh_schedule(schedule_model)

        generate_button.clicked.connect(
            lambda: self._handle_generate_schedule(template_combo, start_date, end_date, schedule_model)
        )
        refresh_button.clicked.connect(lambda: self._refresh_schedule(schedule_model))
        clear_button.clicked.connect(lambda: self._clear_schedule(schedule_model))
        edit_button.clicked.connect(lambda: self._edit_selected_schedule(schedule_view, schedule_model))
        delete_button.clicked.connect(lambda: self._delete_selected_schedule(schedule_view, schedule_model))

        return widget

    def _create_reports_tab(self) -> QtWidgets.QWidget:
        widget = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(widget)

        filters = QtWidgets.QHBoxLayout()
        filters.addWidget(QtWidgets.QLabel("Фильтр по:"))
        filter_combo = QtWidgets.QComboBox()
        filter_combo.addItems(["Без фильтра", "Преподаватель", "Группа", "Кабинет"])
        filters.addWidget(filter_combo)
        filter_value = QtWidgets.QLineEdit()
        filter_value.setPlaceholderText("Введите значение")
        filters.addWidget(filter_value)
        export_csv_button = QtWidgets.QPushButton("Экспорт CSV")
        export_pdf_button = QtWidgets.QPushButton("Экспорт PDF")
        filters.addWidget(export_csv_button)
        filters.addWidget(export_pdf_button)
        filters.addStretch()

        report_model = QtSql.QSqlQueryModel(self)
        report_view = QtWidgets.QTableView()
        report_view.setModel(report_model)
        report_view.horizontalHeader().setStretchLastSection(True)

        refresh_button = QtWidgets.QPushButton("Обновить")

        layout.addLayout(filters)
        layout.addWidget(report_view)
        layout.addWidget(refresh_button)

        self._refresh_schedule(report_model)

        refresh_button.clicked.connect(lambda: self._refresh_schedule(report_model))
        export_csv_button.clicked.connect(
            lambda: self._export_schedule(filter_combo, filter_value, to_pdf=False)
        )
        export_pdf_button.clicked.connect(
            lambda: self._export_schedule(filter_combo, filter_value, to_pdf=True)
        )

        return widget

    def _create_conflicts_tab(self) -> QtWidgets.QWidget:
        widget = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(widget)

        conflicts_label = QtWidgets.QLabel("Конфликты расписания (одновременное использование ресурсов):")
        conflicts_model = QtSql.QSqlQueryModel(self)
        conflicts_view = QtWidgets.QTableView()
        conflicts_view.setModel(conflicts_model)
        conflicts_view.horizontalHeader().setStretchLastSection(True)

        unplaced_label = QtWidgets.QLabel("Неразмещенные занятия:")
        unplaced_model = QtSql.QSqlQueryModel(self)
        unplaced_view = QtWidgets.QTableView()
        unplaced_view.setModel(unplaced_model)
        unplaced_view.horizontalHeader().setStretchLastSection(True)

        refresh_button = QtWidgets.QPushButton("Обновить отчеты")

        layout.addWidget(conflicts_label)
        layout.addWidget(conflicts_view)
        layout.addWidget(unplaced_label)
        layout.addWidget(unplaced_view)
        layout.addWidget(refresh_button)

        self._refresh_conflicts(conflicts_model)
        self._refresh_unplaced(unplaced_model)

        refresh_button.clicked.connect(
            lambda: (self._refresh_conflicts(conflicts_model), self._refresh_unplaced(unplaced_model))
        )

        return widget

    def _add_row(self, model: QtSql.QSqlTableModel) -> None:
        model.insertRow(model.rowCount())

    def _remove_selected_row(self, model: QtSql.QSqlTableModel, view: QtWidgets.QTableView) -> None:
        selection = view.selectionModel().selectedRows()
        if not selection:
            return
        if QtWidgets.QMessageBox.question(self, "Подтверждение", "Удалить выбранные записи?") != QtWidgets.QMessageBox.Yes:
            return
        for index in selection:
            model.removeRow(index.row())
        model.select()

    def _filter_slots(self, templates_view: QtWidgets.QTableView, slots_model: QtSql.QSqlTableModel) -> None:
        selection = templates_view.selectionModel().selectedRows()
        if not selection:
            slots_model.setFilter("")
            slots_model.select()
            return
        template_id = selection[0].data()
        slots_model.setFilter(f"template_id = {template_id}")
        slots_model.select()

    def _populate_templates_combo(self, combo: QtWidgets.QComboBox) -> None:
        query = QtSql.QSqlQuery("SELECT id, name FROM day_templates ORDER BY name")
        while query.next():
            combo.addItem(query.value(1), query.value(0))

    def _refresh_schedule(self, model: QtSql.QSqlQueryModel) -> None:
        model.setQuery(
            """
            SELECT
                schedule_entries.id AS "ID",
                schedule_entries.date AS "Дата",
                time_slots.label || ' ' || time_slots.start_time || '-' || time_slots.end_time AS "Слот",
                courses.name AS "Курс",
                groups.name AS "Группа",
                teachers.full_name AS "Преподаватель",
                rooms.name AS "Кабинет"
            FROM schedule_entries
            JOIN time_slots ON time_slots.id = schedule_entries.slot_id
            JOIN courses ON courses.id = schedule_entries.course_id
            JOIN groups ON groups.id = schedule_entries.group_id
            JOIN teachers ON teachers.id = schedule_entries.teacher_id
            JOIN rooms ON rooms.id = schedule_entries.room_id
            ORDER BY schedule_entries.date, time_slots.slot_index
            """
        )

    def _refresh_conflicts(self, model: QtSql.QSqlQueryModel) -> None:
        model.setQuery(
            """
            SELECT
                schedule_entries.date AS "Дата",
                time_slots.label || ' ' || time_slots.start_time || '-' || time_slots.end_time AS "Слот",
                courses.name AS "Курс",
                groups.name AS "Группа",
                teachers.full_name AS "Преподаватель",
                rooms.name AS "Кабинет",
                CASE
                    WHEN conflict_group > 1 THEN 'Группа'
                    WHEN conflict_teacher > 1 THEN 'Преподаватель'
                    WHEN conflict_room > 1 THEN 'Кабинет'
                    ELSE 'Неизвестно'
                END AS "Тип конфликта"
            FROM (
                SELECT
                    schedule_entries.*,
                    (SELECT COUNT(*) FROM schedule_entries s2
                     WHERE s2.date = schedule_entries.date
                       AND s2.slot_id = schedule_entries.slot_id
                       AND s2.group_id = schedule_entries.group_id) AS conflict_group,
                    (SELECT COUNT(*) FROM schedule_entries s2
                     WHERE s2.date = schedule_entries.date
                       AND s2.slot_id = schedule_entries.slot_id
                       AND s2.teacher_id = schedule_entries.teacher_id) AS conflict_teacher,
                    (SELECT COUNT(*) FROM schedule_entries s2
                     WHERE s2.date = schedule_entries.date
                       AND s2.slot_id = schedule_entries.slot_id
                       AND s2.room_id = schedule_entries.room_id) AS conflict_room
                FROM schedule_entries
            ) AS schedule_entries
            JOIN time_slots ON time_slots.id = schedule_entries.slot_id
            JOIN courses ON courses.id = schedule_entries.course_id
            JOIN groups ON groups.id = schedule_entries.group_id
            JOIN teachers ON teachers.id = schedule_entries.teacher_id
            JOIN rooms ON rooms.id = schedule_entries.room_id
            WHERE conflict_group > 1 OR conflict_teacher > 1 OR conflict_room > 1
            ORDER BY schedule_entries.date, time_slots.slot_index
            """
        )

    def _refresh_unplaced(self, model: QtSql.QSqlQueryModel) -> None:
        model.setQuery(
            """
            SELECT
                unplaced_entries.created_at AS "Создано",
                groups.name AS "Группа",
                courses.name AS "Курс",
                unplaced_entries.sessions_remaining AS "Осталось",
                unplaced_entries.reason AS "Причина",
                unplaced_entries.period_start || ' - ' || unplaced_entries.period_end AS "Период",
                day_templates.name AS "Шаблон"
            FROM unplaced_entries
            JOIN groups ON groups.id = unplaced_entries.group_id
            JOIN courses ON courses.id = unplaced_entries.course_id
            JOIN day_templates ON day_templates.id = unplaced_entries.template_id
            ORDER BY unplaced_entries.created_at DESC
            """
        )

    def _handle_generate_schedule(
        self,
        template_combo: QtWidgets.QComboBox,
        start_date: QtWidgets.QDateEdit,
        end_date: QtWidgets.QDateEdit,
        model: QtSql.QSqlQueryModel,
    ) -> None:
        template_id = template_combo.currentData()
        if not template_id:
            QtWidgets.QMessageBox.warning(self, "Ошибка", "Выберите шаблон")
            return
        start = start_date.date().toPython()
        end = end_date.date().toPython()
        result = generate_schedule(template_id, start, end)
        self._refresh_schedule(model)
        QtWidgets.QMessageBox.information(
            self,
            "Готово",
            f"Запланировано: {result.scheduled}\nНеразмещено: {result.unplaced}",
        )

    def _clear_schedule(self, model: QtSql.QSqlQueryModel) -> None:
        if QtWidgets.QMessageBox.question(
            self, "Подтверждение", "Очистить все записи расписания?"
        ) != QtWidgets.QMessageBox.Yes:
            return
        query = QtSql.QSqlQuery()
        query.exec("DELETE FROM schedule_entries")
        self._refresh_schedule(model)

    def _edit_selected_schedule(
        self, view: QtWidgets.QTableView, model: QtSql.QSqlQueryModel
    ) -> None:
        selection = view.selectionModel().selectedRows()
        if not selection:
            return
        entry_id = selection[0].data()
        dialog = ScheduleEditDialog(self, entry_id)
        if dialog.exec() == QtWidgets.QDialog.Accepted:
            self._refresh_schedule(model)

    def _delete_selected_schedule(
        self, view: QtWidgets.QTableView, model: QtSql.QSqlQueryModel
    ) -> None:
        selection = view.selectionModel().selectedRows()
        if not selection:
            return
        entry_id = selection[0].data()
        if QtWidgets.QMessageBox.question(
            self, "Подтверждение", "Удалить выбранное занятие?"
        ) != QtWidgets.QMessageBox.Yes:
            return
        query = QtSql.QSqlQuery()
        query.prepare("DELETE FROM schedule_entries WHERE id = ?")
        query.addBindValue(entry_id)
        query.exec()
        self._refresh_schedule(model)

    def _import_plan_csv(self, model: QtSql.QSqlTableModel) -> None:
        path, _ = QtWidgets.QFileDialog.getOpenFileName(self, "Импорт CSV", "", "CSV (*.csv)")
        if not path:
            return
        with open(path, newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            for row in reader:
                record = model.record()
                record.setValue("group_id", row.get("group_id"))
                record.setValue("course_id", row.get("course_id"))
                record.setValue("sessions_count", row.get("sessions_count"))
                record.setValue("preferred_teacher_id", row.get("preferred_teacher_id"))
                model.insertRecord(model.rowCount(), record)
        model.select()

    def _import_plan_excel(self, model: QtSql.QSqlTableModel) -> None:
        path, _ = QtWidgets.QFileDialog.getOpenFileName(self, "Импорт Excel", "", "Excel (*.xlsx)")
        if not path:
            return
        try:
            import openpyxl
        except ImportError:
            QtWidgets.QMessageBox.warning(
                self,
                "Не найдено",
                "Установите библиотеку openpyxl для импорта Excel.",
            )
            return
        workbook = openpyxl.load_workbook(path)
        sheet = workbook.active
        headers = [cell.value for cell in next(sheet.iter_rows(min_row=1, max_row=1))]
        for row in sheet.iter_rows(min_row=2, values_only=True):
            data = dict(zip(headers, row))
            record = model.record()
            record.setValue("group_id", data.get("group_id"))
            record.setValue("course_id", data.get("course_id"))
            record.setValue("sessions_count", data.get("sessions_count"))
            record.setValue("preferred_teacher_id", data.get("preferred_teacher_id"))
            model.insertRecord(model.rowCount(), record)
        model.select()

    def _export_schedule(
        self,
        filter_combo: QtWidgets.QComboBox,
        filter_value: QtWidgets.QLineEdit,
        to_pdf: bool,
    ) -> None:
        filter_type = filter_combo.currentText()
        value = filter_value.text().strip()

        filter_clause = ""
        params: tuple = ()
        if filter_type == "Преподаватель" and value:
            filter_clause = "teachers.full_name LIKE ?"
            params = (f"%{value}%",)
        elif filter_type == "Группа" and value:
            filter_clause = "groups.name LIKE ?"
            params = (f"%{value}%",)
        elif filter_type == "Кабинет" and value:
            filter_clause = "rooms.name LIKE ?"
            params = (f"%{value}%",)

        default_suffix = "pdf" if to_pdf else "csv"
        path, _ = QtWidgets.QFileDialog.getSaveFileName(
            self, "Экспорт", f"schedule.{default_suffix}", f"*.{default_suffix}"
        )
        if not path:
            return
        output_path = Path(path)
        if to_pdf:
            ok = export_schedule_pdf(output_path, filter_clause, params)
            if not ok:
                QtWidgets.QMessageBox.warning(
                    self,
                    "Нет библиотеки",
                    "Установите reportlab для экспорта в PDF.",
                )
                return
        else:
            export_schedule_csv(output_path, filter_clause, params)
        QtWidgets.QMessageBox.information(self, "Готово", "Экспорт завершен.")

    def _create_backup(self) -> None:
        backup_dir = Path(__file__).resolve().parent.parent / "data" / "backups"
        backup_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = backup_dir / f"schedulemaster_{timestamp}.db"
        shutil.copy(DB_PATH, backup_path)
        QtWidgets.QMessageBox.information(
            self,
            "Резервная копия",
            f"Резервная копия создана: {backup_path}",
        )


class ScheduleEditDialog(QtWidgets.QDialog):
    def __init__(self, parent: QtWidgets.QWidget, entry_id: int) -> None:
        super().__init__(parent)
        self.entry_id = entry_id
        self.setWindowTitle("Редактирование занятия")
        self.resize(480, 360)

        layout = QtWidgets.QVBoxLayout(self)

        form = QtWidgets.QFormLayout()
        self.date_edit = QtWidgets.QDateEdit()
        self.date_edit.setCalendarPopup(True)
        self.slot_combo = QtWidgets.QComboBox()
        self.course_combo = QtWidgets.QComboBox()
        self.group_combo = QtWidgets.QComboBox()
        self.teacher_combo = QtWidgets.QComboBox()
        self.room_combo = QtWidgets.QComboBox()

        form.addRow("Дата:", self.date_edit)
        form.addRow("Слот:", self.slot_combo)
        form.addRow("Курс:", self.course_combo)
        form.addRow("Группа:", self.group_combo)
        form.addRow("Преподаватель:", self.teacher_combo)
        form.addRow("Кабинет:", self.room_combo)

        layout.addLayout(form)

        buttons = QtWidgets.QDialogButtonBox(
            QtWidgets.QDialogButtonBox.Save | QtWidgets.QDialogButtonBox.Cancel
        )
        layout.addWidget(buttons)

        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)

        self._load_options()
        self._load_entry()

    def _load_options(self) -> None:
        self._populate_combo(self.slot_combo, "SELECT id, label || ' ' || start_time || '-' || end_time FROM time_slots")
        self._populate_combo(self.course_combo, "SELECT id, name FROM courses")
        self._populate_combo(self.group_combo, "SELECT id, name FROM groups")
        self._populate_combo(self.teacher_combo, "SELECT id, full_name FROM teachers")
        self._populate_combo(self.room_combo, "SELECT id, name FROM rooms")

    def _populate_combo(self, combo: QtWidgets.QComboBox, query_text: str) -> None:
        combo.clear()
        query = QtSql.QSqlQuery(query_text)
        while query.next():
            combo.addItem(query.value(1), query.value(0))

    def _load_entry(self) -> None:
        query = QtSql.QSqlQuery()
        query.prepare(
            """
            SELECT date, slot_id, course_id, group_id, teacher_id, room_id
            FROM schedule_entries
            WHERE id = ?
            """
        )
        query.addBindValue(self.entry_id)
        if query.exec() and query.next():
            self.date_edit.setDate(QtCore.QDate.fromString(query.value(0), "yyyy-MM-dd"))
            self._set_combo_value(self.slot_combo, query.value(1))
            self._set_combo_value(self.course_combo, query.value(2))
            self._set_combo_value(self.group_combo, query.value(3))
            self._set_combo_value(self.teacher_combo, query.value(4))
            self._set_combo_value(self.room_combo, query.value(5))

    def _set_combo_value(self, combo: QtWidgets.QComboBox, value: int) -> None:
        index = combo.findData(value)
        if index >= 0:
            combo.setCurrentIndex(index)

    def _save(self) -> None:
        date_value = self.date_edit.date().toString("yyyy-MM-dd")
        slot_id = self.slot_combo.currentData()
        course_id = self.course_combo.currentData()
        group_id = self.group_combo.currentData()
        teacher_id = self.teacher_combo.currentData()
        room_id = self.room_combo.currentData()

        if self._has_conflict(date_value, slot_id, group_id, teacher_id, room_id):
            QtWidgets.QMessageBox.warning(
                self,
                "Конфликт",
                "Обнаружен конфликт по группе, преподавателю или кабинету.",
            )
            return

        query = QtSql.QSqlQuery()
        query.prepare(
            """
            UPDATE schedule_entries
            SET date = ?, slot_id = ?, course_id = ?, group_id = ?, teacher_id = ?, room_id = ?
            WHERE id = ?
            """
        )
        query.addBindValue(date_value)
        query.addBindValue(slot_id)
        query.addBindValue(course_id)
        query.addBindValue(group_id)
        query.addBindValue(teacher_id)
        query.addBindValue(room_id)
        query.addBindValue(self.entry_id)
        query.exec()
        self.accept()

    def _has_conflict(
        self,
        date_value: str,
        slot_id: int,
        group_id: int,
        teacher_id: int,
        room_id: int,
    ) -> bool:
        query = QtSql.QSqlQuery()
        query.prepare(
            """
            SELECT 1
            FROM schedule_entries
            WHERE date = ?
              AND slot_id = ?
              AND id != ?
              AND (group_id = ? OR teacher_id = ? OR room_id = ?)
            LIMIT 1
            """
        )
        query.addBindValue(date_value)
        query.addBindValue(slot_id)
        query.addBindValue(self.entry_id)
        query.addBindValue(group_id)
        query.addBindValue(teacher_id)
        query.addBindValue(room_id)
        query.exec()
        return query.next()

def main() -> None:
    app = QtWidgets.QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
