-- 文件: sql/benchmark/05_high_risk_users.sql
-- 查询逾期次数最多的 Top 20 用户
--SET hive.exec.mode.local.auto.input.files.max=1000;
--set hive.exec.mode.local.auto=true;
--set hive.mapred.local.mem=8192;
--set hive.auto.convert.join=false;
SELECT
    r.user_id,
    COUNT(*) AS overdue_times,
    u.total_applies,
    u.pass_rate
FROM risk_db.dwd_repayment r
LEFT JOIN risk_db.dws_user_summary u ON r.user_id = u.user_id
WHERE r.overdue_days > 0 AND r.data_quality = 1
GROUP BY r.user_id, u.total_applies, u.pass_rate
ORDER BY overdue_times DESC
LIMIT 20;