"""Тести читання CSV і перетворення рядків на об'єкти поїздок."""

import csv
from datetime import date
from pathlib import Path

import pytest

from kzp_labs.errors import DataError
from kzp_labs.loader import load_trips
from kzp_labs.models import CargoTrip, PassengerTrip

DATA = Path(__file__).resolve().parents[1] / "data"
HEADER = "vehicle,driver,date,kilometers,fuel_liters,trip_type\n"
VALID_ROW = "Volvo FH,Коваленко І.П.,2026-09-10,676,40,cargo\n"


def write_csv(tmp_path: Path, text: str) -> Path:
    """Записує тимчасовий CSV-файл і повертає шлях до нього."""
    path = tmp_path / "input.csv"
    path.write_text(text, encoding="utf-8")
    return path


def test_valid_file_is_converted_to_objects() -> None:
    """Перевіряє кількість поїздок, підтипи, значення полів і текст із комою."""
    trips = load_trips(DATA / "input.csv")

    assert len(trips) == 8
    assert trips[2] == CargoTrip("MAN TGX, тягач", "Зварич А.В.", date(2026, 9, 1), 765, 52)
    assert [type(trip).__name__ for trip in trips].count("CargoTrip") == 4
    assert all(isinstance(trip.kilometers, float) for trip in trips)


def test_subtype_comes_from_trip_type_not_vehicle_name(tmp_path: Path) -> None:
    """Перевіряє, що одне авто може мати обидва підтипи, а назва не впливає на тип."""
    path = write_csv(
        tmp_path,
        HEADER
        + "Toyota Camry,Іван,2026-09-10,10,1,cargo\n"
        + "Volvo FH,Іван,2026-09-10,10,1,passenger\n",
    )

    toyota, volvo = load_trips(path)

    assert type(toyota) is CargoTrip
    assert type(volvo) is PassengerTrip


def test_text_fields_are_stripped(tmp_path: Path) -> None:
    """Перевіряє нормалізацію текстових полів і значення trip_type."""
    path = write_csv(tmp_path, HEADER + "  Volvo FH ,  Іван  , 2026-09-10 ,1,1, cargo \n")

    trip = load_trips(path)[0]

    assert (trip.vehicle, trip.driver, type(trip)) == ("Volvo FH", "Іван", CargoTrip)


@pytest.mark.parametrize("text", ["", HEADER])
def test_empty_input_gives_empty_list(tmp_path: Path, text: str) -> None:
    """Перевіряє порожній файл і файл лише із заголовком."""
    assert load_trips(write_csv(tmp_path, text)) == []


def test_empty_sample_file() -> None:
    """Перевіряє приклад порожнього входу data/empty.csv."""
    assert load_trips(DATA / "empty.csv") == []


@pytest.mark.parametrize(
    "header",
    [
        "vehicle,driver,date,kilometers,fuel_liters\n",
        "vehicle,driver,date,kilometers,fuel_liters,trip_type,note\n",
        "vehicle,driver,date,kilometers,trip_type,fuel_liters\n",
    ],
)
def test_wrong_header_is_rejected(tmp_path: Path, header: str) -> None:
    """Перевіряє заголовок без trip_type, із зайвим і з переставленим стовпцем."""
    with pytest.raises(DataError, match="Некоректний заголовок CSV"):
        load_trips(write_csv(tmp_path, header + VALID_ROW))


@pytest.mark.parametrize(
    "row",
    [
        "Volvo FH,Іван,2026-09-10,676,40\n",
        "Volvo FH,Іван,2026-09-10,676,40,cargo,зайве\n",
    ],
)
def test_wrong_value_count_is_rejected(tmp_path: Path, row: str) -> None:
    """Перевіряє рядок із відсутнім або зайвим значенням."""
    with pytest.raises(DataError, match="Рядок 2: кількість значень"):
        load_trips(write_csv(tmp_path, HEADER + row))


