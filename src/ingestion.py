from pathlib import Path

from src.snowflake_connection import get_connection
from src.sql_executor import execute_sql_file 

BASE_DIR = Path(__file__).resolve().parent.parent


def upload_files(conn, directory, stage, extension):
    """Upload source files to a Snowflake internal stage."""

    files = sorted(directory.glob(f"*.{extension}"))

    if not files:
        raise FileNotFoundError(f"No source files found in {directory}")

    with conn.cursor() as cursor:
        for file in files:
            query = f"""
                PUT '{file.resolve().as_uri()}'
                @{stage}
                AUTO_COMPRESS = TRUE
                OVERWRITE = FALSE
            """

            cursor.execute(query)

            print(f"File: {file.name}")
            print(cursor.fetchall())


def ingest_source_files():
    """Upload source files and load them into raw tables."""

    with get_connection() as conn:
        upload_files(
            conn,
            BASE_DIR / "data" / "members",
            "INCUBYTE_DB.RAW.MEMBER_STAGE",
            "txt",
        )

        upload_files(
            conn,
            BASE_DIR / "data" / "redemptions",
            "INCUBYTE_DB.RAW.REDEMPTION_STAGE",
            "json",
        )

        upload_files(
            conn,
            BASE_DIR / "data",
            "INCUBYTE_DB.RAW.COUNTRY_CSV_STAGE",
            "csv",
        )

        execute_sql_file(
            conn,
            BASE_DIR / "sql" / "01_raw_ingestion.sql",
        )

        execute_sql_file(
            conn,
            BASE_DIR / "sql" / "01_legacy_raw_ingestion.sql",
        )

    print("Raw ingestion completed successfully.") 

