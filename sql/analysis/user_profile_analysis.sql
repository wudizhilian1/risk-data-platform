-- 用户画像分析：多维度用户分层与风险特征
-- 数据来源：dwd_user_profile + dwd_loan_apply + dwd_repayment

-- 1. 年龄分层：不同年龄段用户的通过率和逾期率
SELECT
    CASE
        WHEN age < 25 THEN '18-24岁'
        WHEN age < 35 THEN '25-34岁'
        WHEN age < 45 THEN '35-44岁'
        WHEN age < 55 THEN '45-54岁'
        ELSE '55岁以上'
    END AS age_group,
    COUNT(DISTINCT a.apply_id) AS apply_cnt,
    ROUND(SUM(CASE WHEN a.result = '通过' THEN 1 ELSE 0 END) / COUNT(*), 4) AS pass_rate,
    ROUND(SUM(CASE WHEN r.overdue_days > 0 THEN 1 ELSE 0 END) / COUNT(DISTINCT a.apply_id), 4) AS overdue_rate
FROM dwd_loan_apply a
JOIN dwd_user_profile u ON a.user_id = u.user_id
LEFT JOIN dwd_repayment r ON a.apply_id = r.apply_id
GROUP BY age_group
ORDER BY overdue_rate DESC;

-- 2. 收入等级 × 学历的交叉风险分析
SELECT
    u.income_level,
    u.education,
    COUNT(DISTINCT a.apply_id) AS apply_cnt,
    ROUND(SUM(CASE WHEN a.result = '通过' THEN 1 ELSE 0 END) / COUNT(*), 4) AS pass_rate,
    ROUND(AVG(r.overdue_days), 2) AS avg_overdue_days
FROM dwd_loan_apply a
JOIN dwd_user_profile u ON a.user_id = u.user_id
LEFT JOIN dwd_repayment r ON a.apply_id = r.apply_id
GROUP BY u.income_level, u.education
ORDER BY avg_overdue_days DESC
LIMIT 10;

-- 3. 高风险用户画像特征提取（逾期 > 3 次的用户）
SELECT
    u.education,
    u.occupation,
    u.income_level,
    COUNT(DISTINCT u.user_id) AS high_risk_cnt
FROM (
    SELECT user_id, COUNT(*) AS overdue_times
    FROM dwd_repayment
    WHERE overdue_days > 0
    GROUP BY user_id
    HAVING COUNT(*) > 3
) hr
JOIN dwd_user_profile u ON hr.user_id = u.user_id
GROUP BY u.education, u.occupation, u.income_level
ORDER BY high_risk_cnt DESC;