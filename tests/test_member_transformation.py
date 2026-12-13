import pytest
from datetime import date


@pytest.mark.integration
def test_valid_member_count(cursor):
    cursor.execute("""
        SELECT COUNT(*)
        FROM INCUBYTE_DB.STAGING.STG_MEMBER
    """)

    assert cursor.fetchone()[0] == 13


@pytest.mark.integration
@pytest.mark.parametrize(
    "source_system, expected_count",
    [
        ("DAILY_FEED", 5),
        ("LEGACY_AUS", 2),
        ("LEGACY_IND", 3),
        ("LEGACY_USA", 3),
    ],
)
def test_source_distribution(cursor, source_system, expected_count):
    cursor.execute("""
        SELECT COUNT(*)
        FROM INCUBYTE_DB.STAGING.STG_MEMBER
        WHERE SOURCE_SYSTEM = %s
    """, (source_system,))

    assert cursor.fetchone()[0] == expected_count


@pytest.mark.integration
@pytest.mark.parametrize(
    "member_id, expected_date",
    [
        ("AUS_1", date(2022, 5, 11)),
        ("IND_1", date(2022, 1, 1)),
        ("USA_1", date(2022, 6, 15)),
        ("USA_2", date(2022, 1, 5)),
        ("223457", date(2010, 10, 12)),
    ],
)
def test_enrollment_date_standardization(
    cursor, member_id, expected_date
):
    cursor.execute("""
        SELECT ENROLLMENT_DATE
        FROM INCUBYTE_DB.STAGING.STG_MEMBER
        WHERE MEMBER_ID = %s
    """, (member_id,))

    assert cursor.fetchone()[0] == expected_date


@pytest.mark.integration
@pytest.mark.parametrize(
    "member_id, original_id, source_system",
    [
        ("AUS_1", "1", "LEGACY_AUS"),
        ("IND_1", "1", "LEGACY_IND"),
        ("USA_1", "1", "LEGACY_USA"),
    ],
)
def test_namespaced_member_ids(
    cursor, member_id, original_id, source_system
):
    cursor.execute("""
        SELECT ORIGINAL_MEMBER_ID, SOURCE_SYSTEM
        FROM INCUBYTE_DB.STAGING.STG_MEMBER
        WHERE MEMBER_ID = %s
    """, (member_id,))

    assert cursor.fetchone() == (original_id, source_system)


@pytest.mark.integration
@pytest.mark.parametrize(
    "member_id, expected_category",
    [
        ("IND_1", "I"),
        ("IND_2", "C"),
        ("IND_3", "I"),
    ],
)
def test_member_category(cursor, member_id, expected_category):
    cursor.execute("""
        SELECT MEMBER_CATEGORY
        FROM INCUBYTE_DB.STAGING.STG_MEMBER
        WHERE MEMBER_ID = %s
    """, (member_id,))

    assert cursor.fetchone()[0] == expected_category


@pytest.mark.integration
def test_invalid_member_rejected(cursor):
    cursor.execute("""
        SELECT COUNT(*)
        FROM INCUBYTE_DB.AUDIT.REJECTED_MEMBER
        WHERE MEMBER_ID = 'AUS_2'
          AND ARRAY_CONTAINS(
              'MISSING_OR_INVALID_ENROLLMENT_DATE'::VARIANT,
              REJECTION_REASONS
          )
    """)

    assert cursor.fetchone()[0] == 1


@pytest.mark.integration
def test_rejected_member_excluded_from_staging(cursor):
    cursor.execute("""
        SELECT COUNT(*)
        FROM INCUBYTE_DB.STAGING.STG_MEMBER
        WHERE MEMBER_ID = 'AUS_2'
    """)

    assert cursor.fetchone()[0] == 0


@pytest.mark.integration
def test_rejected_member_count(cursor):
    cursor.execute("""
        SELECT COUNT(*)
        FROM INCUBYTE_DB.AUDIT.REJECTED_MEMBER
    """)

    assert cursor.fetchone()[0] == 1


@pytest.mark.integration
def test_age_calculation(cursor):
    cursor.execute("""
        SELECT DOB, PROCESSING_DATE, AGE
        FROM INCUBYTE_DB.STAGING.STG_MEMBER
        WHERE DOB IS NOT NULL
    """)

    records = cursor.fetchall()

    assert records

    for dob, processing_date, age in records:

        expected_age = (
            processing_date.year - dob.year
            - (
                (processing_date.month, processing_date.day)
                < (dob.month, dob.day)
            )
        )

        assert age == expected_age


@pytest.mark.integration
def test_missing_dob_age(cursor):
    cursor.execute("""
        SELECT COUNT(*)
        FROM INCUBYTE_DB.STAGING.STG_MEMBER
        WHERE DOB IS NULL
          AND AGE IS NOT NULL
    """)

    assert cursor.fetchone()[0] == 0


@pytest.mark.integration
def test_stale_member_calculation(cursor):
    cursor.execute("""
        SELECT
            LAST_FLIGHT_DATE,
            PROCESSING_DATE,
            STALE_MEMBER
        FROM INCUBYTE_DB.STAGING.STG_MEMBER
        WHERE LAST_FLIGHT_DATE IS NOT NULL
    """)

    records = cursor.fetchall()

    assert records

    for flight_date, processing_date, stale_member in records:

        expected_stale = (
            processing_date - flight_date
        ).days > 90

        assert stale_member == expected_stale


@pytest.mark.integration
def test_country_standardization(cursor):
    cursor.execute("""
        SELECT DISTINCT COUNTRY
        FROM INCUBYTE_DB.STAGING.STG_MEMBER
        WHERE COUNTRY IS NOT NULL
    """)

    actual_countries = {
        row[0] for row in cursor.fetchall()
    }

    assert actual_countries == {
        "USA", "IND", "AUS", "CAN", "PHL"
    }