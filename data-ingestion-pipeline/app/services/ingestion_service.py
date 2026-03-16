from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Any, Dict, List, Optional

import dlt
import requests


@dataclass(frozen=True)
class IngestResult:
    records_processed: int


def _parse_date(value: Any) -> Optional[date]:
    if not value or not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _parse_datetime(value: Any) -> Optional[datetime]:
    if not value or not isinstance(value, str):
        return None
    try:
        if value.endswith("Z"):
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def fetch_customers(mock_base_url: str, page: int = 1, limit: int = 100) -> List[Dict[str, Any]]:
    response = requests.get(
        f"{mock_base_url}/customers",
        params={"page": page, "limit": limit},
        timeout=5,
    )
    response.raise_for_status()

    payload = response.json()
    raw_customers = payload.get("data", [])
    if not isinstance(raw_customers, list):
        raise ValueError("Unexpected response format from mock-customer-server")

    customers: List[Dict[str, Any]] = []
    for c in raw_customers:
        customers.append(
            {
                "customer_id": str(c.get("customer_id")),
                "first_name": c.get("first_name"),
                "last_name": c.get("last_name"),
                "email": c.get("email"),
                "phone": c.get("phone"),
                "address": c.get("address"),
                "date_of_birth": _parse_date(c.get("date_of_birth")),
                "account_balance": c.get("account_balance"),
                "created_at": _parse_datetime(c.get("created_at")),
            }
        )

    return customers


def upsert_customers_with_dlt(db_url: str, customers: List[Dict[str, Any]]) -> None:
    pipeline = dlt.pipeline(
        pipeline_name="customers_ingestion",
        destination=dlt.destinations.postgres(credentials=db_url),
        dataset_name="public",
    )

    pipeline.run(
        customers,
        table_name="customers",
        write_disposition="merge",
        primary_key="customer_id",
    )


def ingest_customers(db_url: str, mock_base_url: str) -> IngestResult:
    customers = fetch_customers(mock_base_url=mock_base_url, page=1, limit=100)
    upsert_customers_with_dlt(db_url=db_url, customers=customers)
    return IngestResult(records_processed=len(customers))

