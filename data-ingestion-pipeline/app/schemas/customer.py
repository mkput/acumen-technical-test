from __future__ import annotations

from typing import List, Optional
from datetime import date, datetime

from pydantic import BaseModel


class CustomerOut(BaseModel):
    customer_id: str
    first_name: str
    last_name: str
    email: str
    phone: Optional[str] = None
    address: Optional[str] = None
    date_of_birth: Optional[date] = None
    account_balance: Optional[float] = None
    created_at: Optional[datetime] = None


class CustomerResponse(BaseModel):
    status: str = "success"
    data: CustomerOut


class PaginatedCustomersOut(BaseModel):
    data: List[CustomerOut]
    page: int
    limit: int
    total: int
    total_pages: int


class IngestResponse(BaseModel):
    status: str = "success"
    message: str
    records_processed: int

