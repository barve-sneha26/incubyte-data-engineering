# SkyPoints – Data Engineering Pipeline

## 1. Project Overview

An end-to-end ELT pipeline for SkyPoints, a global airline loyalty program, built using Snowflake, SQL and Python.

The pipeline processes daily member profile feeds, semi-structured mileage redemption feeds and supplementary country-specific datasets. It standardizes source data, validates records, derives business attributes, maintains country-specific member tables and integrates redemption transactions with member profiles.

## 2. Technology Stack

| Technology | Purpose |
|---|---|
| Snowflake | Cloud data warehouse and ELT processing |
| SQL | Transformations, validation and data modeling |
| Python | Pipeline orchestration and automation |
| Pytest | Automated integration and edge-case testing |
| uv | Dependency and environment management |
| Git | Version control |
| python-dotenv | Environment configuration |

## 3. Architecture

The pipeline follows a layered ELT architecture.

```text
Source Files
     |
     v
Snowflake Internal Stages
     |
     v
RAW Layer
     |
     v
Standardization and Validation
     |
     +--------> AUDIT Layer
     |
     v
STAGING Layer
     |
     v
TARGET Layer
     |
     v
Data Quality Validation
```

- **RAW:** Preserves source records and ingestion metadata.
- **STAGING:** Standardizes, validates and enriches source records.
- **TARGET:** Maintains latest member profiles, country-specific tables and integrated redemption data.
- **AUDIT:** Stores rejected records and data quality results.

Detailed architecture and design assumptions are available in `docs/architecture.md`.

## 4. Project Structure

```text
incubyte-data-engineering/
├── data/
│   ├── members/
│   ├── redemptions/
│   ├── AUS.csv
│   ├── IND.csv
│   └── USA.csv
├── docs/
│   ├── architecture.md
│   └── ai_usage.md
├── sql/
├── src/
│   ├── __init__.py
│   ├── snowflake_connection.py
│   ├── sql_executor.py
│   ├── ingestion.py
│   ├── transformation.py
│   ├── data_quality.py
│   ├── logger.py
│   └── setup.py
├── tests/
├── .env.example
├── .gitignore
├── .python-version
├── main.py
├── pyproject.toml
├── requirements.txt
├── uv.lock
└── README.md
```

## 5. Prerequisites

- Python 3.11
- uv package manager
- Snowflake account
- Snowflake role with sufficient privileges to create warehouses, databases, schemas, stages and tables
- Git

## 6. Installation and Configuration

### Clone the repository

```bash
git clone https://github.com/barve-sneha26/incubyte-data-engineering.git
cd incubyte-data-engineering
```

### Install dependencies

```bash
uv sync
```

Alternatively, dependencies can be installed using `requirements.txt` in a Python virtual environment.

### Configure environment variables

```bash
cp .env.example .env
```

Populate the `.env` file:

```env
SNOWFLAKE_ACCOUNT=<account_identifier>
SNOWFLAKE_USER=<username>
SNOWFLAKE_PASSWORD=<password>
SNOWFLAKE_AUTHENTICATOR=snowflake
SNOWFLAKE_ROLE=SYSADMIN
SNOWFLAKE_WAREHOUSE=INCUBYTE_WH
SNOWFLAKE_DATABASE=INCUBYTE_DB
SNOWFLAKE_SCHEMA=RAW
```

Credentials are excluded from version control. The configured account must support the selected authentication method.

## 7. Pipeline Execution

### Initialize Snowflake infrastructure

```bash
uv run python -m src.setup
```

This creates the required warehouse, database, schemas, file formats, stages and foundational tables.

### Execute the pipeline

```bash
uv run python main.py
```

The pipeline performs:

1. Source file ingestion.
2. Member profile standardization and validation.
3. Age and Stale Member calculation.
4. Latest member profile selection.
5. Country-specific member distribution.
6. JSON redemption flattening and integration.
7. Data quality validation and audit logging.

## 8. Business Logic

| Requirement | Implementation |
|---|---|
| Age calculation | Completed years from DOB to processing date |
| Stale Member | Last flight occurred more than 90 days ago |
| Country segregation | Country-specific target tables |
| Country migration | Latest valid record wins |
| JSON flattening | Snowflake LATERAL FLATTEN |
| Member integration | Join using Member ID |
| Transaction uniqueness | Composite Member ID and Transaction ID |
| Invalid records | Rejection tables with validation reasons |
| Idempotency | COPY INTO load tracking and MERGE operations |

