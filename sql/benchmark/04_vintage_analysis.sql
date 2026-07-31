-- 文件: sql/benchmark/04_vintage_analysis.sql
-- Vintage 账龄分析
WITH loan_cohort AS (
    SELECT
        apply_id,
        SUBSTR(loan_date, 1, 7) AS cohort_month,
        period_no AS month_on_book,
        CASE WHEN overdue_days > 0 THEN 1 ELSE 0 END AS overdue_flag
    FROM risk_db.dwd_repayment
    WHERE data_quality = 1
),
loan_level AS (
    SELECT
        apply_id,
        cohort_month,
        month_on_book,
        MAX(overdue_flag) OVER (PARTITION BY apply_id) AS ever_overdue
    FROM loan_cohort
)
SELECT
    cohort_month,
    month_on_book,
    COUNT(DISTINCT apply_id) AS total_loans,
    SUM(ever_overdue) AS bad_loans,
    ROUND(SUM(ever_overdue) / COUNT(DISTINCT apply_id), 4) AS cumulative_bad_rate
FROM loan_level
GROUP BY cohort_month, month_on_book
ORDER BY cohort_month, month_on_book
LIMIT 20;