from pathlib import Path

import pytest

from src.sql_executor import execute_sql_file


BASE_DIR = Path(__file__).resolve().parent.parent


@pytest.mark.integration
def test_country_distribution(cursor):

    expected_counts = {
        "USA": 4,
        "IND": 4,
        "AUS": 3,
        "CAN": 1,
        "PHL": 1,
        "UNASSIGNED": 0,
    }

    for country, expected_count in expected_counts.items():

        cursor.execute(f"""
            SELECT COUNT(*)
            FROM INCUBYTE_DB.TARGET.MEMBER_{country}
        """)

        assert cursor.fetchone()[0] == expected_count


@pytest.mark.integration
def test_latest_member_uniqueness(cursor):

    cursor.execute("""
        SELECT COUNT(*) - COUNT(DISTINCT MEMBER_ID)
        FROM INCUBYTE_DB.TARGET.MEMBER_LATEST
    """)

    assert cursor.fetchone()[0] == 0


@pytest.mark.integration
def test_country_migration(snowflake_conn):

    tables = [
        "TARGET.MEMBER_LATEST",
        "TARGET.MEMBER_USA",
        "TARGET.MEMBER_IND",
        "TARGET.MEMBER_AUS",
        "TARGET.MEMBER_CAN",
        "TARGET.MEMBER_PHL",
        "TARGET.MEMBER_UNASSIGNED",
        "STAGING.STG_MEMBER",
    ]

    created_tables = []

    with snowflake_conn.cursor() as cursor:

        try:

            # Create session-specific temporary tables.
            # These shadow the permanent tables.

            for table in tables:

                cursor.execute(f"""
                    CREATE TEMPORARY TABLE
                        INCUBYTE_DB.{table}
                    LIKE INCUBYTE_DB.{table}
                """)

                created_tables.append(table)

            # Initial member profile: India

            cursor.execute("""
                INSERT INTO INCUBYTE_DB.STAGING.STG_MEMBER (
                    MEMBER_NAME,
                    MEMBER_ID,
                    ENROLLMENT_DATE,
                    COUNTRY,
                    SOURCE_FILE_NAME,
                    SOURCE_FILE_ROW_NUMBER,
                    LOAD_TIMESTAMP,
                    PROCESSING_DATE,
                    ORIGINAL_MEMBER_ID,
                    SOURCE_SYSTEM
                )
                VALUES (
                    'Test Member',
                    'TEST_001',
                    '2020-01-01',
                    'IND',
                    'test_day1.txt',
                    1,
                    '2026-01-01 10:00:00',
                    CURRENT_DATE(),
                    'TEST_001',
                    'DAILY_FEED'
                )
            """)

            execute_sql_file(
                snowflake_conn,
                BASE_DIR / "sql" / "04_country_tables.sql",
            )

            cursor.execute("""
                SELECT COUNT(*)
                FROM INCUBYTE_DB.TARGET.MEMBER_IND
                WHERE MEMBER_ID = 'TEST_001'
            """)

            assert cursor.fetchone()[0] == 1

            # Updated member profile: USA

            cursor.execute("""
                INSERT INTO INCUBYTE_DB.STAGING.STG_MEMBER (
                    MEMBER_NAME,
                    MEMBER_ID,
                    ENROLLMENT_DATE,
                    COUNTRY,
                    SOURCE_FILE_NAME,
                    SOURCE_FILE_ROW_NUMBER,
                    LOAD_TIMESTAMP,
                    PROCESSING_DATE,
                    ORIGINAL_MEMBER_ID,
                    SOURCE_SYSTEM
                )
                VALUES (
                    'Test Member',
                    'TEST_001',
                    '2020-01-01',
                    'USA',
                    'test_day2.txt',
                    1,
                    '2026-01-02 10:00:00',
                    CURRENT_DATE(),
                    'TEST_001',
                    'DAILY_FEED'
                )
            """)

            execute_sql_file(
                snowflake_conn,
                BASE_DIR / "sql" / "04_country_tables.sql",
            )

            # Verify latest country

            cursor.execute("""
                SELECT COUNTRY
                FROM INCUBYTE_DB.TARGET.MEMBER_LATEST
                WHERE MEMBER_ID = 'TEST_001'
            """)

            assert cursor.fetchall() == [("USA",)]

            # Verify removal from previous country

            cursor.execute("""
                SELECT COUNT(*)
                FROM INCUBYTE_DB.TARGET.MEMBER_IND
                WHERE MEMBER_ID = 'TEST_001'
            """)

            assert cursor.fetchone()[0] == 0

            # Verify insertion into new country

            cursor.execute("""
                SELECT COUNT(*)
                FROM INCUBYTE_DB.TARGET.MEMBER_USA
                WHERE MEMBER_ID = 'TEST_001'
            """)

            assert cursor.fetchone()[0] == 1

        finally:

            snowflake_conn.rollback()

            # Remove only successfully created temporary tables.

            for table in reversed(created_tables):

                cursor.execute(f"""
                    DROP TABLE INCUBYTE_DB.{table}
                """)