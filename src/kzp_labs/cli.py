"""Командний інтерфейс: аргументи, межа помилок і коди завершення."""

import argparse
import sys
import tomllib
from importlib import metadata
from pathlib import Path

from .analysis import make_summary
from .errors import DataError
from .loader import load_trips
from .reporting import format_report, write_report

DISTRIBUTION = "kzp-labs"


def package_version() -> str:
    """Повертає версію з метаданих пакета або з pyproject.toml у робочій копії."""
    try:
        return metadata.version(DISTRIBUTION)
    except metadata.PackageNotFoundError:
        pyproject = Path(__file__).resolve().parents[2] / "pyproject.toml"
        with pyproject.open("rb") as source:
            return tomllib.load(source)["project"]["version"]


def _use_utf8_output() -> None:
    """Перемикає stdout і stderr на UTF-8, щоб українські повідомлення не ламалися."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass


def _same_file(first: Path, second: Path) -> bool:
    """Перевіряє, чи два шляхи вказують на один файл (з урахуванням .., symlink, hard link)."""
    if first.resolve() == second.resolve():
        return True
    try:
        return first.samefile(second)
    except OSError:
        return False


def build_parser() -> argparse.ArgumentParser:
    """Створює парсер аргументів командного рядка."""
    parser = argparse.ArgumentParser(
        prog="kzp-labs",
        description="Звіт автопарку з CSV-файлу поїздок",
    )
    parser.add_argument("input_csv", type=Path, help="вхідний CSV-файл (UTF-8)")
    parser.add_argument("output_report", type=Path, help="вихідний текстовий звіт")
    parser.add_argument(
        "--fuel-need",
        action="store_true",
        help="додати до звіту потребу в пальному за авто з коефіцієнтом навантаження",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {package_version()}")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Читає CSV, будує звіт і повертає код завершення: 0 — успіх, 2 — помилка даних."""
    _use_utf8_output()
    args = build_parser().parse_args(argv)
    try:
        # Перевірка до читання й запису: звіт не може перезаписати вхідний CSV.
        if _same_file(args.input_csv, args.output_report):
            raise DataError("вихідний файл має відрізнятися від вхідного CSV")
        trips = load_trips(args.input_csv)
        summary = make_summary(
            trips,
            "kilometers",
            "fuel_liters",
            kilometers="Загальна дистанція, км",
            fuel_liters="Витрачено пального, л",
        )
        write_report(args.output_report, format_report(summary, fuel_need=args.fuel_need))
    except DataError as error:
        print(f"Помилка даних: {error}", file=sys.stderr)
        return 2
    print(f"Звіт записано: {args.output_report}")
    print(f"Записів у CSV: {summary.source_count}")
    print(f"Відібрано поїздок: {summary.count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
