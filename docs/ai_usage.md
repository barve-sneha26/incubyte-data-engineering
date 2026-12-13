# AI-Assisted Development

## 1. AI Tool Used

- Tool: ChatGPT by OpenAI
- Purpose: AI-assisted software development, technical guidance, debugging, testing and documentation.

AI was used in the assessment. The implementation was developed iteratively, with code executed and validated in the local Python and Snowflake environments.

## 2. Areas of AI Assistance

| Area | AI Contribution |
|---|---|

| Data transformation | Developing standardization, validation and enrichment logic |
| Country migration | Implementing latest-record selection and country routing |
| JSON processing | Developing flattening and transaction integration logic |
| Data quality | Designing validation checks and rejection handling |
| Python orchestration | Generating reusable pipeline execution modules |
| Testing | Developing integration, idempotency and edge-case tests |
| Debugging | Analyzing execution errors and proposing corrections |
| Documentation | Preparing architecture, assumptions and deployment documentation |

## 3. Development Approach

The project was developed incrementally using the following workflow:

1. Analyze the assessment requirements.
2. Discuss implementation approaches and trade-offs with AI.
3. Generate an initial implementation.
4. Execute the implementation in the development environment.
5. Review execution results and identify errors.
6. Refine the implementation.
7. Develop and execute automated tests.
8. Document assumptions and limitations.

AI-generated code was not assumed to be correct without execution and validation.

## 4. Engineering Decisions

The following decisions were developed through AI-assisted technical discussions.

| Decision | Rationale |
|---|---|
| ELT instead of Python-based ETL | Leverage Snowflake-native compute and set-based processing |
| Layered architecture | Separate source preservation, transformation and consumption |
| Member ID as business identifier | Member names do not reliably establish unique identities |
| Namespaced legacy identifiers | Prevent identifier collisions across country datasets |
| Load timestamp-based precedence | Source update timestamps are unavailable |
| MERGE-based transformations | Support repeated execution and record updates |
| Rejection tables | Preserve invalid records for investigation |
| Nullable derived attributes | Avoid inventing values when optional source dates are missing |
| Warning-level duplicate name checks | Identify potential duplicates without merging unrelated members |
| Python orchestration | Separate execution control from SQL transformation logic |
| Isolated synthetic test data | Validate edge cases without modifying assessment records |

Detailed assumptions and trade-offs are documented in `architecture.md`.

## 5. Examples of AI-Assisted Debugging

### Snowflake session variable assignment

Issue: Direct assignment of a generated UUID to a session variable resulted in an execution error.

Resolution: Assign the UUID using a SELECT expression.

### Repeatable infrastructure initialization

Issue: Multiple column additions within a single ALTER TABLE statement caused duplicate-column errors during repeated initialization.

Resolution: Use independent ALTER TABLE statements with IF NOT EXISTS for each column.

### Inconsistent source date formats

Issue: Supplementary datasets contained different date formats, missing values and invalid dates.

Resolution: Implement source-specific standardization using TRY_TO_DATE and preserve invalid records for downstream rejection handling.

### Member identifier collisions

Issue: Supplementary country datasets contained overlapping member identifiers.

Resolution: Namespace legacy identifiers using their source country while retaining original identifiers for traceability.

## 6. Validation of AI-Generated Solutions

The implementation was validated through:

- SQL execution in Snowflake.
- Source-to-target record reconciliation.
- Inspection of transformed records.
- Rejected record verification.
- Automated Pytest integration tests.
- Synthetic country migration scenarios.
- Redemption transaction update scenarios.
- Age and Stale Member boundary tests.
- Repeated pipeline execution and idempotency checks.
- Data quality audit results.

The test suite contains 96 planned test cases covering connectivity, ingestion, transformations, migration, redemption processing, idempotency, data quality and edge cases.

## 7. Representative AI Prompts

The following are representative summaries of the technical discussions rather than verbatim conversation transcripts.

- Standardize country-specific datasets with inconsistent schemas and date formats.
- Implement latest-record selection and country migration using Snowflake SQL.
- Flatten nested JSON redemption transactions and join them with member profiles.
- Implement data quality checks and rejected record handling.
- Develop automated integration and idempotency tests using Pytest.
- Automate Snowflake infrastructure initialization.
- Identify production-readiness gaps and scalability limitations.

## 8. Limitations of AI Assistance

AI-generated recommendations required validation because they could contain:

- Incorrect SQL syntax.
- Incorrect assumptions about source data.
- Incomplete edge-case handling.
- Snowflake-specific compatibility issues.
- Overly simplified production architecture recommendations.

AI did not independently execute code against the Snowflake environment. Execution, configuration and verification were performed in the development environment.

Production-scale throughput and performance have not been benchmarked.

## 9. Security and Privacy

Snowflake credentials are managed through environment variables and excluded from version control.

The repository contains an environment configuration template rather than active credentials.

Production deployment should use dedicated service accounts, least-privilege access and secure authentication mechanisms.

## 10. Conclusion

AI served as a development assistant throughout this assessment, contributing substantially to code generation, architecture discussions, debugging, testing and documentation.

The final implementation reflects an iterative process of AI-assisted development, execution, validation and refinement. Responsibility for understanding the implementation, verifying its behavior and explaining its engineering trade-offs remains with the developer.