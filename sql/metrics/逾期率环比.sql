-- 每日逾期率及其环比变化
-- 数据来源：ads_risk_daily（已含每日逾期率）

SELECT
    dt,
    overdue_rate,
    LAG(overdue_rate, 1) OVER (ORDER BY dt) AS prev_overdue_rate,
    ROUND(overdue_rate - LAG(overdue_rate, 1) OVER (ORDER BY dt), 4) AS change
FROM ads_risk_daily
ORDER BY dt;