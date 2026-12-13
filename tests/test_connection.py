import pytest


@pytest.mark.integration
def test_snowflake_connection(cursor):
    cursor.execute("SELECT 1")

    result = cursor.fetchone()

    assert result[0] == 1


@pytest.mark.integration
def test_snowflake_database(cursor):
    cursor.execute("SELECT CURRENT_DATABASE()")

    result = cursor.fetchone()

    assert result[0] == "INCUBYTE_DB"


@pytest.mark.integration
def test_snowflake_warehouse(cursor):
    cursor.execute("SELECT CURRENT_WAREHOUSE()")

    result = cursor.fetchone()

    assert result[0] == "INCUBYTE_WH"