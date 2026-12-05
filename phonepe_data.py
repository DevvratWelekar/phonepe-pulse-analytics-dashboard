"""Load and normalize the public PhonePe Pulse JSON dataset."""

from __future__ import annotations

import json
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


RAW_BASE_URL = "https://raw.githubusercontent.com/PhonePe/pulse/master"
DATA_CACHE_DIR = Path(__file__).parent / "data" / "cache"
YEARS = range(2018, 2025)
QUARTERS = range(1, 5)
CACHE_TTL_SECONDS = 24 * 60 * 60


class DataSourceError(RuntimeError):
    """Raised when the public PhonePe Pulse source cannot be loaded."""


def normalize_state_name(name: str) -> str:
    """Convert dataset state labels into stable, comparable slugs."""
    normalized = re.sub(r"[^a-z0-9]+", "-", name.lower().replace("&", "and")).strip("-")
    aliases = {
        "orissa": "odisha",
        "uttaranchal": "uttarakhand",
    }
    return aliases.get(normalized, normalized)


def growth_rate(current: float, previous: float) -> float | None:
    """Return percent growth, or None when a meaningful baseline is unavailable."""
    if previous <= 0:
        return None
    return (current / previous - 1) * 100


def sum_metric(records: list[dict[str, Any]], metric: str) -> float:
    return float(sum(float(record.get(metric, 0) or 0) for record in records))


def parse_transaction_aggregate(
    payload: dict[str, Any], year: int, quarter: int
) -> list[dict[str, Any]]:
    """Extract country-level transaction counts and values by payment category."""
    records = []
    for item in (payload.get("data") or {}).get("transactionData") or []:
        total = next(
            (
                instrument
                for instrument in item.get("paymentInstruments") or []
                if instrument.get("type") == "TOTAL"
            ),
            {},
        )
        records.append(
            {
                "year": year,
                "quarter": quarter,
                "category": item.get("name", "Unknown"),
                "transaction_count": int(total.get("count", 0)),
                "transaction_value": float(total.get("amount", 0)),
            }
        )
    return records


