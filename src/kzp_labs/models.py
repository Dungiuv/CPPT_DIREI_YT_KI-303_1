"""Предметна модель автопарку: поїздки, їхні підтипи, спільний протокол і підсумок."""

import datetime
import math
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import ClassVar, Protocol


class FuelTrip(Protocol):
    """Контракт поїздки, з яким працює analysis: поля й потреба в пальному."""

    @property
    def vehicle(self) -> str:
        """Повертає назву авто."""
        ...

    @property
    def driver(self) -> str:
        """Повертає водія."""
        ...

    @property
    def kilometers(self) -> float:
        """Повертає кілометраж поїздки."""
        ...

    @property
    def fuel_liters(self) -> float:
        """Повертає фактично витрачене пальне, л."""
        ...

    def fuel_need(self) -> float:
        """Повертає потребу в пальному з коефіцієнтом навантаження, л."""
        ...


def _required_text(value: str, field: str) -> str:
    """Повертає текст без пробілів на краях або відхиляє порожнє значення."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"поле {field} не може бути порожнім")
    return value.strip()


def _non_negative_number(value: float, field: str) -> float:
    """Перевіряє скінченне невід'ємне число; bool не вважається числом."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"поле {field} має бути числом")
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"поле {field} має бути скінченним невід'ємним числом")
    return float(value)


class Trip(ABC):
    """Базова поїздка: спільний перевірений стан і контракт fuel_need()."""

    KIND: ClassVar[str]
    LABEL: ClassVar[str]

    def __init__(
        self,
        vehicle: str,
        driver: str,
        date: datetime.date,
        kilometers: float,
        fuel_liters: float,
    ) -> None:
        """Створює поїздку; числа перевіряють ті самі setter-и, що й під час зміни."""
        self._vehicle = _required_text(vehicle, "vehicle")
        self._driver = _required_text(driver, "driver")
        # datetime є підкласом date, але час у полі date не передбачений.
        if isinstance(date, datetime.datetime) or not isinstance(date, datetime.date):
            raise ValueError("поле date має бути датою")
        self._date = date
        self.kilometers = kilometers
        self.fuel_liters = fuel_liters

    @property
    def vehicle(self) -> str:
        """Повертає назву авто; змінити її після створення не можна."""
        return self._vehicle

    @property
    def driver(self) -> str:
        """Повертає водія; змінити його після створення не можна."""
        return self._driver

    @property
    def date(self) -> datetime.date:
        """Повертає дату поїздки; змінити її після створення не можна."""
        return self._date

    @property
    def kilometers(self) -> float:
        """Повертає кілометраж поїздки."""
        return self._kilometers

    @kilometers.setter
    def kilometers(self, value: float) -> None:
        """Встановлює скінченний невід'ємний кілометраж."""
        # Значення спершу перевіряється, тому невдала спроба не змінює стан об'єкта.
        self._kilometers = _non_negative_number(value, "kilometers")

    @property
    def fuel_liters(self) -> float:
        """Повертає фактично витрачене пальне, л."""
        return self._fuel_liters

    @fuel_liters.setter
    def fuel_liters(self, value: float) -> None:
        """Встановлює скінченну невід'ємну кількість пального."""
        self._fuel_liters = _non_negative_number(value, "fuel_liters")

    @abstractmethod
    def fuel_need(self) -> float:
        """Повертає базову потребу без навантаження; підтип множить її на свій коефіцієнт."""
        return self.fuel_liters

    def _state(self) -> tuple[datetime.date, str, str, float, float]:
        """Повертає повний стан у порядку природного впорядкування поїздок."""
        return (self.date, self.vehicle, self.driver, self.kilometers, self.fuel_liters)

    def __str__(self) -> str:
        """Повертає короткий опис поїздки для читача."""
        return (
            f"{self.LABEL} поїздка {self.vehicle} ({self.driver}, {self.date.isoformat()}): "
            f"{self.kilometers:.2f} км, {self.fuel_liters:.2f} л"
        )

    def __repr__(self) -> str:
        """Повертає діагностичне подання з назвою підтипу й усіма полями."""
        return (
            f"{type(self).__name__}(vehicle={self.vehicle!r}, driver={self.driver!r}, "
            f"date={self.date!r}, kilometers={self.kilometers!r}, "
            f"fuel_liters={self.fuel_liters!r})"
        )

    def __eq__(self, other: object) -> bool:
        """Порівнює поїздки одного підтипу за повним станом."""
        if not isinstance(other, Trip):
            return NotImplemented
        return type(self) is type(other) and self._state() == other._state()

    # Поїздка змінювана (setter-и), тому не може бути ключем словника чи елементом множини.
    __hash__ = None

    def __lt__(self, other: object) -> bool:
        """Задає хронологічний порядок: дата, потім авто, водій і показники."""
        if not isinstance(other, Trip):
            return NotImplemented
        return self._state() < other._state()


class PassengerTrip(Trip):
    """Пасажирська поїздка з коефіцієнтом навантаження 1.1."""

    KIND = "passenger"
    LABEL = "Пасажирська"
    LOAD_FACTOR = 1.1

    def fuel_need(self) -> float:
        """Повертає потребу в пальному з урахуванням пасажирів і багажу."""
        return super().fuel_need() * self.LOAD_FACTOR


class CargoTrip(Trip):
    """Вантажна поїздка з коефіцієнтом навантаження 1.3."""

    KIND = "cargo"
    LABEL = "Вантажна"
    LOAD_FACTOR = 1.3

    def fuel_need(self) -> float:
        """Повертає потребу в пальному з урахуванням маси вантажу."""
        return super().fuel_need() * self.LOAD_FACTOR


@dataclass(frozen=True)
class ReportSummary:
    """Незмінний підсумок звіту; колекції збережено як tuple і frozenset."""

    source_count: int
    min_kilometers: float
    count: int
    kilometers_by_vehicle: tuple[tuple[str, float], ...]
    drivers: frozenset[str]
    metrics: tuple[tuple[str, float], ...]
    fuel_per_100_km: float
    fuel_need_by_vehicle: tuple[tuple[str, float], ...]

    @property
    def total_fuel_need(self) -> float:
        """Повертає загальну потребу в пальному відібраних поїздок, л."""
        return sum(liters for _, liters in self.fuel_need_by_vehicle)
