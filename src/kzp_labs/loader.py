"""Читання CSV поїздок автопарку та перетворення полів на типізовані значення."""

import csv
import math
from datetime import date
from pathlib import Path

from .errors import DataError

FIELDS = ("vehicle", "driver", "date", "kilometers", "fuel_liters")

Record = dict[str, object]


def _text(row: dict[str, str], field: str, row_number: int) -> str:
    """Повертає непорожнє текстове поле без зайвих пробілів."""
    value = row[field].strip()
    if not value:
        raise DataError(f"Рядок {row_number}: поле {field} не може бути порожнім")
    return value


def _number(row: dict[str, str], field: str, row_number: int) -> float:
    """Перетворює поле на скінченне невід'ємне число."""
    try:
        value = float(row[field])
    except ValueError as error:
        raise DataError(f"Рядок {row_number}: поле {field} має бути числом") from error
    if not math.isfinite(value) or value < 0:
        raise DataError(f"Рядок {row_number}: поле {field} має бути скінченним невід'ємним числом")
    return value


def _date(row: dict[str, str], row_number: int) -> date:
    """Перетворює поле date строго з формату YYYY-MM-DD."""
    value = row["date"].strip()
    message = f"Рядок {row_number}: поле date має бути датою у форматі YYYY-MM-DD"
    try:
        parsed = date.fromisoformat(value)
    except ValueError as error:
        raise DataError(message) from error
    # fromisoformat приймає й 20260911 чи 2026-W37-4, тому формат звіряється окремо.
    if parsed.isoformat() != value:
        raise DataError(message)
    return parsed


def load_records(path: Path) -> list[Record]:
    """Читає UTF-8 CSV і повертає список записів із типізованими полями."""
    try:
        # newline="" передає модулю csv обробку переносів рядка, зокрема всередині лапок.
        with path.open("r", encoding="utf-8", newline="") as source:
            # strict=True: текст після закривальної лапки є помилкою формату, а не частиною поля.
            reader = csv.DictReader(source, strict=True)
            if reader.fieldnames is None:
                return []
            if tuple(reader.fieldnames) != FIELDS:
                raise DataError("Некоректний заголовок CSV: очікується " + ",".join(FIELDS))
            records: list[Record] = []
            for row in reader:
                # line_num - фізичний рядок файлу, правильний і після полів із переносом.
                row_number = reader.line_num
                # DictReader ставить None замість відсутніх значень і як ключ для зайвих.
                if None in row or None in row.values():
                    raise DataError(
                        f"Рядок {row_number}: кількість значень не відповідає заголовку"
                    )
                records.append(
                    {
                        "vehicle": _text(row, "vehicle", row_number),
                        "driver": _text(row, "driver", row_number),
                        "date": _date(row, row_number),
                        "kilometers": _number(row, "kilometers", row_number),
                        "fuel_liters": _number(row, "fuel_liters", row_number),
                    }
                )
            return records
    except UnicodeDecodeError as error:
        raise DataError(f"CSV-файл не є коректним UTF-8: {path}") from error
    except csv.Error as error:
        raise DataError(f"Пошкоджений CSV-файл: {path}: {error}") from error
    except OSError as error:
        raise DataError(f"Не вдалося прочитати CSV-файл: {path}") from error
