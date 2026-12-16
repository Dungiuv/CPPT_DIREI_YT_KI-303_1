"""Тести поведінки моделі: властивості, спеціальні методи, підтипи й підсумок."""

import dataclasses
import math
from datetime import date, datetime

import pytest

from kzp_labs.models import CargoTrip, PassengerTrip, ReportSummary, Trip

DAY = date(2026, 9, 10)


def passenger(kilometers: float = 228.0, fuel: float = 10.0) -> PassengerTrip:
    """Створює пасажирську поїздку для тесту."""
    return PassengerTrip("Skoda Octavia", "Гослінг Р.К.", DAY, kilometers, fuel)


def summary(count: int = 1) -> ReportSummary:
    """Створює підсумок із фіксованими значеннями."""
    return ReportSummary(
        source_count=2,
        min_kilometers=100.0,
        count=count,
        kilometers_by_vehicle=(("Volvo FH", 676.0),),
        drivers=frozenset({"Коваленко І.П."}),
        metrics=(("kilometers", 676.0),),
        fuel_per_100_km=5.92,
        fuel_need_by_vehicle=(("Volvo FH", 52.0),),
    )


def test_base_trip_cannot_be_created() -> None:
    """Перевіряє, що Trip лише описує контракт, а поїздка завжди має підтип."""
    with pytest.raises(TypeError):
        Trip("Volvo FH", "Іван", DAY, 1.0, 1.0)


def test_constructor_sets_and_normalizes_fields() -> None:
    """Перевіряє значення властивостей, обрізання пробілів і float для цілих чисел."""
    trip = CargoTrip("  Volvo FH ", " Коваленко І.П. ", DAY, 676, 40)

    assert trip.vehicle == "Volvo FH"
    assert trip.driver == "Коваленко І.П."
    assert trip.date == DAY
    assert trip.kilometers == 676.0
    assert isinstance(trip.kilometers, float)
    assert trip.fuel_liters == 40.0


@pytest.mark.parametrize(
    ("vehicle", "driver", "field"), [("", "Іван", "vehicle"), ("A", " ", "driver")]
)
def test_empty_text_is_rejected(vehicle: str, driver: str, field: str) -> None:
    """Перевіряє порожню назву авто й порожнього водія."""
    with pytest.raises(ValueError, match=f"поле {field} не може бути порожнім"):
        PassengerTrip(vehicle, driver, DAY, 1.0, 1.0)


@pytest.mark.parametrize("value", ["2026-09-10", datetime(2026, 9, 10, 8, 30)])
def test_date_must_be_plain_date(value: object) -> None:
    """Перевіряє, що рядок і datetime не приймаються як дата поїздки."""
    with pytest.raises(ValueError, match="поле date має бути датою"):
        PassengerTrip("A", "Іван", value, 1.0, 1.0)


@pytest.mark.parametrize("field", ["kilometers", "fuel_liters"])
@pytest.mark.parametrize(("value", "expected"), [(345, 345.0), (0, 0.0), (0.01, 0.01)])
def test_setter_accepts_correct_zero_and_boundary(
    field: str, value: float, expected: float
) -> None:
    """Перевіряє коректне, нульове й граничне додатне значення setter-а."""
    trip = passenger()

    setattr(trip, field, value)

    assert getattr(trip, field) == expected


@pytest.mark.parametrize("field", ["kilometers", "fuel_liters"])
@pytest.mark.parametrize(
    ("value", "message"),
    [
        (-0.01, "має бути скінченним невід'ємним числом"),
        (math.nan, "має бути скінченним невід'ємним числом"),
        (math.inf, "має бути скінченним невід'ємним числом"),
        ("228", "має бути числом"),
        (True, "має бути числом"),
    ],
)
def test_setter_rejects_value_and_keeps_state(field: str, value: object, message: str) -> None:
    """Перевіряє помилкове значення setter-а та незмінність стану після відмови."""
    trip = passenger()
    before = getattr(trip, field)

    with pytest.raises(ValueError, match=f"поле {field} {message}"):
        setattr(trip, field, value)

    assert getattr(trip, field) == before


