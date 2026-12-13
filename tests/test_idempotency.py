import pytest

from src.ingestion import ingest_source_files
from src.transformation import (
    transform_member_data,
    transform_redemption_data,
)


TABLES = [
    "RAW.RAW_MEMBER",
    "RAW.RAW_REDEMPTION",
    "RAW.RAW_MEMBER_AUS",
    "RAW.RAW_MEMBER_IND",
    "RAW.RAW_MEMBER_USA",
    "STAGING.STG_MEMBER",
    "STAGING.STG_REDEMPTION",
    "AUDIT.REJECTED_MEMBER",
    "AUDIT.REJECTED_REDEMPTION",
    "TARGET.MEMBER_LATEST",
    "TARGET.MEMBER_USA",
    "TARGET.MEMBER_IND",
    "TARGET.MEMBER_AUS",
    "TARGET.MEMBER_CAN",
    "TARGET.MEMBER_PHL",
    "TARGET.MEMBER_UNASSIGNED",
]


def get_record_counts(cursor, tables):
    """Capture record counts for the specified tables."""

    counts = {}

    for table in tables:
        cursor.execute(f"""
            SELECT COUNT(*)
            FROM INCUBYTE_DB.{table}
        """)

        counts[table] = cursor.fetchone()[0]

    return counts


def get_business_data_snapshot(cursor):
    """Capture business data, excluding processing metadata."""

    snapshots = {}

    for table in TABLES:

        cursor.execute(f"""
            SELECT HASH_AGG(*)
            FROM INCUBYTE_DB.{table}
        """ if table.startswith("RAW.") else f"""
            SELECT HASH_AGG(* EXCLUDE PROCESSING_DATE)
            FROM INCUBYTE_DB.{table}
        """)

        snapshots[table] = cursor.fetchone()[0]

    return snapshots


@pytest.mark.integration
def test_ingestion_idempotency(cursor):

    raw_tables = [
        table for table in TABLES
        if table.startswith("RAW.")
    ]

    before = get_record_counts(cursor, raw_tables)

    ingest_source_files()

    after = get_record_counts(cursor, raw_tables)

    assert before == after


@pytest.mark.integration
def test_member_transformation_idempotency(cursor):

    member_tables = [
        "STAGING.STG_MEMBER",
        "AUDIT.REJECTED_MEMBER",
        "TARGET.MEMBER_LATEST",
        "TARGET.MEMBER_USA",
        "TARGET.MEMBER_IND",
        "TARGET.MEMBER_AUS",
        "TARGET.MEMBER_CAN",
        "TARGET.MEMBER_PHL",
        "TARGET.MEMBER_UNASSIGNED",
    ]

    before = get_record_counts(cursor, member_tables)

    transform_member_data()

    after = get_record_counts(cursor, member_tables)

    assert before == after


@pytest.mark.integration
def test_redemption_transformation_idempotency(cursor):

    redemption_tables = [
        "STAGING.STG_REDEMPTION",
        "AUDIT.REJECTED_REDEMPTION",
    ]

    before = get_record_counts(cursor, redemption_tables)

    transform_redemption_data()

    after = get_record_counts(cursor, redemption_tables)

    assert before == after


@pytest.mark.integration
def test_end_to_end_idempotency(cursor):

    before_counts = get_record_counts(cursor, TABLES)
    before_snapshot = get_business_data_snapshot(cursor)

    ingest_source_files()
    transform_member_data()
    transform_redemption_data()

    after_counts = get_record_counts(cursor, TABLES)
    after_snapshot = get_business_data_snapshot(cursor)

    assert before_counts == after_counts
    assert before_snapshot == after_snapshot