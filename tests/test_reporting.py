"""Тести формування й запису звіту та сумісності з попередньою роботою."""

import csv
from pathlib import Path

import pytest

from kzp_labs.analysis import make_summary
from kzp_labs.errors import DataError
from kzp_labs.loader import load_trips
from kzp_labs.reporting import format_report, write_report

DATA = Path(__file__).resolve().parents[1] / "data"
LABELS = {"kilometers": "Загальна дистанція, км", "fuel_liters": "Витрачено пального, л"}


def sample_report(*, fuel_need: bool = False) -> str:
    """Будує звіт для data/input.csv із підписами CLI."""
    summary = make_summary(load_trips(DATA / "input.csv"), "kilometers", "fuel_liters", **LABELS)
    return format_report(summary, fuel_need=fuel_need)


def test_report_is_same_as_previous_work() -> None:
    """Перевіряє, що об'єктна модель дає той самий текст, що й словникова."""
    # expected_report.txt збережено без змін із попередньої роботи (тег v6.0.0).
    expected = (DATA / "expected_report.txt").read_text(encoding="utf-8")

    assert sample_report() == expected


def test_csv_keeps_previous_rows() -> None:
    """Перевіряє, що input.csv - це контрольний CSV попередньої роботи плюс trip_type."""
    with (DATA / "lab06_input.csv").open(encoding="utf-8", newline="") as source:
        previous = list(csv.DictReader(source))
    with (DATA / "input.csv").open(encoding="utf-8", newline="") as source:
        current = list(csv.DictReader(source))

    assert [{k: v for k, v in row.items() if k != "trip_type"} for row in current] == previous


def test_report_with_fuel_need_matches_expected_text() -> None:
    """Перевіряє повний текст звіту з блоком потреби в пальному."""
    expected = (DATA / "expected_report_fuel_need.txt").read_text(encoding="utf-8")

    assert sample_report(fuel_need=True) == expected
    assert expected.startswith(sample_report())


def test_report_for_empty_selection() -> None:
    """Перевіряє формулювання звіту без відібраних поїздок."""
    text = format_report(make_summary([], "kilometers", "fuel_liters", **LABELS), fuel_need=True)

    assert "Відібрано поїздок: 0\n" in text
    assert "Кілометри за авто:\n  немає записів\n" in text
    assert "Водії (0): немає\n" in text
    assert "Загальна дистанція, км: 0.00\n" in text
    assert "Потреба в пальному за авто, л:\n  немає записів\n" in text
    assert text.endswith("Загальна потреба в пальному, л: 0.00\n")


def test_write_report_creates_directory_and_uses_utf8(tmp_path: Path) -> None:
    """Перевіряє створення каталогу, UTF-8 і LF."""
    output = tmp_path / "reports" / "summary.txt"

    write_report(output, "Звіт\nГотово\n")

    assert output.read_bytes() == "Звіт\nГотово\n".encode()


def test_write_report_error_is_data_error(tmp_path: Path) -> None:
    """Перевіряє помилку запису, коли шлях є каталогом."""
    with pytest.raises(DataError, match="Не вдалося записати звіт") as info:
        write_report(tmp_path, "Звіт\n")

    assert isinstance(info.value.__cause__, OSError)
