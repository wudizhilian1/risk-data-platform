-- 文件: sql/benchmark/01_daily_summary.sql
-- 查询最近 30 天的风控日报数据
SELECT
    dt,
    total_applies,
    approved,
    pass_rate,
    overdue_rate
FROM risk_db.ads_risk_daily
WHERE dt >= DATE_SUB(CURRENT_DATE(), 30)
ORDER BY dt DESC;