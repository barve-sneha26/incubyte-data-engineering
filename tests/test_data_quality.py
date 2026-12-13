from pathlib import Path

import pytest

from src.sql_executor import execute_sql_file


BASE_DIR = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def dq_results(snowflake_conn):
    """Execute DQ checks and retrieve results for the current run."""

    execute_sql_file(
        snowflake_conn,
        BASE_DIR / "sql" / "06_data_quality.sql",
    )

    with snowflake_conn.cursor() as cursor:

        cursor.execute("""
            SELECT
                CHECK_NAME,
                SEVERITY,
                FAILED_RECORD_COUNT,
                CHECK_STATUS
            FROM INCUBYTE_DB.AUDIT.DATA_QUALITY_RESULTS
            WHERE RUN_ID = $DQ_RUN_ID
        """)

        return {
            name: {
                "severity": severity,
                "failed_count": failed_count,
                "status": status,
            }
            for name, severity, failed_count, status
            in cursor.fetchall()
        }


@pytest.mark.integration
def test_total_data_quality_checks(dq_results):
    assert len(dq_results) == 11


@pytest.mark.integration
def test_no_critical_failures(dq_results):

    failures = [
        name
        for name, result in dq_results.items()
        if result["severity"] == "ERROR"
        and result["status"] == "FAIL"
    ]

    assert not failures, f"Critical failures: {failures}"


@pytest.mark.integration
@pytest.mark.parametrize(
    "check_name",
    [
        "MANDATORY_MEMBER_ATTRIBUTES",
        "DUPLICATE_MEMBER_IDS",
        "MEMBER_SOURCE_RECONCILIATION",
        "INCORRECT_COUNTRY_ROUTING",
        "DUPLICATE_MEMBERS_ACROSS_COUNTRIES",
        "COUNTRY_TARGET_RECONCILIATION",
        "INVALID_MEMBER_AGE",
        "INVALID_STALE_MEMBER_FLAG",
        "DUPLICATE_REDEMPTION_TRANSACTIONS",
        "UNMATCHED_REDEMPTION_MEMBERS",
    ],
)
def test_individual_data_quality_checks(dq_results, check_name):

    result = dq_results[check_name]

    assert result["status"] == "PASS"
    assert result["failed_count"] == 0


@pytest.mark.integration
def test_duplicate_member_name_warning(dq_results):

    result = dq_results["DUPLICATE_MEMBER_NAMES"]

    assert result["severity"] == "WARNING"
    assert result["status"] == "FAIL"
    assert result["failed_count"] == 1


@pytest.mark.integration
def test_data_quality_audit_metadata(cursor):

    cursor.execute("""
        SELECT COUNT(*)
        FROM INCUBYTE_DB.AUDIT.DATA_QUALITY_RESULTS
        WHERE RUN_ID IS NULL
           OR CHECK_NAME IS NULL
           OR CHECK_TIMESTAMP IS NULL
           OR CHECK_STATUS IS NULL
           OR SEVERITY IS NULL
    """)

    assert cursor.fetchone()[0] == 0


@pytest.mark.integration
def test_data_quality_status_consistency(dq_results):

    for name, result in dq_results.items():

        expected_status = (
            "PASS"
            if result["failed_count"] == 0
            else "FAIL"
        )

        assert result["status"] == expected_status, name