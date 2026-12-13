from pathlib import Path
from uuid import uuid4

import pytest


BASE_DIR = Path(__file__).resolve().parent.parent


@pytest.fixture
def redemption_test_db(snowflake_conn):

    db = f"INCUBYTE_TEST_{uuid4().hex[:12].upper()}"

    with snowflake_conn.cursor() as cursor:

        cursor.execute(f"CREATE DATABASE {db}")

        try:
            for schema in ["RAW", "STAGING", "TARGET", "AUDIT"]:
                cursor.execute(f"CREATE SCHEMA {db}.{schema}")

            for table in [
                "RAW.RAW_REDEMPTION",
                "STAGING.STG_REDEMPTION",
                "TARGET.MEMBER_LATEST",
            ]:
                cursor.execute(f"""
                    CREATE TABLE {db}.{table}
                    LIKE INCUBYTE_DB.{table}
                """)

            yield db

        finally:
            snowflake_conn.rollback()

            cursor.execute("USE DATABASE INCUBYTE_DB")
            cursor.execute("USE SCHEMA RAW")

            cursor.execute(f"DROP DATABASE IF EXISTS {db}")


def execute_redemption_script(conn, db):

    script = (
        BASE_DIR / "sql" / "05_redemption_flatten.sql"
    ).read_text()

    script = script.replace("INCUBYTE_DB", db)

    for cursor in conn.execute_string(script):
        cursor.close()


def insert_redemption(cursor, db, payload, filename):

    cursor.execute(f"""
        INSERT INTO {db}.RAW.RAW_REDEMPTION (
            PAYLOAD,
            SOURCE_FILE_NAME,
            SOURCE_FILE_ROW_NUMBER,
            LOAD_TIMESTAMP
        )
        SELECT
            PARSE_JSON(%s),
            %s,
            1,
            CURRENT_TIMESTAMP()
    """, (payload, filename))


import json


@pytest.mark.integration
@pytest.mark.parametrize(
    "invalid_attributes",
    [
        {"miles_redeemed": -100},
        {"miles_redeemed": 0},
        {"miles_redeemed": None},
        {"miles_redeemed": "invalid"},
        {"txn_id": None},
        {"txn_date": "20241301"},
        {"txn_date": "20240120"},
        {"partner": None},
        {"status": None},
    ],
)
def test_invalid_redemption(
    snowflake_conn,
    redemption_test_db,
    invalid_attributes,
):

    db = redemption_test_db

    transaction = {
        "txn_id": "TEST_RX001",
        "txn_date": "20240110",
        "partner": "AeroLink",
        "miles_redeemed": 1000,
        "status": "COMPLETED",
    }

    transaction.update(invalid_attributes)

    payload = json.dumps({
        "member_id": "TEST_001",
        "feed_date": "20240115",
        "redemptions": [transaction],
    })

    with snowflake_conn.cursor() as cursor:

        insert_redemption(
            cursor, db, payload, "invalid_test.json"
        )

        execute_redemption_script(snowflake_conn, db)

        cursor.execute(f"""
            SELECT COUNT(*)
            FROM {db}.AUDIT.REJECTED_REDEMPTION
        """)

        assert cursor.fetchone()[0] == 1

        cursor.execute(f"""
            SELECT COUNT(*)
            FROM {db}.STAGING.STG_REDEMPTION
        """)

        assert cursor.fetchone()[0] == 0

@pytest.mark.integration
def test_redemption_status_update(
    snowflake_conn,
    redemption_test_db,
):

    db = redemption_test_db

    payload = {
        "member_id": "TEST_001",
        "feed_date": "20240115",
        "redemptions": [
            {
                "txn_id": "TEST_RX001",
                "txn_date": "20240110",
                "partner": "AeroLink",
                "miles_redeemed": 1000,
                "status": "PENDING",
            }
        ],
    }

    with snowflake_conn.cursor() as cursor:

        insert_redemption(
            cursor, db, json.dumps(payload), "day1.json"
        )

        execute_redemption_script(snowflake_conn, db)

        cursor.execute(f"""
            SELECT STATUS
            FROM {db}.STAGING.STG_REDEMPTION
        """)

        assert cursor.fetchall() == [("PENDING",)]

        # Receive an updated transaction in the next feed.

        payload["feed_date"] = "20240116"
        payload["redemptions"][0]["status"] = "COMPLETED"

        insert_redemption(
            cursor, db, json.dumps(payload), "day2.json"
        )

        execute_redemption_script(snowflake_conn, db)

        cursor.execute(f"""
            SELECT TXN_ID, STATUS, MILES_REDEEMED
            FROM {db}.STAGING.STG_REDEMPTION
        """)

        assert cursor.fetchall() == [
            ("TEST_RX001", "COMPLETED", 1000)
        ] 