def parse_user_aggregate(
    payload: dict[str, Any], year: int, quarter: int
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Extract national user totals and optional device-brand distribution."""
    data = payload.get("data") or {}
    totals = data.get("aggregated") or {}
    country_record = {
        "year": year,
        "quarter": quarter,
        "registered_users": int(totals.get("registeredUsers", 0)),
        "app_opens": int(totals.get("appOpens", 0)),
    }
    devices = [
        {
            "year": year,
            "quarter": quarter,
            "brand": item.get("brand", "Unknown"),
            "user_count": int(item.get("count", 0)),
            "share": float(item.get("percentage", 0)),
        }
        for item in data.get("usersByDevice") or []
    ]
    return country_record, devices


def parse_state_transactions(
    payload: dict[str, Any], year: int, quarter: int
) -> list[dict[str, Any]]:
    """Extract state transaction metrics from the PhonePe map dataset."""
    records = []
    for item in (payload.get("data") or {}).get("hoverDataList") or []:
        metric = next(
            (
                value
                for value in item.get("metric") or []
                if value.get("type") == "TOTAL"
            ),
            {},
        )
        records.append(
            {
                "year": year,
                "quarter": quarter,
                "state": normalize_state_name(item.get("name", "")),
                "transaction_count": int(metric.get("count", 0)),
                "transaction_value": float(metric.get("amount", 0)),
            }
        )
    return records


def parse_state_users(
    payload: dict[str, Any], year: int, quarter: int
) -> list[dict[str, Any]]:
    """Extract state registrations and app opens from the PhonePe map dataset."""
    records = []
    for name, metrics in (
        (payload.get("data") or {}).get("hoverData") or {}
    ).items():
        records.append(
            {
                "year": year,
                "quarter": quarter,
                "state": normalize_state_name(name),
                "registered_users": int(metrics.get("registeredUsers", 0)),
                "app_opens": int(metrics.get("appOpens", 0)),
            }
        )
    return records


def _read_json(relative_path: str) -> dict[str, Any] | None:
    cache_path = DATA_CACHE_DIR / relative_path
    if cache_path.exists():
        age_seconds = time.time() - cache_path.stat().st_mtime
        if age_seconds < CACHE_TTL_SECONDS:
            try:
                cached = json.loads(cache_path.read_text(encoding="utf-8"))
                if isinstance(cached, dict):
                    return cached
                raise DataSourceError(f"Unexpected JSON structure at {relative_path}.")
            except json.JSONDecodeError as exc:
                raise DataSourceError(f"Cached data is invalid: {relative_path}.") from exc

    url = f"{RAW_BASE_URL}/{relative_path}"
    request = Request(url, headers={"User-Agent": "PhonePe-Pulse-Visualization/1.0"})
    try:
        with urlopen(request, timeout=25) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        if exc.code == 404:
            return None
        raise DataSourceError(
            f"PhonePe Pulse returned HTTP {exc.code} for {relative_path}."
        ) from exc
    except (URLError, TimeoutError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise DataSourceError(
            f"Could not load {relative_path} from the PhonePe Pulse GitHub repository: {exc}"
        ) from exc

    if not isinstance(payload, dict):
        raise DataSourceError(f"Unexpected JSON structure at {relative_path}.")

    cache_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = cache_path.with_suffix(".tmp")
    temporary_path.write_text(json.dumps(payload), encoding="utf-8")
    temporary_path.replace(cache_path)
    return payload


def load_pulse_data() -> dict[str, list[dict[str, Any]]]:
    """Load national and state metrics for every quarter present in the source."""
    requests: list[tuple[int, int, str, str]] = []
    for year in YEARS:
        for quarter in QUARTERS:
            suffix = f"{year}/{quarter}.json"
            requests.extend(
                [
                    (
                        year,
                        quarter,
                        "transactions",
                        f"data/aggregated/transaction/country/india/{suffix}",
                    ),
                    (
                        year,
                        quarter,
                        "users",
                        f"data/aggregated/user/country/india/{suffix}",
                    ),
                    (
                        year,
                        quarter,
                        "state_transactions",
                        f"data/map/transaction/hover/country/india/{suffix}",
                    ),
                    (
                        year,
                        quarter,
                        "state_users",
                        f"data/map/user/hover/country/india/{suffix}",
                    ),
                ]
            )

    data: dict[str, list[dict[str, Any]]] = {
        "transactions": [],
        "users": [],
        "devices": [],
        "state_transactions": [],
        "state_users": [],
    }
    with ThreadPoolExecutor(max_workers=12) as executor:
        futures = {
            executor.submit(_read_json, path): (year, quarter, kind)
            for year, quarter, kind, path in requests
        }
        for future in as_completed(futures):
            year, quarter, kind = futures[future]
            payload = future.result()
            if payload is None:
                continue
            if kind == "transactions":
                data["transactions"].extend(
                    parse_transaction_aggregate(payload, year, quarter)
                )
            elif kind == "users":
                country_record, device_records = parse_user_aggregate(
                    payload, year, quarter
                )
                data["users"].append(country_record)
                data["devices"].extend(device_records)
            elif kind == "state_transactions":
                data["state_transactions"].extend(
                    parse_state_transactions(payload, year, quarter)
                )
            elif kind == "state_users":
                data["state_users"].extend(
                    parse_state_users(payload, year, quarter)
                )

    if any(not data[key] for key in ("transactions", "users", "state_transactions", "state_users")):
        raise DataSourceError(
            "The PhonePe Pulse source returned incomplete data. Check your internet "
            "connection and try again."
        )

    for records in data.values():
        records.sort(key=lambda row: (row["year"], row["quarter"]))
    return data
