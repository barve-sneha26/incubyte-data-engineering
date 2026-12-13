from pathlib import Path

from src.snowflake_connection import get_connection
from src.sql_executor import execute_sql_file


BASE_DIR = Path(__file__).resolve().parent.parent


def transform_member_data():
    """Validate, transform and enrich raw member data."""

    with get_connection() as conn:
        execute_sql_file(
            conn,
            BASE_DIR / "sql" / "03_staging_transform.sql",
        )

    print("Member transformation completed successfully.")