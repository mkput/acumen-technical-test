from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import requests

from app.core.config import get_settings
from app.db.session import get_db
from app.models.customer import Customer
from app.schemas.customer import CustomerOut, CustomerResponse, IngestResponse, PaginatedCustomersOut
from app.services.ingestion_service import ingest_customers


router = APIRouter(tags=["customers"])


@router.post("/api/ingest", response_model=IngestResponse)
def post_customers():
    settings = get_settings()
    try:
        result = ingest_customers(
            db_url=settings["DB_URL"],
            mock_base_url=settings["MOCK_CUSTOMER_BASE_URL"],
        )
    except requests.RequestException as e:
        raise HTTPException(status_code=502, detail=f"Failed to call mock-customer-server: {e}")
    except ValueError as e:
        raise HTTPException(status_code=502, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return IngestResponse(
        message="Customers ingested successfully",
        records_processed=result.records_processed,
    )


@router.get("/api/customers", response_model=PaginatedCustomersOut)
def get_customers(page: int = 1, limit: int = 10, db: Session = Depends(get_db)):
    if page < 1:
        page = 1
    if limit < 1:
        limit = 10

    offset = (page - 1) * limit
    total = db.query(Customer).count()
    rows = (
        db.query(Customer)
        .order_by(Customer.customer_id)
        .limit(limit)
        .offset(offset)
        .all()
    )

    data = [
        CustomerOut(
            customer_id=c.customer_id,
            first_name=c.first_name,
            last_name=c.last_name,
            email=c.email,
            phone=c.phone,
            address=c.address,
            date_of_birth=c.date_of_birth,
            account_balance=float(c.account_balance) if c.account_balance is not None else None,
            created_at=c.created_at,
        )
        for c in rows
    ]

    return PaginatedCustomersOut(
        data=data,
        page=page,
        limit=limit,
        total=total,
        total_pages=(total + limit - 1) // limit if limit > 0 else 0,
    )


@router.get("/api/customers/{customer_id}", response_model=CustomerResponse)
def get_customer(customer_id: str, db: Session = Depends(get_db)):
    customer = db.query(Customer).filter(Customer.customer_id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    return CustomerResponse(
        status="success",
        data=CustomerOut(
            customer_id=customer.customer_id,
            first_name=customer.first_name,
            last_name=customer.last_name,
            email=customer.email,
            phone=customer.phone,
            address=customer.address,
            date_of_birth=customer.date_of_birth,
            account_balance=float(customer.account_balance) if customer.account_balance is not None else None,
            created_at=customer.created_at,
        ),
    )

