import pytest


@pytest.mark.integration
@pytest.mark.parametrize(
    "table_name, expected_count",
    [
        ("RAW_MEMBER", 5),
        ("RAW_REDEMPTION", 1),
        ("RAW_MEMBER_AUS", 3),
        ("RAW_MEMBER_IND", 3),
        ("RAW_MEMBER_USA", 3),
    ],
)
def test_raw_record_counts(cursor, table_name, expected_count):
    """Verify expected source records are ingested."""

    cursor.execute(f"""
        SELECT COUNT(*)
        FROM INCUBYTE_DB.RAW.{table_name}
    """)

    assert cursor.fetchone()[0] == expected_count


@pytest.mark.integration
@pytest.mark.parametrize(
    "table_name",
    [
        "RAW_MEMBER",
        "RAW_REDEMPTION",
        "RAW_MEMBER_AUS",
        "RAW_MEMBER_IND",
        "RAW_MEMBER_USA",
    ],
)
def test_raw_source_metadata(cursor, table_name):
    """Verify source lineage metadata is populated."""

    cursor.execute(f"""
        SELECT COUNT(*)
        FROM INCUBYTE_DB.RAW.{table_name}
        WHERE SOURCE_FILE_NAME IS NULL
           OR SOURCE_FILE_ROW_NUMBER IS NULL
           OR LOAD_TIMESTAMP IS NULL
    """)

    assert cursor.fetchone()[0] == 0


@pytest.mark.integration
def test_invalid_date_preserved(cursor):
    """Verify malformed dates are preserved in the raw layer."""

    cursor.execute("""
        SELECT DATE_OF_ENROLLMENT
        FROM INCUBYTE_DB.RAW.RAW_MEMBER_AUS
        WHERE UNIQUE_ID = '2'
    """)

    assert cursor.fetchone()[0] == "2021-13-13"


@pytest.mark.integration
def test_missing_dob_preserved(cursor):
    """Verify missing DOB remains NULL."""

    cursor.execute("""
        SELECT DATE_OF_BIRTH
        FROM INCUBYTE_DB.RAW.RAW_MEMBER_AUS
        WHERE UNIQUE_ID = '1'
    """)

    assert cursor.fetchone()[0] is None


@pytest.mark.integration
def test_redemption_json_structure(cursor):
    """Verify redemption payload contains a nested array."""

    cursor.execute("""
        SELECT COUNT(*)
        FROM INCUBYTE_DB.RAW.RAW_REDEMPTION
        WHERE TYPEOF(PAYLOAD) = 'OBJECT'
          AND TYPEOF(PAYLOAD:redemptions) = 'ARRAY'
    """)

    assert cursor.fetchone()[0] == 1