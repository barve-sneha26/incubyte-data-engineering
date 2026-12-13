from time import perf_counter

from src.ingestion import ingest_source_files
from src.transformation import (
    transform_member_data,
    transform_redemption_data,
)
from src.data_quality import run_data_quality_checks
from src.logger import get_logger


logger = get_logger("pipeline")


def main():

    start_time = perf_counter()

    logger.info("SkyPoints ELT pipeline started")

    try:

        logger.info("Stage 1: Raw data ingestion")
        ingest_source_files()

        logger.info("Stage 2: Member transformation")
        transform_member_data()

        logger.info("Stage 3: Redemption transformation")
        transform_redemption_data()

        logger.info("Stage 4: Data quality validation")
        run_data_quality_checks()

        logger.info(
            "Pipeline completed successfully in %.2f seconds",
            perf_counter() - start_time,
        )

    except Exception:

        logger.exception(
            "Pipeline failed after %.2f seconds",
            perf_counter() - start_time,
        )

        raise


if __name__ == "__main__":
    main()