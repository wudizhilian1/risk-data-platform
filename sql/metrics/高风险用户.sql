-- 逾期次数最多的前20名用户（含申请行为特征）
SELECT
    r.user_id,
    r.overdue_times,
    u.total_applies,
    u.pass_rate,
    u.is_overdue
FROM (
    SELECT
        user_id,
        COUNT(*) AS overdue_times
    FROM dwd_repayment
    WHERE overdue_days > 0 AND data_quality = 1
    GROUP BY user_id
) r
LEFT JOIN dws_user_summary u ON r.user_id = u.user_id
ORDER BY r.overdue_times DESC
LIMIT 20;