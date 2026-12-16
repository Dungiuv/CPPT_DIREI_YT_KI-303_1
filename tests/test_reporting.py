"""Тести формування та запису звіту."""

from pathlib import Path

import pytest

from kzp_labs.analysis import make_summary
from kzp_labs.errors import DataError
from kzp_labs.loader import load_records
from kzp_labs.reporting import format_report, write_report

DATA = Path(__file__).resolve().parents[1] / "data"
LABELS = {"kilometers": "Загальна дистанція, км", "fuel_liters": "Витрачено пального, л"}


def test_report_matches_expected_text() -> None:
    """Перевіряє повний текст звіту для data/input.csv."""
    summary = make_summary(load_records(DATA / "input.csv"), "kilometers", "fuel_liters", **LABELS)

    expected = (DATA / "expected_report.txt").read_text(encoding="utf-8")

    assert format_report(summary) == expected


def test_report_for_empty_selection() -> None:
    """Перевіряє формулювання звіту без відібраних поїздок."""
    text = format_report(make_summary([], "kilometers", "fuel_liters", **LABELS))

    assert "Відібрано поїздок: 0\n" in text
    assert "  немає записів\n" in text
    assert "Водії (0): немає\n" in text
    assert "Загальна дистанція, км: 0.00\n" in text
    assert text.endswith("Середня витрата, л/100 км: 0.00\n")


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
