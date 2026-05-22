from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass(slots=True)
class TableContract:
    name: str
    raw_file: str
    processed_file: str
    required_columns: list[str]
    unique_key: list[str] = field(default_factory=list)
    duplicate_report_key: list[str] = field(default_factory=list)
    date_columns: list[str] = field(default_factory=list)
    numeric_columns: list[str] = field(default_factory=list)
    positive_columns: list[str] = field(default_factory=list)
    non_negative_columns: list[str] = field(default_factory=list)
    placeholder_checks: dict[str, list[str]] = field(default_factory=dict)
    pii_columns: list[str] = field(default_factory=list)
    raw_to_processed_columns: dict[str, str] = field(default_factory=dict)
    date_order: dict[str, str] = field(default_factory=dict)
    latitude_column: str | None = None
    longitude_column: str | None = None

    @property
    def key_columns(self) -> list[str]:
        if self.unique_key:
            return self.unique_key
        return self.duplicate_report_key


@dataclass(slots=True)
class ValidationContracts:
    tables: dict[str, TableContract]
    pii_policy: dict[str, Any]


def _build_table_contract(name: str, raw: dict[str, Any]) -> TableContract:
    return TableContract(
        name=name,
        raw_file=raw["raw_file"],
        processed_file=raw["processed_file"],
        required_columns=list(raw.get("required_columns", [])),
        unique_key=list(raw.get("unique_key", [])),
        duplicate_report_key=list(raw.get("duplicate_report_key", [])),
        date_columns=list(raw.get("date_columns", [])),
        numeric_columns=list(raw.get("numeric_columns", [])),
        positive_columns=list(raw.get("positive_columns", [])),
        non_negative_columns=list(raw.get("non_negative_columns", [])),
        placeholder_checks={
            str(key): list(value) for key, value in raw.get("placeholder_checks", {}).items()
        },
        pii_columns=list(raw.get("pii_columns", [])),
        raw_to_processed_columns=dict(raw.get("raw_to_processed_columns", {})),
        date_order=dict(raw.get("date_order", {})),
        latitude_column=raw.get("latitude_column"),
        longitude_column=raw.get("longitude_column"),
    )


def load_validation_contracts(config_path: Path) -> ValidationContracts:
    with config_path.open("r", encoding="utf-8") as handle:
        payload = yaml.safe_load(handle) or {}

    tables = {
        name: _build_table_contract(name, raw_contract)
        for name, raw_contract in (payload.get("tables") or {}).items()
    }
    return ValidationContracts(tables=tables, pii_policy=dict(payload.get("pii_policy", {})))
