"""Тести функцій аналізу поїздок."""

from datetime import date
from pathlib import Path

import pytest

from kzp_labs.analysis import (
    fuel_per_100_km,
    kilometers_by_vehicle,
    make_summary,
    select_trips,
    unique_drivers,
)
from kzp_labs.loader import load_records

DATA = Path(__file__).resolve().parents[1] / "data"


def trip(vehicle: str, driver: str, kilometers: float, fuel: float = 1.0) -> dict[str, object]:
    """Створює запис поїздки для тесту."""
    return {
        "vehicle": vehicle,
        "driver": driver,
        "date": date(2026, 9, 1),
        "kilometers": kilometers,
        "fuel_liters": fuel,
    }


def test_selection_threshold_is_strict() -> None:
    """Перевіряє, що 100 км не відбирається, а 100.01 км відбирається."""
    records = [trip("A", "Іван", 100.0), trip("B", "Петро", 100.01)]

    assert select_trips(records) == [records[1]]
    assert select_trips(records, min_kilometers=50.0) == records


def test_unique_drivers_remove_duplicates() -> None:
    """Перевіряє, що дублікат водія потрапляє в множину один раз."""
    records = [trip("A", "Іван", 200), trip("B", "Іван", 300), trip("C", "Петро", 400)]

    assert unique_drivers(records) == {"Іван", "Петро"}


def test_kilometers_by_vehicle_are_sorted_sums() -> None:
    """Перевіряє суми за авто й стабільний порядок ключів."""
    records = [trip("Volvo", "Іван", 200), trip("Audi", "Петро", 150), trip("Volvo", "Ігор", 50)]

    result = kilometers_by_vehicle(records)

    assert result == {"Audi": 150.0, "Volvo": 250.0}
    assert list(result) == ["Audi", "Volvo"]


def test_fuel_per_100_km_handles_zero_distance() -> None:
    """Перевіряє середню витрату й випадок нульової дистанції."""
    assert fuel_per_100_km([trip("A", "Іван", 200, 10)]) == 5.0
    assert fuel_per_100_km([]) == 0.0


def test_summary_for_sample_file() -> None:
    """Перевіряє підсумок для прикладу data/input.csv."""
    summary = make_summary(load_records(DATA / "input.csv"), "kilometers", "fuel_liters")

    assert summary["source_count"] == 8
    assert summary["count"] == 6
    assert summary["drivers"] == {
        "Гослінг Р.К.",
        "Зварич А.В.",
        "Коваленко І.П.",
        "Мельник В.В.",
        "Шевченко А.Т.",
    }
    assert summary["kilometers_by_vehicle"] == {
        "MAN TGX, тягач": 765.0,
        "Mercedes Sprinter": 573.0,
        "Skoda Octavia": 1488.0,
        "Suzuki Vitara": 956.0,
        "Volvo FH": 676.0,
    }
    assert summary["metrics"] == {"kilometers": 4458.0, "fuel_liters": 261.0}
    assert summary["fuel_per_100_km"] == pytest.approx(5.8546, abs=1e-4)


@pytest.mark.parametrize("records", [[], [trip("A", "Іван", 50)]])
def test_empty_selection_keeps_zero_metrics(records: list[dict[str, object]]) -> None:
    """Перевіряє порожній вхід і порожній результат відбору."""
    summary = make_summary(records, "kilometers", "fuel_liters")

    assert summary["count"] == 0
    assert summary["metrics"] == {"kilometers": 0.0, "fuel_liters": 0.0}
    assert summary["kilometers_by_vehicle"] == {}
    assert summary["drivers"] == set()
    assert summary["fuel_per_100_km"] == 0.0


def test_summary_accepts_args_default_and_kwargs() -> None:
    """Перевіряє *metrics, типовий min_kilometers і **labels."""
    records = [trip("A", "Іван", 150, 10), trip("B", "Петро", 300, 20)]

    default = make_summary(records, "kilometers", "fuel_liters", kilometers="Км", fuel_liters="Л")
    strict = make_summary(records, "kilometers", min_kilometers=200.0)

    assert default["metrics"] == {"Км": 450.0, "Л": 30.0}
    assert strict["count"] == 1
    assert strict["metrics"] == {"kilometers": 300.0}


def test_unknown_metric_is_rejected() -> None:
    """Перевіряє невідому назву метрики."""
    with pytest.raises(ValueError, match="Невідома метрика: speed"):
        make_summary([], "speed")


def test_label_for_inactive_metric_is_rejected() -> None:
    """Перевіряє підпис для метрики, якої немає серед вибраних."""
    with pytest.raises(ValueError, match="невибраної метрики: fuel_liters"):
        make_summary([], "kilometers", fuel_liters="Л")


def test_input_list_is_not_changed() -> None:
    """Перевіряє, що аналіз не змінює вхідний список."""
    records = [trip("A", "Іван", 50), trip("B", "Петро", 300)]
    before = [dict(record) for record in records]

    make_summary(records, "kilometers")

    assert records == before
