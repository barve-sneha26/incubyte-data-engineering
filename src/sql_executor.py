from pathlib import Path


def execute_sql_file(conn, file_path):
    """Execute SQL statements from a file."""

    file_path = Path(file_path)

    if not file_path.is_file():
        raise FileNotFoundError(f"SQL file not found: {file_path}")

    print(f"Executing: {file_path.name}")

    with file_path.open("r", encoding="utf-8") as sql_file:
        cursors = conn.execute_stream(sql_file)

        for cursor in cursors:
            try:
                if cursor.description:
                    print(cursor.fetchall())
            finally:
                cursor.close()

    print(f"Successfully executed: {file_path.name}") 