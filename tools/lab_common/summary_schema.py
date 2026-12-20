"""The shape of a case's results/summary.json, and how to read one safely.

Every case in the lab writes one summary.json. The website reads these files
at build time, so no number is ever typed by hand into a page.
"""

from __future__ import annotations

import datetime
import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, ValidationError, model_validator


class SummaryError(Exception):
    """A summary file could not be read, in plain English."""

    def __init__(self, path: Path, message: str) -> None:
        self.path = Path(path)
        self.message = message
        super().__init__(f"{self.path}: {message}")

    def __str__(self) -> str:
        return f"{self.path}: {self.message}"


class Headline(BaseModel):
    model_config = ConfigDict(extra="forbid")

    value: str | None = None
    label: str


class RunInfo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    date: datetime.date | None = None
    command: str | None = None
    models: list[str] = []
    settings: dict[str, str] = {}


class Bar(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str
    value: float
    group: Literal["before", "after"] | None = None


class DataTable(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str
    columns: list[str]
    rows: list[list[str | int | float]]

    @model_validator(mode="after")
    def every_row_matches_the_columns(self) -> "DataTable":
        wanted = len(self.columns)
        for number, row in enumerate(self.rows, start=1):
            if len(row) != wanted:
                raise ValueError(
                    f"row {number} has {len(row)} values "
                    f"but the table has {wanted} columns"
                )
        return self


class CaseSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str
    version: str
    status: Literal["coming-next", "in-progress", "live"]
    headline: Headline
    run: RunInfo
    bars: list[Bar] = []
    tables: list[DataTable] = []

    @model_validator(mode="after")
    def a_live_case_shows_real_numbers(self) -> "CaseSummary":
        if self.status != "live":
            return self
        missing = []
        if self.headline.value is None:
            missing.append("headline.value")
        if self.run.date is None:
            missing.append("run.date")
        if self.run.command is None:
            missing.append("run.command")
        if missing:
            raise ValueError(
                "a case with status 'live' needs " + ", ".join(missing)
            )
        return self


def _plain_errors(error: ValidationError) -> str:
    parts = []
    for item in error.errors():
        where = ".".join(str(piece) for piece in item["loc"])
        message = item["msg"]
        parts.append(f"{where}: {message}" if where else message)
    return "; ".join(parts)


def load_summary(path: Path) -> CaseSummary:
    """Read one summary.json. Raises SummaryError with a readable message."""
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as problem:
        raise SummaryError(path, f"the file could not be read: {problem}") from None
    try:
        data = json.loads(text)
    except json.JSONDecodeError as problem:
        raise SummaryError(
            path, f"the file is not valid JSON ({problem.msg}, line {problem.lineno})"
        ) from None
    try:
        return CaseSummary.model_validate(data)
    except ValidationError as problem:
        raise SummaryError(path, _plain_errors(problem)) from None
