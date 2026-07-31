-- 文件: sql/benchmark/03_overdue_ratio.sql
-- 计算每日逾期率及其环比变化
SELECT
    dt,
    overdue_rate,
    LAG(overdue_rate, 1, NULL) OVER (ORDER BY dt) AS prev_overdue_rate,
    ROUND(overdue_rate - LAG(overdue_rate, 1, NULL) OVER (ORDER BY dt), 4) AS change
FROM risk_db.ads_risk_daily
ORDER BY dt DESC;