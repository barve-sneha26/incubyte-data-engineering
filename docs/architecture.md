# Data Engineering Pipeline – Architecture and Design

## 1. Objective

Design a scalable and reliable data pipeline to process daily airline loyalty program data received from two source feeds:

- Member profile data in flat-file format.
- Redemption transaction data in semi-structured JSON format.

The pipeline performs data ingestion, transformation, validation, deduplication, country-specific data segregation, and redemption transaction processing.

## 2. Technology Stack

| Technology | Purpose |
|---|---|
| Snowflake | Data storage, ingestion and processing |
| SQL | Data transformation and validation |
| Python | Pipeline execution and automated testing |
| Snowflake Connector | Python-to-Snowflake connectivity |
| pytest | Automated testing |
| uv | Python dependency and environment management |
| Git and GitHub | Version control |
| VS Code | Development environment |

## 3. Architecture

The solution follows an ELT (Extract, Load, Transform) approach, where source data is loaded into Snowflake before transformations are performed.

The architecture consists of three layers.

### 3.1 Raw Layer

- Ingest source data with minimal transformations.
- Preserve original source values for traceability.
- Store flat-file attributes as strings.
- Store JSON payloads using Snowflake's VARIANT data type.
- Capture ingestion metadata such as source filename, row number and load timestamp.

### 3.2 Staging Layer

- Convert source attributes into appropriate data types.
- Standardize date formats and country codes.
- Derive Age and Stale_Member attributes.
- Validate mandatory fields and business rules.
- Identify duplicate and invalid records.
- Flatten nested JSON redemption transactions.

### 3.3 Target Layer

- Maintain the latest valid record for each member.
- Distribute member records into country-specific tables.
- Remove outdated country associations when a member changes country.
- Store flattened redemption transactions.
- Enable analytical queries by joining member profiles and redemption transactions.

## 4. Design Assumptions

| ID | Observation | Proposed Design Decision |
|---|---|---|
| A01 | Member Name is identified as a key in the specification. | Member ID is treated as the business key because member names may not be unique. The specified name uniqueness rule is checked separately. |
| A02 | Post Code is defined in the specification but absent from the sample flat file. | Treat Post Code as an optional nullable attribute and handle the missing field during ingestion. |
| A03 | Enrollment Date and Last Flight Date appear in YYYYMMDD format. | Parse these attributes using YYYYMMDD. |
| A04 | DOB appears in a different date format. | Provisionally assume MMDDYYYY, subject to source-system confirmation. |
| A05 | Country codes have inconsistent representations. | Standardize country codes using a country reference mapping while preserving original values in the raw layer. |
| A06 | No explicit record update timestamp is provided. | Use source delivery order as a proxy for record recency, with ingestion metadata as a deterministic tie-breaker. A source update timestamp or record version is preferred in production. |
| A07 | Last Flight Date is optional. | Return NULL for Stale_Member when Last Flight Date is unavailable. |
| A08 | DOB is optional. | Return NULL for Age when DOB is unavailable. |
| A09 | Redemption transactions contain a transaction identifier. | Assume transaction ID is unique within each member until global uniqueness is confirmed. |
| A10 | Age and Stale_Member are time-dependent attributes. | Calculate these attributes relative to a defined processing date to support reproducible testing. Refresh them periodically. |
| A11 | Invalid records may occur in incoming feeds. | Retain invalid records separately with validation failure reasons for investigation. |

## 5. Data Quality Strategy

The pipeline will perform the following validations:

- Mandatory field validation.
- Business key uniqueness.
- Source record structure validation.
- Date format and data type validation.
- Future date validation.
- Country code validation.
- Active member flag validation.
- Duplicate redemption transaction detection.
- Non-negative redemption mileage validation.
- Referential integrity between member profiles and redemption transactions.

Invalid records will be retained for auditing and excluded from the relevant curated outputs until resolved.

## 6. Scalability Considerations

The source system is expected to generate billions of records daily. The production architecture therefore considers:

- Bulk ingestion using Snowflake stages and COPY INTO.
- Incremental processing instead of full-table reloads.
- Set-based SQL transformations instead of row-by-row Python processing.
- MERGE operations for incremental inserts and updates.
- Snowflake Streams and Tasks for change processing and orchestration.
- Independent compute scaling through virtual warehouses.
- Idempotent processing to prevent duplicate records during pipeline retries.
- Monitoring of ingestion failures, processing duration and data quality metrics.

## 7. Design Trade-offs

Snowflake-native SQL is preferred over introducing additional distributed processing frameworks because Snowflake supports scalable ingestion, transformation and semi-structured data processing.

Python will primarily support execution, testing and operational utilities rather than large-scale data transformation.

The assessment implementation will demonstrate the pipeline using sample datasets, while the architecture is designed with production-scale processing in mind. Actual billion-record throughput would require performance and cost benchmarking. 
