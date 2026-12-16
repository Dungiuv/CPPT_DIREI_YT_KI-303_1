"""Обчислення над записами поїздок."""

from .loader import Record

METRICS = ("kilometers", "fuel_liters")


def select_trips(records: list[Record], min_kilometers: float = 100.0) -> list[Record]:
    """Повертає поїздки, кілометраж яких строго більший за поріг."""
    return [record for record in records if record["kilometers"] > min_kilometers]


def unique_drivers(records: list[Record]) -> set[str]:
    """Повертає множину водіїв без повторів."""
    return {str(record["driver"]) for record in records}


def kilometers_by_vehicle(records: list[Record]) -> dict[str, float]:
    """Сумує кілометри за кожним авто в стабільному порядку назв."""
    vehicles = {str(record["vehicle"]) for record in records}
    # Сортування назв робить звіт незалежним від порядку рядків у CSV.
    return {
        vehicle: sum(
            float(record["kilometers"]) for record in records if record["vehicle"] == vehicle
        )
        for vehicle in sorted(vehicles)
    }


def fuel_per_100_km(records: list[Record]) -> float:
    """Обчислює середню витрату пального на 100 км; для 0 км повертає 0.0."""
    kilometers = sum(float(record["kilometers"]) for record in records)
    if kilometers == 0:
        return 0.0
    return sum(float(record["fuel_liters"]) for record in records) / kilometers * 100


def make_summary(
    records: list[Record],
    *metrics: str,
    min_kilometers: float = 100.0,
    **labels: str,
) -> dict[str, object]:
    """Формує підсумок відібраних поїздок і суми довільних числових метрик."""
    for metric in metrics:
        if metric not in METRICS:
            raise ValueError(f"Невідома метрика: {metric}")
    for metric in labels:
        if metric not in metrics:
            raise ValueError(f"Підпис задано для невибраної метрики: {metric}")

    # Відбір виконується один раз, далі всі показники рахуються за selected.
    selected = select_trips(records, min_kilometers)
    return {
        "source_count": len(records),
        "min_kilometers": min_kilometers,
        "count": len(selected),
        "kilometers_by_vehicle": kilometers_by_vehicle(selected),
        "drivers": unique_drivers(selected),
        "metrics": {
            labels.get(metric, metric): sum(float(record[metric]) for record in selected)
            for metric in metrics
        },
        "fuel_per_100_km": fuel_per_100_km(selected),
    }
