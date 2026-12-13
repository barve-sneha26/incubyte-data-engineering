import pytest

from src.snowflake_connection import get_connection


@pytest.fixture(scope="session")
def snowflake_conn():
    """Provide a reusable Snowflake connection."""

    conn = get_connection()

    try:
        yield conn
    finally:
        conn.close()


@pytest.fixture
def cursor(snowflake_conn):
    """Provide an isolated cursor for each test."""

    cur = snowflake_conn.cursor()

    try:
        yield cur
    finally:
        cur.close()