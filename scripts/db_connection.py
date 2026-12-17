import os
from pathlib import Path

import psycopg2
from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


def get_connection():
    password = os.getenv("NYC_311_DB_PASSWORD")

    if not password:
        raise RuntimeError(
            "PostgreSQL password is not configured. Add "
            "NYC_311_DB_PASSWORD to the project .env file."
        )

    connection = psycopg2.connect(
        host="localhost",
        database="nyc_311_analytics",
        user="postgres",
        password=password,
        port=5432
    )

    return connection
