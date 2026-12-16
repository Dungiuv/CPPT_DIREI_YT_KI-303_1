"""Тести читання та перетворення CSV."""

import csv
from datetime import date
from pathlib import Path

import pytest

from kzp_labs.errors import DataError
from kzp_labs.loader import load_records

DATA = Path(__file__).resolve().parents[1] / "data"
HEADER = "vehicle,driver,date,kilometers,fuel_liters\n"
VALID_ROW = "Volvo FH,Коваленко І.П.,2026-09-10,676,40\n"


def write_csv(tmp_path: Path, text: str) -> Path:
    """Записує тимчасовий CSV-файл і повертає шлях до нього."""
    path = tmp_path / "input.csv"
    path.write_text(text, encoding="utf-8")
    return path


def test_valid_file_is_converted_to_typed_records() -> None:
    """Перевіряє кількість записів, типи полів і текст із комою."""
    records = load_records(DATA / "input.csv")

    assert len(records) == 8
    assert records[2] == {
        "vehicle": "MAN TGX, тягач",
        "driver": "Зварич А.В.",
        "date": date(2026, 9, 1),
        "kilometers": 765.0,
        "fuel_liters": 52.0,
    }
    assert all(isinstance(record["kilometers"], float) for record in records)


def test_text_fields_are_stripped(tmp_path: Path) -> None:
    """Перевіряє нормалізацію текстових полів."""
    path = write_csv(tmp_path, HEADER + "  Volvo FH ,  Іван  , 2026-09-10 ,1,1\n")

    record = load_records(path)[0]

    assert record["vehicle"] == "Volvo FH"
    assert record["driver"] == "Іван"


@pytest.mark.parametrize("text", ["", HEADER])
def test_empty_input_gives_empty_list(tmp_path: Path, text: str) -> None:
    """Перевіряє порожній файл і файл лише із заголовком."""
    assert load_records(write_csv(tmp_path, text)) == []


@pytest.mark.parametrize(
    "header",
    [
        "vehicle,driver,date,kilometers\n",
        "vehicle,driver,date,kilometers,fuel_liters,note\n",
        "driver,vehicle,date,kilometers,fuel_liters\n",
    ],
)
def test_wrong_header_is_rejected(tmp_path: Path, header: str) -> None:
    """Перевіряє відсутній, зайвий і переставлений стовпець."""
    with pytest.raises(DataError, match="Некоректний заголовок CSV"):
        load_records(write_csv(tmp_path, header + VALID_ROW))


@pytest.mark.parametrize(
    "row",
    [
        "Volvo FH,Іван,2026-09-10,676\n",
        "Volvo FH,Іван,2026-09-10,676,40,зайве\n",
    ],
)
def test_wrong_value_count_is_rejected(tmp_path: Path, row: str) -> None:
    """Перевіряє рядок із відсутнім або зайвим значенням."""
    with pytest.raises(DataError, match="Рядок 2: кількість значень"):
        load_records(write_csv(tmp_path, HEADER + row))


@pytest.mark.parametrize(
    ("row", "field"),
    [
        (",Іван,2026-09-10,1,1", "vehicle"),
        ("Volvo,   ,2026-09-10,1,1", "driver"),
        ("Volvo,Іван,2026-13-01,1,1", "date"),
        ("Volvo,Іван,01.09.2026,1,1", "date"),
        ("Volvo,Іван,20260911,1,1", "date"),
        ("Volvo,Іван,2026-W37-4,1,1", "date"),
        ("Volvo,Іван,2026-09-10,abc,1", "kilometers"),
        ("Volvo,Іван,2026-09-10,,1", "kilometers"),
        ("Volvo,Іван,2026-09-10,-1,1", "kilometers"),
        ("Volvo,Іван,2026-09-10,nan,1", "kilometers"),
        ("Volvo,Іван,2026-09-10,inf,1", "kilometers"),
        ("Volvo,Іван,2026-09-10,1,x", "fuel_liters"),
        ("Volvo,Іван,2026-09-10,1,-0.5", "fuel_liters"),
    ],
)
def test_bad_value_names_row_and_field(tmp_path: Path, row: str, field: str) -> None:
    """Перевіряє, що помилка значення містить номер рядка й назву поля."""
    with pytest.raises(DataError, match=f"Рядок 2: поле {field}"):
        load_records(write_csv(tmp_path, HEADER + row + "\n"))


def test_zero_values_are_allowed(tmp_path: Path) -> None:
    """Перевіряє, що нульові кілометри й пальне допустимі."""
    record = load_records(write_csv(tmp_path, HEADER + "Volvo,Іван,2026-09-10,0,0\n"))[0]

    assert record["kilometers"] == 0.0
    assert record["fuel_liters"] == 0.0


@pytest.mark.parametrize(
    "row",
    [
        '"Volvo"x,Іван,2026-09-10,1,1\n',
        '"Volvo,Іван,2026-09-10,1,1\n',
    ],
)
def test_malformed_quotes_are_rejected(tmp_path: Path, row: str) -> None:
    """Перевіряє текст після закривальної лапки й незакриту лапку."""
    with pytest.raises(DataError, match="Пошкоджений CSV-файл") as info:
        load_records(write_csv(tmp_path, HEADER + row))

    assert isinstance(info.value.__cause__, csv.Error)


@pytest.mark.parametrize(
    ("text", "line"),
    [
        (HEADER + VALID_ROW + "\nVolvo,Іван,2026-09-10,abc,1\n", 4),
        (HEADER + '"Volvo\nFH",Іван,2026-09-10,1,1\nVolvo,Іван,2026-09-10,abc,1\n', 4),
    ],
)
def test_error_uses_physical_line_number(tmp_path: Path, text: str, line: int) -> None:
    """Перевіряє номер рядка після порожнього рядка й багаторядкового поля."""
    with pytest.raises(DataError, match=f"Рядок {line}: поле kilometers"):
        load_records(write_csv(tmp_path, text))


def test_missing_file_keeps_cause(tmp_path: Path) -> None:
    """Перевіряє відсутній файл і збережену першопричину."""
    with pytest.raises(DataError, match="Не вдалося прочитати") as info:
        load_records(tmp_path / "missing.csv")

    assert isinstance(info.value.__cause__, OSError)


def test_invalid_utf8_keeps_cause(tmp_path: Path) -> None:
    """Перевіряє файл не в UTF-8 і збережену першопричину."""
    path = tmp_path / "input.csv"
    path.write_bytes(HEADER.encode() + "Волво,Іван,2026-09-10,1,1\n".encode("cp1251"))

    with pytest.raises(DataError, match="UTF-8") as info:
        load_records(path)

    assert isinstance(info.value.__cause__, UnicodeDecodeError)
