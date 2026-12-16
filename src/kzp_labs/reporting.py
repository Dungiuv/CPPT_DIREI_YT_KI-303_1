"""Формування й запис текстового звіту."""

from pathlib import Path

from .errors import DataError
from .models import ReportSummary


def _by_vehicle_lines(values: tuple[tuple[str, float], ...]) -> list[str]:
    """Форматує суми за авто або рядок про відсутність записів."""
    if not values:
        return ["  немає записів"]
    return [f"  {vehicle}: {value:.2f}" for vehicle, value in values]


def format_report(summary: ReportSummary, *, fuel_need: bool = False) -> str:
    """Форматує підсумок у детермінований звіт; fuel_need додає блок потреби в пальному."""
    lines = [
        "Звіт автопарку",
        f"Записів у CSV: {summary.source_count}",
        f"Умова відбору: kilometers > {summary.min_kilometers:.2f}",
        f"Відібрано поїздок: {summary.count}",
        "Кілометри за авто:",
        *_by_vehicle_lines(summary.kilometers_by_vehicle),
    ]
    drivers = sorted(summary.drivers)
    lines.append(f"Водії ({len(drivers)}): {', '.join(drivers) or 'немає'}")
    lines += [f"{label}: {value:.2f}" for label, value in summary.metrics]
    lines.append(f"Середня витрата, л/100 км: {summary.fuel_per_100_km:.2f}")
    # Без прапорця текст збігається зі звітом попередньої роботи рядок у рядок.
    if fuel_need:
        lines.append("Потреба в пальному за авто, л:")
        lines += _by_vehicle_lines(summary.fuel_need_by_vehicle)
        lines.append(f"Загальна потреба в пальному, л: {summary.total_fuel_need:.2f}")
    return "\n".join(lines) + "\n"


def write_report(path: Path, text: str) -> None:
    """Створює каталог і записує звіт у файл UTF-8."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        # with гарантує закриття файла навіть у разі помилки запису.
        with path.open("w", encoding="utf-8", newline="\n") as target:
            target.write(text)
    except OSError as error:
        raise DataError(f"Не вдалося записати звіт: {path}") from error
