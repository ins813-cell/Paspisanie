# ScheduleMaster EDU

Десктоп-приложение для планирования учебного расписания.

## Запуск

1. Установите зависимости:

```bash
pip install -r requirements.txt
```

2. Запустите приложение:

```bash
python -m schedulemaster.main
```

## Примечания
- Данные хранятся в `data/schedulemaster.db`.
- Для экспорта в PDF требуется пакет `reportlab`.
- Для импорта Excel требуется пакет `openpyxl`.
- Резервные копии создаются через меню «Файл» и сохраняются в `data/backups`.