@pytest.mark.parametrize("field", ["vehicle", "driver", "date"])
def test_identity_fields_are_read_only(field: str) -> None:
    """Перевіряє, що авто, водія й дату не можна змінити після створення."""
    trip = passenger()

    with pytest.raises(AttributeError):
        setattr(trip, field, "інше")


def test_str_and_repr() -> None:
    """Перевіряє подання для читача й діагностичне подання."""
    trip = CargoTrip("Volvo FH", "Коваленко І.П.", DAY, 676, 40)

    assert str(trip) == "Вантажна поїздка Volvo FH (Коваленко І.П., 2026-09-10): 676.00 км, 40.00 л"
    assert repr(trip) == (
        "CargoTrip(vehicle='Volvo FH', driver='Коваленко І.П.', "
        "date=datetime.date(2026, 9, 10), kilometers=676.0, fuel_liters=40.0)"
    )


def test_equality_uses_subtype_and_full_state() -> None:
    """Перевіряє дублікат, інший стан, інший підтип і несумісний тип."""
    trip = passenger()

    assert trip == passenger()
    assert trip != passenger(kilometers=229.0)
    assert trip != CargoTrip(
        trip.vehicle, trip.driver, trip.date, trip.kilometers, trip.fuel_liters
    )
    assert trip.__eq__("Skoda Octavia") is NotImplemented
    assert trip != "Skoda Octavia"


def test_trips_are_not_hashable() -> None:
    """Перевіряє, що змінювану поїздку не можна покласти в множину."""
    with pytest.raises(TypeError):
        hash(passenger())


def test_trips_sort_by_date_then_vehicle() -> None:
    """Перевіряє хронологічне впорядкування поїздок різних підтипів."""
    late = CargoTrip("Volvo FH", "Іван", date(2026, 9, 12), 1, 1)
    early = PassengerTrip("Skoda", "Іван", date(2026, 9, 1), 1, 1)
    same_day = CargoTrip("Audi", "Іван", date(2026, 9, 12), 1, 1)

    assert sorted([late, early, same_day]) == [early, same_day, late]
    assert passenger().__lt__(1) is NotImplemented


def test_subtypes_have_different_fuel_need() -> None:
    """Перевіряє різні формули fuel_need() для однакових даних."""
    common = ("Mercedes Sprinter", "Шевченко А.Т.", DAY, 100.0, 10.0)

    assert PassengerTrip(*common).fuel_need() == pytest.approx(11.0)
    assert CargoTrip(*common).fuel_need() == pytest.approx(13.0)
    assert CargoTrip("A", "B", DAY, 0, 0).fuel_need() == 0.0


def test_fuel_need_follows_setter() -> None:
    """Перевіряє, що fuel_need() обчислюється з поточного стану, а не зберігається."""
    trip = passenger(fuel=10.0)

    trip.fuel_liters = 20.0

    assert trip.fuel_need() == pytest.approx(22.0)


def test_kind_names_csv_value_of_subtype() -> None:
    """Перевіряє значення trip_type, за яким loader створює підтип."""
    assert (PassengerTrip.KIND, CargoTrip.KIND) == ("passenger", "cargo")


def test_summary_is_frozen() -> None:
    """Перевіряє незмінність frozen dataclass."""
    result = summary()

    with pytest.raises(dataclasses.FrozenInstanceError):
        result.count = 3


def test_summary_compares_by_value_and_is_hashable() -> None:
    """Перевіряє рівність dataclass і можливість використати його в множині."""
    assert summary() == summary()
    assert summary() != summary(count=0)
    assert len({summary(), summary()}) == 1


def test_summary_total_fuel_need() -> None:
    """Перевіряє обчислювану властивість загальної потреби в пальному."""
    assert summary().total_fuel_need == 52.0
    assert dataclasses.replace(summary(), fuel_need_by_vehicle=()).total_fuel_need == 0
