import os


def get_settings() -> dict:
    db_user = os.getenv("DB_USER", "customers_user")
    db_password = os.getenv("DB_PASSWORD", "customers_password")
    db_host = os.getenv("DB_HOST", "postgres")
    db_port = os.getenv("DB_PORT", "5432")
    db_name = os.getenv("DB_NAME", "customers_db")

    return {
        "DB_URL": f"postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}",
        "MOCK_CUSTOMER_BASE_URL": os.getenv("MOCK_CUSTOMER_BASE_URL", "http://host.docker.internal:5000"),
    }

