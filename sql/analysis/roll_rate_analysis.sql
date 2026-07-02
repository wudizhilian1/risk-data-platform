-- 迁徙率分析：各逾期阶段（M0/M1/M2/M3+）之间的流转矩阵
-- 适用于按月观测的贷后资产质量监控

WITH monthly_status AS (
    -- 取每笔贷款每个还款期数的逾期状态
    SELECT
        apply_id,
        period_no,
        DATE_FORMAT(due_date, 'yyyy-MM') AS obs_month,
        CASE
            WHEN overdue_days = 0 THEN 'M0'
            WHEN overdue_days <= 30 THEN 'M1'
            WHEN overdue_days <= 60 THEN 'M2'
            ELSE 'M3+'
        END AS status
    FROM dwd_repayment
    WHERE data_quality = 1
),
status_with_prev AS (
    -- 用窗口函数关联上一期的状态
    SELECT
        apply_id,
        obs_month,
        status,
        LAG(status, 1) OVER (PARTITION BY apply_id ORDER BY period_no) AS prev_status
    FROM monthly_status
)
-- 计算期初状态 → 期末状态的计数（流转矩阵）
SELECT
    prev_status AS from_status,
    status AS to_status,
    COUNT(*) AS cnt
FROM status_with_prev
WHERE prev_status IS NOT NULL
GROUP BY prev_status, status
ORDER BY prev_status, status;