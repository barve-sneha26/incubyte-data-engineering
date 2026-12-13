from pathlib import Path

from src.snowflake_connection import get_connection
from src.sql_executor import execute_sql_file


BASE_DIR = Path(__file__).resolve().parent.parent
SQL_DIR = BASE_DIR / "sql"


def transform_member_data():
    """Standardize, validate and distribute member records."""

    with get_connection() as conn:
        try:
            scripts = [
                "03_legacy_standardization.sql",
                "03_unified_member_view.sql",
                "03_staging_transform.sql",
                "04_country_tables.sql",
            ]

            for script in scripts:
                execute_sql_file(conn, SQL_DIR / script)

        except Exception:
            conn.rollback()
            raise

    print("Member transformation completed successfully.")


def transform_redemption_data():
    """Flatten, validate and join redemption transactions."""

    with get_connection() as conn:
        try:
            execute_sql_file(
                conn,
                SQL_DIR / "05_redemption_flatten.sql",
            )

        except Exception:
            conn.rollback()
            raise

    print("Redemption transformation completed successfully.")