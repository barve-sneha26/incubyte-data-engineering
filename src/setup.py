from pathlib import Path

from src.snowflake_connection import get_connection
from src.sql_executor import execute_sql_file
from src.logger import get_logger


BASE_DIR = Path(__file__).resolve().parent.parent
SQL_DIR = BASE_DIR / "sql"

logger = get_logger("setup")


SETUP_SCRIPTS = [
    "00_setup.sql",
    "01_raw_ddl.sql",
    "01_legacy_raw_ddl.sql",
    "02_staging_ddl.sql",
    "02_audit_ddl.sql",
    "04_target_ddl.sql",
]


def initialize_environment():

    logger.info("Initializing Snowflake environment")

    with get_connection(bootstrap=True) as conn: 
        for script in SETUP_SCRIPTS:

            logger.info("Executing %s", script)

            execute_sql_file(
                conn,
                SQL_DIR / script,
            )

    logger.info("Snowflake initialization completed")


if __name__ == "__main__":
    initialize_environment()