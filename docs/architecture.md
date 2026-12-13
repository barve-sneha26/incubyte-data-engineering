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



## 8. Integration of Supplementary Country Datasets

### 8.1 Source Data Overview

In addition to the daily member profile and redemption feeds, three country-specific CSV datasets have been provided.

These datasets are assumed to represent legacy member profiles requiring migration into the centralized processing pipeline.

| Source | Records | Columns | Date Format |
|---|---:|---:|---|
| AUS.csv | 3 | 6 | YYYY-MM-DD |
| IND.csv | 3 | 7 | M/D/YYYY |
| USA.csv | 3 | 5 | MMDDYYYY with possible missing leading zeros |

### 8.2 Data Quality Observations

| Issue | Source | Resolution |
|---|---|---|
| Inconsistent column names | All | Map to standardized attributes |
| Inconsistent date formats | All | Apply source-specific date parsing |
| Invalid enrollment date | AUS | Reject and audit |
| Missing DOB value | AUS | Retain as NULL |
| Missing DOB column | USA | Populate NULL |
| Missing leading zeros in dates | USA | Apply zero-padding before parsing |
| Overlapping member identifiers | All | Namespace legacy identifiers |
| Missing country attribute | All | Derive country from source dataset |
| Additional member category attribute | IND | Preserve as an optional attribute |
| Duplicate member names across sources | AUS, USA | Flag for investigation |

### 8.3 Identity Management

The legacy datasets contain overlapping member identifiers. Therefore, these identifiers cannot be assumed to be globally unique.

To prevent identifier collisions, legacy member IDs will be namespaced using their original source system.

Examples:

- AUS.csv
- IND.csv
- USA.csv

The original identifiers will be retained for traceability.

The namespace represents the original source system and must remain unchanged even if a member subsequently changes country.

A production implementation would require a master identity mapping to reconcile legacy identifiers with global membership identifiers.

### 8.4 Processing Strategy

1. Upload country-specific CSV files to the internal Snowflake stage.
2. Load each dataset into its corresponding raw table.
3. Apply source-specific schema mappings and date standardization.
4. Integrate standardized records into the common member processing pipeline.
5. Apply mandatory field and business rule validations.
6. Capture invalid records in the audit layer.
7. Populate staging and country-specific target tables.

### 8.5 Limitations and Assumptions

- The assessment does not explicitly define the relationship between the country CSV files and the daily member profile feed.
- The CSV files are treated as supplementary legacy datasets.
- Indian dates are interpreted using month/day/year format.
- USA dates are interpreted as MMDDYYYY with omitted leading zeros where applicable.
- Legacy and daily-feed identities cannot be reconciled without an authoritative identity mapping.
- Missing optional attributes will remain NULL rather than being populated with fabricated values.
- Duplicate names will be reported as a data quality issue but will not automatically trigger member consolidation.