"""Тести аналізу поїздок через спільний протокол."""

import inspect
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pytest

from kzp_labs import analysis
from kzp_labs.analysis import (
    fuel_need_by_vehicle,
    fuel_per_100_km,
    highest_fuel_need,
    kilometers_by_vehicle,
    make_summary,
    select_trips,
    unique_drivers,
)
from kzp_labs.loader import load_trips
from kzp_labs.models import CargoTrip, PassengerTrip, ReportSummary

DATA = Path(__file__).resolve().parents[1] / "data"


def trip(vehicle: str, driver: str, kilometers: float, fuel: float = 1.0) -> PassengerTrip:
    """Створює пасажирську поїздку для тесту."""
    return PassengerTrip(vehicle, driver, date(2026, 9, 1), kilometers, fuel)


def cargo(vehicle: str, driver: str, kilometers: float, fuel: float = 1.0) -> CargoTrip:
    """Створює вантажну поїздку для тесту."""
    return CargoTrip(vehicle, driver, date(2026, 9, 1), kilometers, fuel)


@dataclass
class RentedTrip:
    """Поїздка орендованого авто без наслідування Trip: лише потрібні поля й метод."""

    vehicle: str
    driver: str
    kilometers: float
    fuel_liters: float

    def fuel_need(self) -> float:
        """Повертає потребу в пальному з власною формулою."""
        return self.fuel_liters * 2


def test_selection_threshold_is_strict() -> None:
    """Перевіряє, що 100 км не відбирається, а 100.01 км відбирається."""
    trips = [trip("A", "Іван", 100.0), cargo("B", "Петро", 100.01)]

    assert select_trips(trips) == [trips[1]]
    assert select_trips(trips, min_kilometers=50.0) == trips


def test_unique_drivers_remove_duplicates() -> None:
    """Перевіряє, що дублікат водія потрапляє в множину один раз."""
    trips = [trip("A", "Іван", 200), cargo("B", "Іван", 300), trip("C", "Петро", 400)]

    assert unique_drivers(trips) == {"Іван", "Петро"}


def test_kilometers_by_vehicle_are_sorted_sums() -> None:
    """Перевіряє суми за авто й стабільний порядок ключів."""
    trips = [trip("Volvo", "Іван", 200), trip("Audi", "Петро", 150), cargo("Volvo", "Ігор", 50)]

    result = kilometers_by_vehicle(trips)

    assert result == {"Audi": 150.0, "Volvo": 250.0}
    assert list(result) == ["Audi", "Volvo"]


def test_fuel_need_by_vehicle_mixes_subtypes() -> None:
    """Перевіряє суму fuel_need() для одного авто з поїздками обох підтипів."""
    trips = [trip("Sprinter", "Іван", 200, 10), cargo("Sprinter", "Іван", 300, 10)]

    assert fuel_need_by_vehicle(trips) == {"Sprinter": pytest.approx(24.0)}


def test_highest_fuel_need_uses_protocol() -> None:
    """Перевіряє вибір найбільшої потреби серед обох підтипів і порожній вхід."""
    # 12 л x 1.1 = 13.2 л менше, ніж 11 л x 1.3 = 14.3 л: вирішує формула підтипу.
    trips = [trip("Skoda", "Іван", 200, 12), cargo("Volvo", "Петро", 300, 11)]

    assert highest_fuel_need(trips) is trips[1]
    assert highest_fuel_need([]) is None


def test_duck_typed_object_works_without_inheritance() -> None:
    """Перевіряє, що analysis приймає будь-який об'єкт із контрактом FuelTrip."""
    trips = [RentedTrip("Ford Transit", "Іван", 250.0, 20.0), cargo("Volvo", "Петро", 300, 10)]

    summary = make_summary(trips, "kilometers")

    assert summary.fuel_need_by_vehicle == (("Ford Transit", 40.0), ("Volvo", 13.0))
    assert highest_fuel_need(trips) is trips[0]


def test_analysis_has_no_subtype_checks() -> None:
    """Перевіряє, що analysis не розгалужується за конкретними підтипами."""
    source = inspect.getsource(analysis)

    for name in ("isinstance", "type(", "PassengerTrip", "CargoTrip", "KIND"):
        assert name not in source


