"""Читання CSV поїздок автопарку й перетворення рядків на об'єкти підтипів Trip."""

import csv
from datetime import date
from pathlib import Path

from .errors import DataError
from .models import CargoTrip, PassengerTrip, Trip

FIELDS = ("vehicle", "driver", "date", "kilometers", "fuel_liters", "trip_type")

# Підтип береться лише з явного стовпця trip_type, а не вгадується з назви авто.
TRIP_TYPES: dict[str, type[Trip]] = {cls.KIND: cls for cls in (PassengerTrip, CargoTrip)}


def _number(row: dict[str, str], field: str, row_number: int) -> float:
    """Перетворює текст поля на число; діапазон перевіряє setter моделі."""
    try:
        return float(row[field])
    except ValueError as error:
        raise DataError(f"Рядок {row_number}: поле {field} має бути числом") from error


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


def build_trip(row: dict[str, str], row_number: int) -> Trip:
    """Створює підтип поїздки за полем trip_type; перевірки значень виконує модель."""
    trip_class = TRIP_TYPES.get(row["trip_type"].strip())
    if trip_class is None:
        allowed = " або ".join(TRIP_TYPES)
        raise DataError(f"Рядок {row_number}: поле trip_type має бути {allowed}")
    # Текст перетворюється до виклику конструктора, щоб DataError не обгорталася вдруге.
    trip_date = _date(row, row_number)
    kilometers = _number(row, "kilometers", row_number)
    fuel_liters = _number(row, "fuel_liters", row_number)
    try:
        return trip_class(row["vehicle"], row["driver"], trip_date, kilometers, fuel_liters)
    except ValueError as error:
        raise DataError(f"Рядок {row_number}: {error}") from error


def load_trips(path: Path) -> list[Trip]:
    """Читає UTF-8 CSV і повертає список поїздок у порядку рядків файлу."""
    try:
        # newline="" передає модулю csv обробку переносів рядка, зокрема всередині лапок.
        with path.open("r", encoding="utf-8", newline="") as source:
            # strict=True: текст після закривальної лапки є помилкою формату, а не частиною поля.
            reader = csv.DictReader(source, strict=True)
            if reader.fieldnames is None:
                return []
            if tuple(reader.fieldnames) != FIELDS:
                raise DataError("Некоректний заголовок CSV: очікується " + ",".join(FIELDS))
            trips: list[Trip] = []
            for row in reader:
                # line_num - фізичний рядок файлу, правильний і після полів із переносом.
                row_number = reader.line_num
                # DictReader ставить None замість відсутніх значень і як ключ для зайвих.
                if None in row or None in row.values():
                    raise DataError(
                        f"Рядок {row_number}: кількість значень не відповідає заголовку"
                    )
                trips.append(build_trip(row, row_number))
            return trips
    except UnicodeDecodeError as error:
        raise DataError(f"CSV-файл не є коректним UTF-8: {path}") from error
    except csv.Error as error:
        raise DataError(f"Пошкоджений CSV-файл: {path}: {error}") from error
    except OSError as error:
        raise DataError(f"Не вдалося прочитати CSV-файл: {path}") from error
