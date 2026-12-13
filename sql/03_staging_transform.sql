USE DATABASE INCUBYTE_DB;
USE SCHEMA STAGING;
USE WAREHOUSE INCUBYTE_WH;


-- =========================================================
-- STEP 1: Standardize and transform unified member records
-- =========================================================

CREATE OR REPLACE TEMPORARY TABLE TMP_MEMBER_TRANSFORM AS

SELECT
    TRIM(RECORD_TYPE) AS RECORD_TYPE,
    NULLIF(TRIM(MEMBER_NAME), '') AS MEMBER_NAME,
    NULLIF(TRIM(MEMBER_ID), '') AS MEMBER_ID,

    TRY_TO_DATE(
        ENROLLMENT_DATE, 'YYYYMMDD'
    ) AS ENROLLMENT_DATE,

    TRY_TO_DATE(
        LAST_FLIGHT_DATE, 'YYYYMMDD'
    ) AS LAST_FLIGHT_DATE,

    UPPER(TRIM(TIER_CODE)) AS TIER_CODE,
    NULLIF(TRIM(AGENT_NAME), '') AS AGENT_NAME,
    UPPER(TRIM(STATE)) AS STATE,

    CASE UPPER(TRIM(COUNTRY))
        WHEN 'AU' THEN 'AUS'
        WHEN 'PHIL' THEN 'PHL'
        ELSE NULLIF(UPPER(TRIM(COUNTRY)), '')
    END AS COUNTRY,

    NULLIF(TRIM(POST_CODE), '') AS POST_CODE,

    TRY_TO_DATE(DOB, 'MMDDYYYY') AS DOB,

    UPPER(TRIM(IS_ACTIVE)) AS IS_ACTIVE,

    NULLIF(TRIM(MEMBER_CATEGORY), '') AS MEMBER_CATEGORY,
    NULLIF(TRIM(ORIGINAL_MEMBER_ID), '') AS ORIGINAL_MEMBER_ID,
    SOURCE_SYSTEM,

    OBJECT_CONSTRUCT_KEEP_NULL(*) AS RAW_RECORD,

    SOURCE_FILE_NAME,
    SOURCE_FILE_ROW_NUMBER,
    LOAD_TIMESTAMP,
    CURRENT_DATE() AS PROCESSING_DATE

FROM INCUBYTE_DB.STAGING.VW_MEMBER_UNIFIED;


-- =========================================================
-- STEP 2: Apply data quality validations
-- =========================================================

CREATE OR REPLACE TEMPORARY TABLE TMP_MEMBER_VALIDATED AS