def test_fuel_per_100_km_handles_zero_distance() -> None:
    """Перевіряє середню витрату й випадок нульової дистанції."""
    assert fuel_per_100_km([trip("A", "Іван", 200, 10)]) == 5.0
    assert fuel_per_100_km([]) == 0.0


def test_summary_for_sample_file() -> None:
    """Перевіряє незмінний підсумок для прикладу data/input.csv."""
    summary = make_summary(load_trips(DATA / "input.csv"), "kilometers", "fuel_liters")

    assert isinstance(summary, ReportSummary)
    assert (summary.source_count, summary.count) == (8, 6)
    assert summary.drivers == frozenset(
        {"Гослінг Р.К.", "Зварич А.В.", "Коваленко І.П.", "Мельник В.В.", "Шевченко А.Т."}
    )
    assert summary.kilometers_by_vehicle == (
        ("MAN TGX, тягач", 765.0),
        ("Mercedes Sprinter", 573.0),
        ("Skoda Octavia", 1488.0),
        ("Suzuki Vitara", 956.0),
        ("Volvo FH", 676.0),
    )
    assert summary.metrics == (("kilometers", 4458.0), ("fuel_liters", 261.0))
    assert summary.fuel_per_100_km == pytest.approx(5.8546, abs=1e-4)
    assert dict(summary.fuel_need_by_vehicle) == pytest.approx(
        {
            "MAN TGX, тягач": 67.6,
            "Mercedes Sprinter": 28.2,
            "Skoda Octavia": 88.0,
            "Suzuki Vitara": 71.5,
            "Volvo FH": 52.0,
        }
    )
    assert summary.total_fuel_need == pytest.approx(307.3)


def test_same_input_gives_equal_summaries() -> None:
    """Перевіряє, що два підсумки одного CSV рівні як значення."""
    first = make_summary(load_trips(DATA / "input.csv"), "kilometers")
    second = make_summary(load_trips(DATA / "input.csv"), "kilometers")

    assert first == second


@pytest.mark.parametrize("trips", [[], [trip("A", "Іван", 50)]])
def test_empty_selection_keeps_zero_metrics(trips: list[PassengerTrip]) -> None:
    """Перевіряє порожній вхід і порожній результат відбору."""
    summary = make_summary(trips, "kilometers", "fuel_liters")

    assert summary.count == 0
    assert summary.metrics == (("kilometers", 0.0), ("fuel_liters", 0.0))
    assert summary.kilometers_by_vehicle == ()
    assert summary.drivers == frozenset()
    assert summary.fuel_per_100_km == 0.0
    assert summary.fuel_need_by_vehicle == ()


def test_summary_accepts_args_default_and_kwargs() -> None:
    """Перевіряє *metrics, типовий min_kilometers і **labels."""
    trips = [trip("A", "Іван", 150, 10), cargo("B", "Петро", 300, 20)]

    default = make_summary(trips, "kilometers", "fuel_liters", kilometers="Км", fuel_liters="Л")
    strict = make_summary(trips, "kilometers", min_kilometers=200.0)

    assert default.metrics == (("Км", 450.0), ("Л", 30.0))
    assert strict.count == 1
    assert strict.metrics == (("kilometers", 300.0),)


def test_unknown_metric_is_rejected() -> None:
    """Перевіряє невідому назву метрики."""
    with pytest.raises(ValueError, match="Невідома метрика: speed"):
        make_summary([], "speed")


def test_label_for_inactive_metric_is_rejected() -> None:
    """Перевіряє підпис для метрики, якої немає серед вибраних."""
    with pytest.raises(ValueError, match="невибраної метрики: fuel_liters"):
        make_summary([], "kilometers", fuel_liters="Л")


def test_input_list_is_not_changed() -> None:
    """Перевіряє, що аналіз не змінює вхідний список і самі поїздки."""
    trips = [trip("A", "Іван", 50), cargo("B", "Петро", 300)]
    before = [repr(item) for item in trips]

    make_summary(trips, "kilometers")

    assert [repr(item) for item in trips] == before
