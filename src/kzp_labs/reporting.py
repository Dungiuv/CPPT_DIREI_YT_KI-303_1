"""Формування й запис текстового звіту."""

from pathlib import Path

from .errors import DataError


def format_report(summary: dict[str, object]) -> str:
    """Форматує підсумок у детермінований текстовий звіт."""
    lines = [
        "Звіт автопарку",
        f"Записів у CSV: {summary['source_count']}",
        f"Умова відбору: kilometers > {summary['min_kilometers']:.2f}",
        f"Відібрано поїздок: {summary['count']}",
        "Кілометри за авто:",
    ]
    by_vehicle = summary["kilometers_by_vehicle"]
    if by_vehicle:
        lines += [f"  {vehicle}: {km:.2f}" for vehicle, km in by_vehicle.items()]
    else:
        lines.append("  немає записів")
    drivers = sorted(summary["drivers"])
    lines.append(f"Водії ({len(drivers)}): {', '.join(drivers) or 'немає'}")
    lines += [f"{label}: {value:.2f}" for label, value in summary["metrics"].items()]
    lines.append(f"Середня витрата, л/100 км: {summary['fuel_per_100_km']:.2f}")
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