@pytest.mark.parametrize(
    ("row", "field"),
    [
        (",Іван,2026-09-10,1,1,cargo", "vehicle"),
        ("Volvo,   ,2026-09-10,1,1,cargo", "driver"),
        ("Volvo,Іван,2026-13-01,1,1,cargo", "date"),
        ("Volvo,Іван,01.09.2026,1,1,cargo", "date"),
        ("Volvo,Іван,20260911,1,1,cargo", "date"),
        ("Volvo,Іван,2026-W37-4,1,1,cargo", "date"),
        ("Volvo,Іван,2026-09-10,abc,1,cargo", "kilometers"),
        ("Volvo,Іван,2026-09-10,,1,cargo", "kilometers"),
        ("Volvo,Іван,2026-09-10,-1,1,cargo", "kilometers"),
        ("Volvo,Іван,2026-09-10,nan,1,cargo", "kilometers"),
        ("Volvo,Іван,2026-09-10,inf,1,cargo", "kilometers"),
        ("Volvo,Іван,2026-09-10,1,x,cargo", "fuel_liters"),
        ("Volvo,Іван,2026-09-10,1,-0.5,cargo", "fuel_liters"),
        ("Volvo,Іван,2026-09-10,1,1,bus", "trip_type"),
        ("Volvo,Іван,2026-09-10,1,1,", "trip_type"),
        ("Volvo,Іван,2026-09-10,1,1,Cargo", "trip_type"),
    ],
)
def test_bad_value_names_row_and_field(tmp_path: Path, row: str, field: str) -> None:
    """Перевіряє, що помилка значення містить номер рядка й назву поля."""
    with pytest.raises(DataError, match=f"Рядок 2: поле {field}"):
        load_trips(write_csv(tmp_path, HEADER + row + "\n"))


def test_model_error_keeps_cause(tmp_path: Path) -> None:
    """Перевіряє, що відмова setter-а передається як DataError із першопричиною."""
    with pytest.raises(DataError, match="скінченним невід'ємним") as info:
        load_trips(write_csv(tmp_path, HEADER + "Volvo,Іван,2026-09-10,-1,1,cargo\n"))

    assert type(info.value.__cause__) is ValueError


def test_invalid_sample_names_line() -> None:
    """Перевіряє приклад помилкового рядка data/invalid.csv."""
    with pytest.raises(DataError, match="Рядок 3: поле kilometers"):
        load_trips(DATA / "invalid.csv")


def test_boundary_sample_file() -> None:
    """Перевіряє нульові значення, межу 100 км і дублікати з data/boundaries.csv."""
    trips = load_trips(DATA / "boundaries.csv")

    assert len(trips) == 6
    assert (trips[0].kilometers, trips[0].fuel_liters) == (0.0, 0.0)
    assert trips[1].kilometers == 100.0
    assert trips[3] == trips[4]
    assert trips[4] != trips[5]


@pytest.mark.parametrize(
    "row",
    [
        '"Volvo"x,Іван,2026-09-10,1,1,cargo\n',
        '"Volvo,Іван,2026-09-10,1,1,cargo\n',
    ],
)
def test_malformed_quotes_are_rejected(tmp_path: Path, row: str) -> None:
    """Перевіряє текст після закривальної лапки й незакриту лапку."""
    with pytest.raises(DataError, match="Пошкоджений CSV-файл") as info:
        load_trips(write_csv(tmp_path, HEADER + row))

    assert isinstance(info.value.__cause__, csv.Error)


@pytest.mark.parametrize(
    ("text", "line"),
    [
        (HEADER + VALID_ROW + "\nVolvo,Іван,2026-09-10,abc,1,cargo\n", 4),
        (HEADER + '"Volvo\nFH",Іван,2026-09-10,1,1,cargo\nVolvo,Іван,2026-09-10,abc,1,cargo\n', 4),
    ],
)
def test_error_uses_physical_line_number(tmp_path: Path, text: str, line: int) -> None:
    """Перевіряє номер рядка після порожнього рядка й багаторядкового поля."""
    with pytest.raises(DataError, match=f"Рядок {line}: поле kilometers"):
        load_trips(write_csv(tmp_path, text))


def test_missing_file_keeps_cause(tmp_path: Path) -> None:
    """Перевіряє відсутній файл і збережену першопричину."""
    with pytest.raises(DataError, match="Не вдалося прочитати") as info:
        load_trips(tmp_path / "missing.csv")

    assert isinstance(info.value.__cause__, OSError)


def test_invalid_utf8_keeps_cause(tmp_path: Path) -> None:
    """Перевіряє файл не в UTF-8 і збережену першопричину."""
    path = tmp_path / "input.csv"
    path.write_bytes(HEADER.encode() + "Волво,Іван,2026-09-10,1,1,cargo\n".encode("cp1251"))

    with pytest.raises(DataError, match="UTF-8") as info:
        load_trips(path)

    assert isinstance(info.value.__cause__, UnicodeDecodeError)
