"""Sentences about the regular services, generated from rows of weekday, time and service."""
import json
from pathlib import Path

from .text import resolve, time_label

LABELS = json.loads((Path(__file__).parent / "labels.json").read_text(encoding="utf-8"))
_AT = {"pl": "o", "en": "at", "uk": "о", "ru": "в", "it": "alle"}


def service_line(row: dict, names: dict, lang: str) -> str:
    """'Wieczernia o 17:00'. `names` maps a service id to its text."""
    return f"{resolve(names[row['service']], lang)} {_AT[lang]} {time_label(row['time'], lang)}"


def day_label(row: dict, lang: str) -> str:
    return LABELS[lang]["days-regular"][row["weekday"]]


def footer_line(row: dict, lang: str) -> str:
    return f"{day_label(row, lang)}: {time_label(row['time'], lang)}"


def by_day(services: list[dict]) -> list[list[dict]]:
    """Rows grouped by weekday, in the order the weekdays first appear."""
    groups: dict[int, list[dict]] = {}
    for row in services:
        groups.setdefault(row["weekday"], []).append(row)
    return list(groups.values())


def _join_pl(parts: list[str]) -> str:
    return " i ".join([", ".join(parts[:-1]), parts[-1]] if len(parts) > 1 else parts)


def _days_pl(services: list[dict]) -> list[str]:
    return [f"{day_label(rows[0], 'pl').lower()} {_join_pl([time_label(r['time'], 'pl') for r in rows])}"
            for rows in by_day(services)]


def short_list_pl(services: list[dict]) -> str:
    return ", ".join(_days_pl(services))


def description_pl(services: list[dict]) -> str:
    if not services:
        return ""
    preposition = "we" if services[0]["weekday"] == 1 else "w"
    return f"nabożeństwa {preposition} {_join_pl(_days_pl(services))}"


def opening_hours(services: list[dict]) -> list[dict]:
    return [{"@type": "OpeningHoursSpecification",
             "dayOfWeek": LABELS["en"]["days"][row["weekday"]], "opens": row["time"]}
            for row in services]
