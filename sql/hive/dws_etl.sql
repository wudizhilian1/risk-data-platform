-- DWS 层 ETL：从 DWD 层明细数据聚合核心指标
-- 依赖：dwd_loan_apply、dwd_repayment 已清洗

USE risk_db;

SET hive.exec.dynamic.partition=true;
SET hive.exec.dynamic.partition.mode=nonstrict;
SET hive.exec.max.dynamic.partitions=10000;
SET hive.exec.max.dynamic.partitions.pernode=5000;
SET mapreduce.job.reduces=1;
SET mapreduce.map.java.opts=-Xmx4096m;
SET mapreduce.reduce.java.opts=-Xmx4096m;
SET hive.exec.mode.local.auto.inputbytes.max=1342177280;   -- 1.25GB
SET hive.exec.mode.local.auto.input.files.max=1000;


set hive.auto.convert.join=false;
set hive.auto.convert.join.noconditionaltask=false;
set hive.mapjoin.bucket.cache.size=0;
set hive.mapred.local.mem=8192;
set hive.exec.mode.local.auto=true;
-- ==================== 1. 每日申请指标汇总 ====================
INSERT OVERWRITE TABLE dws_apply_daily PARTITION(dt)
SELECT
    substr(apply_time, 1, 10) AS apply_date,
    channel,
    COUNT(*) AS total_applies,
    SUM(CASE WHEN result = '通过' THEN 1 ELSE 0 END) AS approved,
    SUM(CASE WHEN result = '拒绝' THEN 1 ELSE 0 END) AS rejected,
    ROUND(
        SUM(CASE WHEN result = '通过' THEN 1 ELSE 0 END) / COUNT(*),
        4
    ) AS pass_rate,
    ROUND(
        SUM(CASE WHEN result = '拒绝' THEN 1 ELSE 0 END) / COUNT(*),
        4
    ) AS reject_rate,
    SUM(COALESCE(apply_amount, 0)) AS total_amount,
    ROUND(AVG(COALESCE(apply_amount, 0)), 2) AS avg_amount,
    SUM(CASE WHEN result = '通过' THEN COALESCE(apply_amount, 0) ELSE 0 END) AS approved_amount,
    current_date() AS etl_date,
    substr(apply_time, 1, 10) AS dt
FROM dwd_loan_apply
WHERE data_quality = 1
GROUP BY substr(apply_time, 1, 10), channel;

-- ==================== 2. 用户行为汇总 ====================
INSERT OVERWRITE TABLE dws_user_summary
SELECT
    a.user_id,
    a.total_applies,
    a.approved_count,
    a.rejected_count,
    ROUND(
        CASE WHEN a.total_applies > 0 THEN a.approved_count / a.total_applies ELSE 0 END,
        4
    ) AS pass_rate,
    a.total_amount,
    a.approved_amount,
    a.last_apply_time,
    CASE WHEN b.user_id IS NOT NULL THEN 1 ELSE 0 END AS is_overdue,
    current_date() AS etl_date
FROM (
    SELECT
        user_id,
        COUNT(*) AS total_applies,
        SUM(CASE WHEN result = '通过' THEN 1 ELSE 0 END) AS approved_count,
        SUM(CASE WHEN result = '拒绝' THEN 1 ELSE 0 END) AS rejected_count,
        SUM(COALESCE(apply_amount, 0)) AS total_amount,
        SUM(CASE WHEN result = '通过' THEN COALESCE(apply_amount, 0) ELSE 0 END) AS approved_amount,
        MAX(apply_time) AS last_apply_time
    FROM dwd_loan_apply
    WHERE data_quality = 1
    GROUP BY user_id
) a
LEFT JOIN (
    SELECT DISTINCT user_id
    FROM dwd_repayment
    WHERE overdue_days > 0 AND data_quality = 1
) b ON a.user_id = b.user_id;

-- ==================== 数据验证 ====================
SELECT '=== DWS 每日指标验证（最近5天） ===' AS info;
SELECT * FROM dws_apply_daily WHERE dt >= '2024-06-01' ORDER BY dt DESC LIMIT 10;

SELECT '=== DWS 用户汇总验证（Top 10 申请次数） ===' AS info;
SELECT * FROM dws_user_summary ORDER BY total_applies DESC LIMIT 10;

SELECT '=== 指标核对：DWS 总申请数 vs DWD 总记录数 ===' AS info;
SELECT
    'DWS汇总' AS source,
    SUM(total_applies) AS total
FROM dws_apply_daily
UNION ALL
SELECT
    'DWD明细',
    COUNT(*)
FROM dwd_loan_apply
WHERE data_quality = 1;