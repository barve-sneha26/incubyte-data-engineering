from datetime import date, timedelta

import pytest


@pytest.mark.integration
@pytest.mark.parametrize(
    "days_since_flight, expected_stale",
    [
        (0, False),
        (89, False),
        (90, False),
        (91, True),
        (365, True),
        (None, None),
    ],
)
def test_stale_member_boundary(
    cursor, days_since_flight, expected_stale
):
    processing_date = date(2026, 1, 15)

    flight_date = (
        processing_date - timedelta(days=days_since_flight)
        if days_since_flight is not None
        else None
    )

    cursor.execute("""
        WITH TEST_DATA AS (
            SELECT
                TO_DATE(%s) AS LAST_FLIGHT_DATE,
                TO_DATE(%s) AS PROCESSING_DATE
        )
        SELECT
            CASE
                WHEN LAST_FLIGHT_DATE IS NULL THEN NULL
                WHEN DATEDIFF(
                    DAY, LAST_FLIGHT_DATE, PROCESSING_DATE
                ) > 90 THEN TRUE
                ELSE FALSE
            END
        FROM TEST_DATA
    """, (flight_date, processing_date))

    assert cursor.fetchone()[0] == expected_stale


@pytest.mark.integration
@pytest.mark.parametrize(
    "dob, processing_date, expected_age",
    [
        (date(2000, 1, 15), date(2026, 1, 15), 26),
        (date(2000, 1, 16), date(2026, 1, 15), 25),
        (date(2000, 1, 14), date(2026, 1, 15), 26),
        (date(2026, 1, 15), date(2026, 1, 15), 0),
        (date(2000, 2, 29), date(2026, 2, 28), 26),
        (None, date(2026, 1, 15), None),
    ],
)
def test_age_boundary(
    cursor, dob, processing_date, expected_age
):
    cursor.execute("""
        WITH TEST_DATA AS (
            SELECT
                TO_DATE(%s) AS DOB,
                TO_DATE(%s) AS PROCESSING_DATE
        )
        SELECT
            CASE
                WHEN DOB IS NULL THEN NULL
                ELSE DATEDIFF(YEAR, DOB, PROCESSING_DATE)
                    - IFF(
                        DATEADD(
                            YEAR,
                            DATEDIFF(
                                YEAR, DOB, PROCESSING_DATE
                            ),
                            DOB
                        ) > PROCESSING_DATE,
                        1,
                        0
                    )
            END
        FROM TEST_DATA
    """, (dob, processing_date))

    assert cursor.fetchone()[0] == expected_age