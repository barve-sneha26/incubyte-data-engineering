from src.ingestion import ingest_source_files
from src.transformation import transform_member_data


def main():
    ingest_source_files()
    transform_member_data()

    print("Pipeline completed successfully.")


if __name__ == "__main__":
    main()