## 9. Data Quality

The pipeline implements 11 data quality checks covering:

- Mandatory member attributes
- Member ID uniqueness
- Member name uniqueness
- Source-to-staging reconciliation
- Country routing accuracy
- Cross-country duplication
- Country target reconciliation
- Age calculation
- Stale Member calculation
- Redemption transaction uniqueness
- Unmatched redemption transactions

Critical failures terminate the pipeline. Warning-level failures are recorded for investigation.

## 10. Expected Results

The following results apply to the supplied assessment dataset.

### Member processing

| Metric | Expected count |
|---|---:|
| Daily member records | 5 |
| Supplementary member records | 9 |
| Total raw member records | 14 |
| Valid member records | 13 |
| Rejected member records | 1 |

### Country distribution

| Country | Member count |
|---|---:|
| USA | 4 |
| India | 4 |
| Australia | 3 |
| Canada | 1 |
| Philippines | 1 |
| Unassigned | 0 |
| Total | 13 |

### Redemption processing

| Metric | Expected count |
|---|---:|
| Raw JSON records | 1 |
| Flattened transactions | 2 |
| Matched transactions | 2 |
| Rejected transactions | 0 |

### Data quality results

| Metric | Expected count |
|---|---:|
| Total checks | 11 |
| Passed checks | 10 |
| Warning-level failures | 1 |
| Critical failures | 0 |

The expected warning is caused by duplicate member names across supplementary datasets. These records are not automatically merged because a shared name does not establish a shared identity.

## 11. Automated Testing

Execute the complete test suite:

```bash
uv run pytest -v
```

### Test coverage

| Test module | Test cases |
|---|---:|
| Snowflake connectivity | 3 |
| Raw ingestion | 13 |
| Member transformation | 23 |
| Country migration | 3 |
| Redemption transformation | 13 |
| Idempotency | 4 |
| Data quality | 15 |
| Age and stale member boundaries | 12 |
| Redemption edge cases | 10 |
| Total | 96 |

Tests cover functional correctness, data validation, country migration, transaction updates, boundary conditions and repeated execution.

Integration tests require an active Snowflake connection and an initialized assessment environment. Some tests execute pipeline writes or create temporary database objects. Run tests sequentially in a dedicated assessment environment.

## 12. Design Assumptions

- Member ID is used as the business identifier.
- Member name uniqueness is monitored separately.
- Supplementary country datasets are treated as legacy source systems.
- Legacy member identifiers are namespaced to prevent collisions.
- Source load timestamps determine member record precedence in the absence of a source update timestamp.
- Missing DOB and last flight dates produce NULL derived attributes.
- Ambiguous source date formats are handled using documented source-specific conventions.
- Postal codes are stored as strings to preserve leading zeros.
- Redemption transactions are associated with the latest available member profile.

See `docs/architecture.md` for detailed assumptions and trade-offs.

## 13. Scalability and Production Considerations

The solution uses Snowflake-native, set-based SQL processing rather than Python row-level transformations.

For production workloads involving billions of daily records, the following enhancements are recommended:

- External cloud storage stages.
- Snowpipe or scheduled bulk ingestion.
- Incremental processing using Streams and Tasks.
- Persistent ingestion manifests and file-level checksums.
- Source-system versioning for late-arriving records.
- Warehouse sizing and query performance monitoring.
- Dedicated service accounts and key-pair authentication.
- Centralized logging and alerting.
- CI/CD-based deployment.
- Data retention and archival policies.

The implementation demonstrates functional correctness on the assessment dataset. Billion-record throughput has not been benchmarked.

## 14. Known Limitations

- Member transformations currently process the accumulated source dataset.
- File ingestion deduplication relies on Snowflake load history and unchanged source files.
- Load timestamps may not accurately represent business-event ordering for late-arriving member records.
- Malformed or empty redemption arrays require additional envelope-level validation.
- Fractional mileage requires stricter validation.
- End-to-end pipeline execution is not a single atomic transaction.
- Fresh-account deployment requires appropriate privileges and compatible authentication settings.

## 15. AI Usage

AI-assisted development was used during implementation, debugging, test development and documentation.

Detailed usage and engineering decisions are documented in `docs/ai_usage.md`.

## 16. Author

Sneha Barve