-- nyc 311 service requests 2025
-- 3,655,441

-- overview
SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT unique_key) AS unique_requests,
    MIN(created_date) AS earliest_request,
    MAX(created_date) AS latest_request
FROM service_requests;

-- by borough
SELECT
    borough,
    COUNT(*) AS total_requests,
    ROUND(
        COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (),
        2
    ) AS percentage_of_requests
FROM service_requests
GROUP BY borough
ORDER BY total_requests DESC;

-- top 10 complaint types
SELECT
    complaint_type,
    COUNT(*) AS total_requests,
    ROUND(
        COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (),
        2
    ) AS percentage_of_requests
FROM service_requests
GROUP BY complaint_type
ORDER BY total_requests DESC
LIMIT 10;

-- complaint categories borough
WITH borough_complaints AS (
    SELECT
        borough,
        complaint_type,
        COUNT(*) AS total_requests
    FROM service_requests
    GROUP BY
        borough,
        complaint_type
),

ranked_complaints AS (
    SELECT
        borough,
        complaint_type,
        total_requests,
        RANK() OVER (
            PARTITION BY borough
            ORDER BY total_requests DESC
        ) AS complaint_rank
    FROM borough_complaints
)

SELECT
    borough,
    complaint_type,
    total_requests,
    complaint_rank
FROM ranked_complaints
WHERE complaint_rank <= 3
ORDER BY
    borough,
    complaint_rank;



-- status distribution
SELECT
    status,
    COUNT(*) AS total_requests,

    ROUND(
        COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (),
        2
    ) AS percentage_of_requests

FROM service_requests

GROUP BY status

ORDER BY total_requests DESC;

-- agency performance 
SELECT
    agency,
    COUNT(*) AS total_requests,

    COUNT(*) FILTER (
        WHERE status = 'Closed'
    ) AS closed_requests,

    ROUND(
        COUNT(*) FILTER (
            WHERE status = 'Closed'
        ) * 100.0 / COUNT(*),
        2
    ) AS closure_percentage

FROM service_requests

GROUP BY agency

ORDER BY total_requests DESC
LIMIT 15;



-- resolution time
SELECT
    complaint_type,
    COUNT(*) AS closed_requests,

    ROUND(
        AVG(
            EXTRACT(EPOCH FROM (closed_date - created_date)) / 3600
        )::NUMERIC,
        2
    ) AS avg_resolution_hours,

    ROUND(
        PERCENTILE_CONT(0.50) WITHIN GROUP (
            ORDER BY EXTRACT(EPOCH FROM (closed_date - created_date)) / 3600
        )::NUMERIC,
        2
    ) AS median_resolution_hours

FROM service_requests

WHERE
    status = 'Closed'
    AND created_date IS NOT NULL
    AND closed_date IS NOT NULL
    AND closed_date >= created_date

GROUP BY complaint_type

HAVING COUNT(*) >= 1000

ORDER BY median_resolution_hours DESC;



-- resolution time analysis for requests closed near 60 days
SELECT
    complaint_type,
    COUNT(*) AS requests_closed_near_60_days,

    ROUND(
        AVG(
            EXTRACT(EPOCH FROM (closed_date - created_date)) / 3600
        )::NUMERIC,
        2
    ) AS avg_resolution_hours

FROM service_requests

WHERE
    status = 'Closed'
    AND created_date IS NOT NULL
    AND closed_date IS NOT NULL
    AND closed_date >= created_date
    AND ABS(
        EXTRACT(EPOCH FROM (closed_date - created_date)) / 3600 - 1440
    ) <= 1

GROUP BY complaint_type

HAVING COUNT(*) >= 10

ORDER BY requests_closed_near_60_days DESC;