SELECT
    *,

    ARRAY_CONSTRUCT_COMPACT(

        -- Record type validation
        IFF(
            RECORD_TYPE IS NULL OR RECORD_TYPE <> 'D',
            'INVALID_RECORD_TYPE',
            NULL
        ),

        -- Mandatory field validations
        IFF(
            MEMBER_NAME IS NULL,
            'MISSING_MEMBER_NAME',
            NULL
        ),

        IFF(
            MEMBER_ID IS NULL OR ORIGINAL_MEMBER_ID IS NULL,
            'MISSING_MEMBER_ID',
            NULL
        ),

        IFF(
            ENROLLMENT_DATE IS NULL,
            'MISSING_OR_INVALID_ENROLLMENT_DATE',
            NULL
        ),

        -- Length validations
        IFF(
            LENGTH(MEMBER_NAME) > 255,
            'INVALID_MEMBER_NAME_LENGTH',
            NULL
        ),

        IFF(
            LENGTH(MEMBER_ID) > 18,
            'INVALID_MEMBER_ID_LENGTH',
            NULL
        ),

        IFF(
            LENGTH(TIER_CODE) > 5,
            'INVALID_TIER_CODE_LENGTH',
            NULL
        ),

        IFF(
            LENGTH(AGENT_NAME) > 255,
            'INVALID_AGENT_NAME_LENGTH',
            NULL
        ),

        IFF(
            LENGTH(STATE) > 5,
            'INVALID_STATE_LENGTH',
            NULL
        ),

        IFF(
            LENGTH(POST_CODE) > 5,
            'INVALID_POST_CODE_LENGTH',
            NULL
        ),

        -- Date format validations
        IFF(
            NULLIF(
                TRIM(AS_VARCHAR(RAW_RECORD:LAST_FLIGHT_DATE)),
                ''
            ) IS NOT NULL
            AND LAST_FLIGHT_DATE IS NULL,
            'INVALID_LAST_FLIGHT_DATE',
            NULL
        ),

        IFF(
            NULLIF(
                TRIM(AS_VARCHAR(RAW_RECORD:DOB)),
                ''
            ) IS NOT NULL
            AND DOB IS NULL,
            'INVALID_DOB',
            NULL
        ),

        -- Future date validations
        IFF(
            DOB > PROCESSING_DATE,
            'FUTURE_DOB',
            NULL
        ),

        IFF(
            ENROLLMENT_DATE > PROCESSING_DATE,
            'FUTURE_ENROLLMENT_DATE',
            NULL
        ),

        IFF(
            LAST_FLIGHT_DATE > PROCESSING_DATE,
            'FUTURE_LAST_FLIGHT_DATE',
            NULL
        ),

        -- Business rule validations
        IFF(
            LAST_FLIGHT_DATE < ENROLLMENT_DATE,
            'FLIGHT_BEFORE_ENROLLMENT',
            NULL
        ),

        IFF(
            ENROLLMENT_DATE < DOB,
            'ENROLLMENT_BEFORE_BIRTH',
            NULL
        ),

        IFF(
            COUNTRY IS NOT NULL
            AND COUNTRY NOT IN (
                'USA', 'IND', 'AUS', 'CAN', 'PHL'
            ),
            'UNSUPPORTED_COUNTRY',
            NULL
        ),

        IFF(
            IS_ACTIVE IS NOT NULL
            AND IS_ACTIVE NOT IN ('A', 'I'),
            'INVALID_ACTIVE_FLAG',
            NULL
        ),

        -- Legacy member category validation
        IFF(
            MEMBER_CATEGORY IS NOT NULL
            AND MEMBER_CATEGORY NOT IN ('I', 'C'),
            'INVALID_MEMBER_CATEGORY',
            NULL
        )

    ) AS REJECTION_REASONS

FROM TMP_MEMBER_TRANSFORM;


-- =========================================================
-- STEP 3: Enrich valid member records
-- =========================================================

CREATE OR REPLACE TEMPORARY TABLE TMP_MEMBER_ENRICHED AS

SELECT
    *,

    -- Calculate completed years of age
    CASE
        WHEN DOB IS NULL THEN NULL
        ELSE
            DATEDIFF(YEAR, DOB, PROCESSING_DATE)
            - IFF(
                DATEADD(
                    YEAR,
                    DATEDIFF(YEAR, DOB, PROCESSING_DATE),
                    DOB
                ) > PROCESSING_DATE,
                1,
                0
            )
    END AS AGE,

    -- Identify members without flights for over 90 days
    CASE
        WHEN LAST_FLIGHT_DATE IS NULL THEN NULL

        WHEN DATEDIFF(
            DAY,
            LAST_FLIGHT_DATE,
            PROCESSING_DATE
        ) > 90 THEN TRUE

        ELSE FALSE
    END AS STALE_MEMBER

FROM TMP_MEMBER_VALIDATED

WHERE ARRAY_SIZE(REJECTION_REASONS) = 0;


-- =========================================================
-- STEP 4: Persist rejected records and valid records
-- =========================================================

BEGIN TRANSACTION;


-- Insert rejected records into the audit table

MERGE INTO INCUBYTE_DB.AUDIT.REJECTED_MEMBER T

USING (
    SELECT *
    FROM TMP_MEMBER_VALIDATED
    WHERE ARRAY_SIZE(REJECTION_REASONS) > 0
) S

ON T.SOURCE_FILE_NAME = S.SOURCE_FILE_NAME
AND T.SOURCE_FILE_ROW_NUMBER = S.SOURCE_FILE_ROW_NUMBER
AND T.LOAD_TIMESTAMP = S.LOAD_TIMESTAMP

