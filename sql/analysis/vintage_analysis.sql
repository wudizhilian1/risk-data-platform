-- Vintage 账龄分析：按放款月份分组，计算各账龄月累计逾期率
-- 逾期定义：用户在观察期内至少有一期 overdue_days > 0 即标记为坏样本

WITH loan_cohort AS (
    SELECT
        apply_id,
        user_id,
        SUBSTR(loan_date, 1, 7) AS cohort_month,  -- 放款月份
        period_no AS month_on_book,
        CASE WHEN overdue_days > 0 THEN 1 ELSE 0 END AS overdue_flag
    FROM dwd_repayment
    WHERE data_quality = 1
),
loan_level AS (
    SELECT
        apply_id,
        cohort_month,
        month_on_book,
        MAX(overdue_flag) OVER (PARTITION BY apply_id) AS ever_overdue  -- 该笔借款是否曾逾期
    FROM loan_cohort
)
SELECT
    cohort_month,
    month_on_book,
    COUNT(DISTINCT apply_id) AS total_loans,
    SUM(CASE WHEN ever_overdue = 1 THEN 1 ELSE 0 END) AS bad_loans,
    ROUND(SUM(CASE WHEN ever_overdue = 1 THEN 1 ELSE 0 END) / COUNT(DISTINCT apply_id), 4) AS cumulative_bad_rate
FROM loan_level
GROUP BY cohort_month, month_on_book
ORDER BY cohort_month, month_on_book;