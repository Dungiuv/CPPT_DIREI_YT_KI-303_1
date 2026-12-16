"""Тести командного інтерфейсу."""

import tomllib
from importlib import metadata
from pathlib import Path

import pytest

from kzp_labs import cli
from kzp_labs.cli import main

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def copy_input(tmp_path: Path) -> Path:
    """Копіює приклад CSV у тимчасовий каталог."""
    path = tmp_path / "input.csv"
    path.write_bytes((DATA / "input.csv").read_bytes())
    return path


def project_version() -> str:
    """Читає версію з pyproject.toml."""
    with (ROOT / "pyproject.toml").open("rb") as source:
        return tomllib.load(source)["project"]["version"]


def test_success_writes_report_and_keeps_input(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Перевіряє код 0, текст звіту, stdout і незмінність CSV."""
    source = copy_input(tmp_path)
    before = source.read_bytes()
    output = tmp_path / "reports" / "summary.txt"

    assert main([str(source), str(output)]) == 0

    assert output.read_bytes() == (DATA / "expected_report.txt").read_bytes()
    assert source.read_bytes() == before
    assert capsys.readouterr().out.splitlines() == [
        f"Звіт записано: {output}",
        "Записів у CSV: 8",
        "Відібрано поїздок: 6",
    ]


def test_bad_csv_returns_2_without_report(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Перевіряє код 2, stderr і відсутність звіту для пошкодженого CSV."""
    source = tmp_path / "bad.csv"
    source.write_text(
        "vehicle,driver,date,kilometers,fuel_liters,trip_type\nVolvo,Іван,2026-09-10,abc,1,cargo\n",
        encoding="utf-8",
    )
    output = tmp_path / "summary.txt"

    assert main([str(source), str(output)]) == 2

    assert "Помилка даних: Рядок 2: поле kilometers" in capsys.readouterr().err
    assert not output.exists()


def test_fuel_need_flag_adds_block(tmp_path: Path) -> None:
    """Перевіряє, що --fuel-need додає до звіту потребу в пальному за авто."""
    output = tmp_path / "summary.txt"

    assert main(["--fuel-need", str(DATA / "input.csv"), str(output)]) == 0

    assert output.read_bytes() == (DATA / "expected_report_fuel_need.txt").read_bytes()


def test_invalid_sample_returns_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Перевіряє помилковий рядок data/invalid.csv: код 2, номер рядка, звіту немає."""
    output = tmp_path / "summary.txt"

    assert main([str(DATA / "invalid.csv"), str(output)]) == 2

    assert "Помилка даних: Рядок 3: поле kilometers" in capsys.readouterr().err
    assert not output.exists()


@pytest.mark.parametrize("alias", ["same", "dots"])
def test_output_must_differ_from_input(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], alias: str
) -> None:
    """Перевіряє той самий шлях і шлях через .. до вхідного CSV."""
    source = copy_input(tmp_path)
    before = source.read_bytes()
    output = source if alias == "same" else tmp_path / ".." / tmp_path.name / "input.csv"

    assert main([str(source), str(output)]) == 2

    assert "має відрізнятися від вхідного CSV" in capsys.readouterr().err
    assert source.read_bytes() == before


def test_output_symlink_to_input_is_rejected(tmp_path: Path) -> None:
    """Перевіряє symlink на вхідний CSV як вихідний шлях."""
    source = copy_input(tmp_path)
    before = source.read_bytes()
    link = tmp_path / "link.txt"
    try:
        link.symlink_to(source)
    except OSError:
        pytest.skip("symlink недоступний у цій системі")

    assert main([str(source), str(link)]) == 2
    assert source.read_bytes() == before


def test_version_matches_pyproject(capsys: pytest.CaptureFixture[str]) -> None:
    """Перевіряє, що --version збігається з версією в pyproject.toml."""
    with pytest.raises(SystemExit) as info:
        main(["--version"])

    assert info.value.code == 0
    assert capsys.readouterr().out.strip() == f"kzp-labs {project_version()}"


def test_version_without_metadata(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Перевіряє версію з pyproject.toml, коли пакет не встановлено."""

    def missing(name: str) -> str:
        raise metadata.PackageNotFoundError(name)

    monkeypatch.setattr(cli.metadata, "version", missing)

    with pytest.raises(SystemExit):
        main(["--version"])

    assert capsys.readouterr().out.strip() == f"kzp-labs {project_version()}"


def test_help_returns_0(capsys: pytest.CaptureFixture[str]) -> None:
    """Перевіряє довідку CLI."""
    with pytest.raises(SystemExit) as info:
        main(["--help"])

    assert info.value.code == 0
    out = capsys.readouterr().out
    assert "input_csv" in out
    assert "--fuel-need" in out


@pytest.mark.parametrize("argv", [[], ["data/input.csv"]])
def test_missing_arguments_return_2(argv: list[str]) -> None:
    """Перевіряє помилку argparse без потрібних аргументів."""
    with pytest.raises(SystemExit) as info:
        main(argv)

    assert info.value.code == 2