WHEN MATCHED THEN UPDATE SET
    T.REJECTION_REASONS = S.REJECTION_REASONS,
    T.RAW_RECORD = S.RAW_RECORD,
    T.PROCESSING_DATE = S.PROCESSING_DATE

WHEN NOT MATCHED THEN INSERT (
    MEMBER_ID,
    RAW_RECORD,
    REJECTION_REASONS,
    SOURCE_FILE_NAME,
    SOURCE_FILE_ROW_NUMBER,
    LOAD_TIMESTAMP,
    PROCESSING_DATE
)

VALUES (
    S.MEMBER_ID,
    S.RAW_RECORD,
    S.REJECTION_REASONS,
    S.SOURCE_FILE_NAME,
    S.SOURCE_FILE_ROW_NUMBER,
    S.LOAD_TIMESTAMP,
    S.PROCESSING_DATE
);


-- Insert or update valid staging records

MERGE INTO INCUBYTE_DB.STAGING.STG_MEMBER T

USING TMP_MEMBER_ENRICHED S

ON T.SOURCE_FILE_NAME = S.SOURCE_FILE_NAME
AND T.SOURCE_FILE_ROW_NUMBER = S.SOURCE_FILE_ROW_NUMBER
AND T.LOAD_TIMESTAMP = S.LOAD_TIMESTAMP

WHEN MATCHED THEN UPDATE SET
    T.MEMBER_NAME = S.MEMBER_NAME,
    T.MEMBER_ID = S.MEMBER_ID,
    T.ENROLLMENT_DATE = S.ENROLLMENT_DATE,
    T.LAST_FLIGHT_DATE = S.LAST_FLIGHT_DATE,
    T.TIER_CODE = S.TIER_CODE,
    T.AGENT_NAME = S.AGENT_NAME,
    T.STATE = S.STATE,
    T.COUNTRY = S.COUNTRY,
    T.POST_CODE = S.POST_CODE,
    T.DOB = S.DOB,
    T.IS_ACTIVE = S.IS_ACTIVE,
    T.AGE = S.AGE,
    T.STALE_MEMBER = S.STALE_MEMBER,
    T.PROCESSING_DATE = S.PROCESSING_DATE,
    T.MEMBER_CATEGORY = S.MEMBER_CATEGORY,
    T.ORIGINAL_MEMBER_ID = S.ORIGINAL_MEMBER_ID,
    T.SOURCE_SYSTEM = S.SOURCE_SYSTEM

WHEN NOT MATCHED THEN INSERT (
    MEMBER_NAME,
    MEMBER_ID,
    ENROLLMENT_DATE,
    LAST_FLIGHT_DATE,
    TIER_CODE,
    AGENT_NAME,
    STATE,
    COUNTRY,
    POST_CODE,
    DOB,
    IS_ACTIVE,
    AGE,
    STALE_MEMBER,
    SOURCE_FILE_NAME,
    SOURCE_FILE_ROW_NUMBER,
    LOAD_TIMESTAMP,
    PROCESSING_DATE,
    MEMBER_CATEGORY,
    ORIGINAL_MEMBER_ID,
    SOURCE_SYSTEM
)

VALUES (
    S.MEMBER_NAME,
    S.MEMBER_ID,
    S.ENROLLMENT_DATE,
    S.LAST_FLIGHT_DATE,
    S.TIER_CODE,
    S.AGENT_NAME,
    S.STATE,
    S.COUNTRY,
    S.POST_CODE,
    S.DOB,
    S.IS_ACTIVE,
    S.AGE,
    S.STALE_MEMBER,
    S.SOURCE_FILE_NAME,
    S.SOURCE_FILE_ROW_NUMBER,
    S.LOAD_TIMESTAMP,
    S.PROCESSING_DATE,
    S.MEMBER_CATEGORY,
    S.ORIGINAL_MEMBER_ID,
    S.SOURCE_SYSTEM
);

COMMIT;