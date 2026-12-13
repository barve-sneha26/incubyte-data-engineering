from datetime import date

import pytest


@pytest.mark.integration
def test_flattened_redemption_count(cursor):
    cursor.execute("""
        SELECT COUNT(*)
        FROM INCUBYTE_DB.STAGING.STG_REDEMPTION
    """)

    assert cursor.fetchone()[0] == 2


@pytest.mark.integration
@pytest.mark.parametrize(
    "txn_id, expected_miles, expected_status, expected_partner",
    [
        ("RX10091", 12000, "COMPLETED", "AeroLink"),
        ("RX10092", 5000, "PENDING", "SkyPoints"),
    ],
)
def test_redemption_attributes(
    cursor, txn_id, expected_miles,
    expected_status, expected_partner
):
    cursor.execute("""
        SELECT MILES_REDEEMED, STATUS, PARTNER
        FROM INCUBYTE_DB.STAGING.STG_REDEMPTION
        WHERE TXN_ID = %s
    """, (txn_id,))

    assert cursor.fetchone() == (
        expected_miles,
        expected_status,
        expected_partner,
    )


@pytest.mark.integration
@pytest.mark.parametrize(
    "txn_id, expected_date",
    [
        ("RX10091", date(2024, 1, 10)),
        ("RX10092", date(2024, 1, 13)),
    ],
)
def test_redemption_date_conversion(
    cursor, txn_id, expected_date
):
    cursor.execute("""
        SELECT TXN_DATE, FEED_DATE
        FROM INCUBYTE_DB.STAGING.STG_REDEMPTION
        WHERE TXN_ID = %s
    """, (txn_id,))

    assert cursor.fetchone() == (
        expected_date,
        date(2024, 1, 15),
    )


@pytest.mark.integration
def test_redemption_transaction_uniqueness(cursor):
    cursor.execute("""
        SELECT MEMBER_ID, TXN_ID
        FROM INCUBYTE_DB.STAGING.STG_REDEMPTION
        GROUP BY MEMBER_ID, TXN_ID
        HAVING COUNT(*) > 1
    """)

    assert cursor.fetchall() == []


@pytest.mark.integration
def test_positive_redemption_miles(cursor):
    cursor.execute("""
        SELECT COUNT(*)
        FROM INCUBYTE_DB.STAGING.STG_REDEMPTION
        WHERE MILES_REDEEMED <= 0
           OR MILES_REDEEMED IS NULL
    """)

    assert cursor.fetchone()[0] == 0


@pytest.mark.integration
def test_redemption_mandatory_attributes(cursor):
    cursor.execute("""
        SELECT COUNT(*)
        FROM INCUBYTE_DB.STAGING.STG_REDEMPTION
        WHERE MEMBER_ID IS NULL
           OR TXN_ID IS NULL
           OR TXN_DATE IS NULL
           OR FEED_DATE IS NULL
           OR PARTNER IS NULL
           OR STATUS IS NULL
    """)

    assert cursor.fetchone()[0] == 0


@pytest.mark.integration
def test_rejected_redemption_count(cursor):
    cursor.execute("""
        SELECT COUNT(*)
        FROM INCUBYTE_DB.AUDIT.REJECTED_REDEMPTION
    """)

    assert cursor.fetchone()[0] == 0


@pytest.mark.integration
def test_member_redemption_join(cursor):
    cursor.execute("""
        SELECT
            MEMBER_ID,
            MEMBER_NAME,
            COUNTRY,
            MEMBER_MATCHED
        FROM INCUBYTE_DB.TARGET.VW_MEMBER_REDEMPTIONS
    """)

    records = cursor.fetchall()

    assert len(records) == 2

    for record in records:
        assert record == (
            "223457",
            "Elena",
            "USA",
            True,
        )


@pytest.mark.integration
def test_unmatched_redemptions(cursor):
    cursor.execute("""
        SELECT COUNT(*)
        FROM INCUBYTE_DB.TARGET.VW_MEMBER_REDEMPTIONS
        WHERE MEMBER_MATCHED = FALSE
    """)

    assert cursor.fetchone()[0] == 0


@pytest.mark.integration
def test_total_redeemed_miles(cursor):
    cursor.execute("""
        SELECT SUM(MILES_REDEEMED)
        FROM INCUBYTE_DB.STAGING.STG_REDEMPTION
        WHERE STATUS = 'COMPLETED'
    """)

    assert cursor.fetchone()[0] == 12000


@pytest.mark.integration
def test_redemption_join_cardinality(cursor):
    cursor.execute("""
        SELECT
            (
                SELECT COUNT(*)
                FROM INCUBYTE_DB.STAGING.STG_REDEMPTION
            ),
            (
                SELECT COUNT(*)
                FROM INCUBYTE_DB.TARGET.VW_MEMBER_REDEMPTIONS
            )
    """)

    staging_count, target_count = cursor.fetchone()

    assert staging_count == target_count