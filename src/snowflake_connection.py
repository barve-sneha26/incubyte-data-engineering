import os

import snowflake.connector
from dotenv import load_dotenv


load_dotenv()


def get_connection(bootstrap=False):

    config = {
        "account": os.environ["SNOWFLAKE_ACCOUNT"],
        "user": os.environ["SNOWFLAKE_USER"],
        "password": os.environ["SNOWFLAKE_PASSWORD"],
        "authenticator": os.environ["SNOWFLAKE_AUTHENTICATOR"],
        "role": os.environ["SNOWFLAKE_ROLE"],
        "enable_server_session_keep_alive_auto_detection": True,
    }

    if not bootstrap:

        config.update({
            "warehouse": os.environ["SNOWFLAKE_WAREHOUSE"],
            "database": os.environ["SNOWFLAKE_DATABASE"],
            "schema": os.environ["SNOWFLAKE_SCHEMA"],
        })

    return snowflake.connector.connect(**config)