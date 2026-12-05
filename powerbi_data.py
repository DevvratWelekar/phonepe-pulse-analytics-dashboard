"""Load the CSV snapshot exported from the PhonePe Power BI model."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from phonepe_data import normalize_state_name


POWERBI_DATA_DIR = Path(__file__).parent / "data" / "powerbi"
POWERBI_TABLES = {
    "transactions": "aggreated_transaction",
    "users": "aggreated_user",
    "insurance": "aggreated_insurance",
    "district_transactions": "map_transaction",
    "district_users": "map_user",
}


class PowerBIDataError(RuntimeError):
    """Raised when the exported Power BI dataset is missing or invalid."""


def _read_table(
    directory: Path,
    filename: str,
    required_columns: set[str],
) -> list[dict[str, str]]:
    path = directory / f"{filename}.csv"
    if not path.is_file():
        raise PowerBIDataError(
            f"Power BI data file is missing: {path}. Open PhonePay.pbix in Power BI "
            "Desktop and run scripts/export_powerbi_data.ps1."
        )

    try:
        with path.open(encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source)
            columns = set(reader.fieldnames or [])
            missing = required_columns - columns
            if missing:
                raise PowerBIDataError(
                    f"Power BI data file {path.name} is missing columns: "
                    f"{', '.join(sorted(missing))}."
                )
            return list(reader)
    except (OSError, UnicodeError, csv.Error) as exc:
        raise PowerBIDataError(f"Could not read Power BI data file {path}: {exc}") from exc


def _to_int(value: str, column: str, filename: str) -> int:
    try:
        return int(float(value))
    except (TypeError, ValueError) as exc:
        raise PowerBIDataError(
            f"Invalid integer in {filename} column {column}: {value!r}."
        ) from exc


def _to_float(value: str, column: str, filename: str) -> float:
    try:
        return float(value)
    except (TypeError, ValueError) as exc:
        raise PowerBIDataError(
            f"Invalid number in {filename} column {column}: {value!r}."
        ) from exc


def _normalize_rows(
    rows: list[dict[str, str]],
    filename: str,
    *,
    quarter_column: str,
    numeric_columns: tuple[str, ...],
    text_columns: tuple[str, ...] = (),
) -> list[dict[str, Any]]:
    normalized = []
    for row in rows:
        item: dict[str, Any] = {
            "state": normalize_state_name(row["State"]),
            "year": _to_int(row["Year"], "Year", filename),
            "quarter": _to_int(row[quarter_column], quarter_column, filename),
        }
        for column in numeric_columns:
            if column.endswith("_count") or column in {
                "count",
                "registered_users",
                "app_opens",
                "insurance_count",
            }:
                item[column] = _to_int(row[column], column, filename)
            else:
                item[column] = _to_float(row[column], column, filename)
        for column in text_columns:
            item[column] = row[column]
        normalized.append(item)
    return normalized


def load_powerbi_data(
    directory: Path = POWERBI_DATA_DIR,
) -> dict[str, list[dict[str, Any]]]:
    """Load and normalize the report's five exported model tables."""
    transaction_filename = POWERBI_TABLES["transactions"]
    user_filename = POWERBI_TABLES["users"]
    insurance_filename = POWERBI_TABLES["insurance"]
    district_transaction_filename = POWERBI_TABLES["district_transactions"]
    district_user_filename = POWERBI_TABLES["district_users"]

    transactions = _normalize_rows(
        _read_table(
            directory,
            transaction_filename,
            {
                "State",
                "Year",
                "Quarter",
                "transaction_name",
                "transaction_count",
                "transaction_amount",
            },
        ),
        transaction_filename,
        quarter_column="Quarter",
        numeric_columns=("transaction_count", "transaction_amount"),
        text_columns=("transaction_name",),
    )
    users = _normalize_rows(
        _read_table(
            directory,
            user_filename,
            {
                "State",
                "Year",
                "Quarter",
                "registered_users",
                "app_opens",
                "brand",
                "count",
                "percentage",
            },
        ),
        user_filename,
        quarter_column="Quarter",
        numeric_columns=("registered_users", "app_opens", "count", "percentage"),
        text_columns=("brand",),
    )
    insurance = _normalize_rows(
        _read_table(
            directory,
            insurance_filename,
            {
                "State",
                "Year",
                "Quarter",
                "name",
                "insurance_count",
                "insurance_amount",
            },
        ),
        insurance_filename,
        quarter_column="Quarter",
        numeric_columns=("insurance_count", "insurance_amount"),
        text_columns=("name",),
    )
    district_transactions = _normalize_rows(
        _read_table(
            directory,
            district_transaction_filename,
            {
                "State",
                "Year",
                "Quater",
                "name",
                "transaction_count",
                "transaction_amount",
            },
        ),
        district_transaction_filename,
        quarter_column="Quater",
        numeric_columns=("transaction_count", "transaction_amount"),
        text_columns=("name",),
    )
    district_users = _normalize_rows(
        _read_table(
            directory,
            district_user_filename,
            {
                "State",
                "Year",
                "Quater",
                "district",
                "registered_users",
                "app_opens",
            },
        ),
        district_user_filename,
        quarter_column="Quater",
        numeric_columns=("registered_users", "app_opens"),
        text_columns=("district",),
    )

    datasets = {
        "transactions": transactions,
        "users": users,
        "insurance": insurance,
        "district_transactions": district_transactions,
        "district_users": district_users,
    }
    if any(not rows for rows in datasets.values()):
        empty_tables = [
            POWERBI_TABLES[key] for key, rows in datasets.items() if not rows
        ]
        raise PowerBIDataError(
            f"Power BI model exports contain no rows for: {', '.join(empty_tables)}."
        )
    return datasets


def deduplicate_user_rows(
    rows: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Collapse repeated state-period totals from the per-device user table."""
    snapshots: dict[tuple[str, int, int], dict[str, Any]] = {}
    for row in rows:
        key = (row["state"], row["year"], row["quarter"])
        snapshot = snapshots.setdefault(
            key,
            {
                "state": row["state"],
                "year": row["year"],
                "quarter": row["quarter"],
                "registered_users": 0,
                "app_opens": 0,
            },
        )
        snapshot["registered_users"] = max(
            snapshot["registered_users"],
            row["registered_users"],
        )
        snapshot["app_opens"] = max(snapshot["app_opens"], row["app_opens"])
    return list(snapshots.values())
