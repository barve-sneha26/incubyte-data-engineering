from src.snowflake_connection import get_connection


def main():
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT CURRENT_VERSION()")
            version = cursor.fetchone()[0]

            print("Snowflake connection successful.")
            print(f"Snowflake version: {version}")


if __name__ == "__main__":
    main() 