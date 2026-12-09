"""Chronological month identification for spreadsheet files."""

import re
import unicodedata
from pathlib import Path

MONTHS = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)

ALIASES = (
    ("january", "janeiro", "jan"),
    ("february", "fevereiro", "feb", "fev"),
    ("march", "marco", "mar"),
    ("april", "abril", "apr", "abr"),
    ("may", "maio", "mai"),
    ("june", "junho", "jun"),
    ("july", "julho", "jul"),
    ("august", "agosto", "aug", "ago"),
    ("september", "setembro", "sep", "set"),
    ("october", "outubro", "oct", "out"),
    ("november", "novembro", "nov"),
    ("december", "dezembro", "dec", "dez"),
)


def normalized_stem(filename: str) -> str:
    raw = str(filename).replace("\\", "/").split("/")[-1]
    stem = Path(raw).stem
    stem = re.sub(r"^\d{3}_", "", stem)
    normalized = unicodedata.normalize("NFKD", stem)
    return normalized.encode("ascii", "ignore").decode().lower()


def month_index(filename: str) -> int | None:
    stem = normalized_stem(filename)
    tokens = re.findall(r"[a-z]+", stem)

    for index, aliases in enumerate(ALIASES):
        if any(alias in tokens for alias in aliases):
            return index

    date_match = re.search(
        r"(?:^|[^0-9])20[0-9]{2}[-_](0[1-9]|1[0-2])"
        r"(?:[^0-9]|$)",
        stem,
    )

    if date_match:
        return int(date_match.group(1)) - 1

    return None


def display_name(filename: str) -> str:
    index = month_index(filename)

    if index is not None:
        return MONTHS[index]

    stem = normalized_stem(filename)
    tokens = set(re.findall(r"[a-z]+", stem))

    if {"qualidade", "problemas"}.issubset(tokens):
        return "Quality Issues"

    readable = re.sub(r"[_-]+", " ", stem).strip()
    return readable.title() or "Untitled"


def month_sort_key(filename: str) -> tuple[int, str]:
    index = month_index(filename)
    return (
        12 if index is None else index,
        display_name(filename).casefold(),
    )


def calendar_groups(files: list[tuple[str, bytes]]) -> list[dict]:
    groups = []

    for index, month in enumerate(MONTHS):
        matches = [
            (name, content) for name, content in files if month_index(name) == index
        ]

        groups.append(
            {
                "month": month,
                "files": matches,
                "count": len(matches),
                "ready": bool(matches),
            }
        )

    return groups
