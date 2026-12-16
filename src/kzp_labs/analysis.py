"""Обчислення над поїздками через протокол FuelTrip, без перевірок конкретного підтипу."""

from collections.abc import Callable, Iterable, Sequence

from .models import FuelTrip, ReportSummary

METRICS = ("kilometers", "fuel_liters")


def select_trips(trips: Iterable[FuelTrip], min_kilometers: float = 100.0) -> list[FuelTrip]:
    """Повертає поїздки, кілометраж яких строго більший за поріг."""
    return [trip for trip in trips if trip.kilometers > min_kilometers]


def unique_drivers(trips: Iterable[FuelTrip]) -> set[str]:
    """Повертає множину водіїв без повторів."""
    return {trip.driver for trip in trips}


def _sum_by_vehicle(
    trips: Sequence[FuelTrip], value: Callable[[FuelTrip], float]
) -> dict[str, float]:
    """Сумує значення за кожним авто в стабільному порядку назв."""
    vehicles = sorted({trip.vehicle for trip in trips})
    # Сортування назв робить звіт незалежним від порядку рядків у CSV.
    return {
        vehicle: sum(value(trip) for trip in trips if trip.vehicle == vehicle)
        for vehicle in vehicles
    }


def kilometers_by_vehicle(trips: Sequence[FuelTrip]) -> dict[str, float]:
    """Сумує кілометри за кожним авто."""
    return _sum_by_vehicle(trips, lambda trip: trip.kilometers)


def fuel_need_by_vehicle(trips: Sequence[FuelTrip]) -> dict[str, float]:
    """Сумує потребу в пальному за авто; формулу кожної поїздки задає її підтип."""
    # Один виклик fuel_need() для всіх: підтип визначає формулу, analysis її не знає.
    return _sum_by_vehicle(trips, lambda trip: trip.fuel_need())


def highest_fuel_need(trips: Iterable[FuelTrip]) -> FuelTrip | None:
    """Повертає поїздку з найбільшою потребою в пальному або None для порожнього входу."""
    return max(trips, key=lambda trip: trip.fuel_need(), default=None)


def fuel_per_100_km(trips: Sequence[FuelTrip]) -> float:
    """Обчислює середню витрату пального на 100 км; для 0 км повертає 0.0."""
    kilometers = sum(trip.kilometers for trip in trips)
    if kilometers == 0:
        return 0.0
    return sum(trip.fuel_liters for trip in trips) / kilometers * 100


def make_summary(
    trips: Sequence[FuelTrip],
    *metrics: str,
    min_kilometers: float = 100.0,
    **labels: str,
) -> ReportSummary:
    """Формує незмінний підсумок відібраних поїздок і суми довільних числових метрик."""
    for metric in metrics:
        if metric not in METRICS:
            raise ValueError(f"Невідома метрика: {metric}")
    for metric in labels:
        if metric not in metrics:
            raise ValueError(f"Підпис задано для невибраної метрики: {metric}")

    # Відбір виконується один раз, далі всі показники рахуються за selected.
    selected = select_trips(trips, min_kilometers)
    return ReportSummary(
        source_count=len(trips),
        min_kilometers=min_kilometers,
        count=len(selected),
        kilometers_by_vehicle=tuple(kilometers_by_vehicle(selected).items()),
        drivers=frozenset(unique_drivers(selected)),
        metrics=tuple(
            (labels.get(metric, metric), float(sum(getattr(trip, metric) for trip in selected)))
            for metric in metrics
        ),
        fuel_per_100_km=fuel_per_100_km(selected),
        fuel_need_by_vehicle=tuple(fuel_need_by_vehicle(selected).items()),
    )
