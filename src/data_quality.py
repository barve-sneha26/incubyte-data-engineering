from pathlib import Path

from src.snowflake_connection import get_connection
from src.sql_executor import execute_sql_file


BASE_DIR = Path(__file__).resolve().parent.parent


def run_data_quality_checks():
    """Execute data quality checks and evaluate pipeline status."""

    with get_connection() as conn:

        execute_sql_file(
            conn,
            BASE_DIR / "sql" / "06_data_quality.sql",
        )

        with conn.cursor() as cursor:

            cursor.execute("""
                SELECT
                    COUNT(*) AS TOTAL_CHECKS,

                    COALESCE(COUNT_IF(
                        CHECK_STATUS = 'PASS'
                    ), 0) AS PASSED_CHECKS,

                    COALESCE(COUNT_IF(
                        CHECK_STATUS = 'FAIL'
                        AND SEVERITY = 'ERROR'
                    ), 0) AS CRITICAL_FAILURES,

                    COALESCE(COUNT_IF(
                        CHECK_STATUS = 'FAIL'
                        AND SEVERITY = 'WARNING'
                    ), 0) AS WARNINGS

                FROM INCUBYTE_DB.AUDIT.DATA_QUALITY_RESULTS
                WHERE RUN_ID = $DQ_RUN_ID
            """)

            total, passed, failures, warnings = cursor.fetchone()

    print("\nData Quality Summary")
    print(f"Total checks: {total}")
    print(f"Passed checks: {passed}")
    print(f"Critical failures: {failures}")
    print(f"Warnings: {warnings}")

    if total == 0:
        raise RuntimeError("No data quality checks were recorded.")

    if failures > 0:
        raise RuntimeError(
            f"Pipeline failed with {failures} critical DQ failures."
        )

    if warnings > 0:
        print("Data quality checks passed with warnings.")
    else:
        print("All data quality checks passed.")