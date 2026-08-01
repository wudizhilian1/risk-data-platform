-- ADS 层 ETL：从 DWS/DWD 加工应用指标
-- 依赖：dws_apply_daily, dws_user_summary, dwd_repayment

USE risk_db;

SET hive.exec.dynamic.partition=true;
SET hive.exec.dynamic.partition.mode=nonstrict;
SET hive.exec.max.dynamic.partitions=10000;
SET hive.exec.max.dynamic.partitions.pernode=5000;
SET mapreduce.job.reduces=1;
set mapred.child.java.opts=-Xmx4096m;
set mapreduce.map.memory.mb=4096;
set mapreduce.reduce.memory.mb=4096;
SET mapreduce.map.java.opts=-Xmx4096m;
SET mapreduce.reduce.java.opts=-Xmx4096m;
SET hive.exec.mode.local.auto.inputbytes.max=1342177280;   -- 1.25GB
SET hive.exec.mode.local.auto.input.files.max=1000;


set hive.auto.convert.join=false;
set hive.auto.convert.join.noconditionaltask=false;
set hive.mapjoin.bucket.cache.size=0;
set hive.mapred.local.mem=8192;
set hive.exec.mode.local.auto=true;
-- ==================== 1. 风控日报 ====================
INSERT OVERWRITE TABLE ads_risk_daily
SELECT
    COALESCE(a.dt, b.dt) AS dt,
    COALESCE(a.total_applies, 0) AS total_applies,
    COALESCE(a.approved, 0) AS approved,
    COALESCE(a.pass_rate, 0) AS pass_rate,
    COALESCE(a.total_approved_amount, 0) AS total_approved_amount,
    COALESCE(b.total_repayments, 0) AS total_repayments,
    COALESCE(b.overdue_count, 0) AS overdue_count,
    COALESCE(b.overdue_rate, 0) AS overdue_rate,
    current_date() AS etl_date
FROM (
    -- 从 DWS 日渠道表聚合申请端指标
    SELECT
        dt,
        SUM(total_applies) AS total_applies,
        SUM(approved) AS approved,
        ROUND(SUM(approved) / SUM(total_applies), 4) AS pass_rate,
        SUM(approved_amount) AS total_approved_amount
    FROM dws_apply_daily
    GROUP BY dt
) a
FULL OUTER JOIN (
    -- 从还款明细表聚合逾期指标（按放款日期）
    SELECT
        dt,
        COUNT(*) AS total_repayments,
        SUM(CASE WHEN overdue_days > 0 THEN 1 ELSE 0 END) AS overdue_count,
        ROUND(SUM(CASE WHEN overdue_days > 0 THEN 1 ELSE 0 END) / COUNT(*), 4) AS overdue_rate
    FROM dwd_repayment
    WHERE data_quality = 1
    GROUP BY dt
) b ON a.dt = b.dt;

-- ==================== 2. 渠道对比表 ====================
INSERT OVERWRITE TABLE ads_channel_compare PARTITION(dt)
SELECT
    apply_date,
    channel,
    total_applies,
    approved,
    pass_rate,
    approved_amount AS total_approved_amount,
    ROUND(total_applies / SUM(total_applies) OVER (PARTITION BY apply_date), 4) AS apply_share,
    current_date() AS etl_date,
    apply_date AS dt
FROM (
    SELECT
        apply_date,
        channel,
        total_applies,
        approved,
        pass_rate,
        total_amount,
        avg_amount,
        approved_amount
    FROM dws_apply_daily
) t;

-- ==================== 3. 用户风险分级 ====================
INSERT OVERWRITE TABLE ads_user_risk_level
SELECT
    user_id,
    total_applies,
    pass_rate,
    is_overdue,
    CASE
        WHEN is_overdue = 1 THEN 'D'
        WHEN total_applies > 15 AND pass_rate < 0.4 THEN 'C'
        WHEN total_applies > 15 AND pass_rate >= 0.4 THEN 'B'
        ELSE 'A'
    END AS risk_level,
    current_date() AS etl_date
FROM dws_user_summary;

-- ==================== 数据验证 ====================
SELECT '=== 风控日报样例（最近5天） ===' AS info;
SELECT * FROM ads_risk_daily ORDER BY dt DESC LIMIT 5;

SELECT '=== 渠道对比样例（最近1天） ===' AS info;
SELECT * FROM ads_channel_compare WHERE dt = (SELECT MAX(dt) FROM dws_apply_daily);

SELECT '=== 用户风险等级分布 ===' AS info;
SELECT risk_level, COUNT(*) AS user_cnt
FROM ads_user_risk_level
GROUP BY risk_level
ORDER BY risk_level;

SELECT '=== 指标核对：日报申请总数 vs DWS 汇总总数 ===' AS info;
SELECT
    'ADS日报' AS source,
    SUM(total_applies) AS total
FROM ads_risk_daily
UNION ALL
SELECT
    'DWS日渠道汇总',
    SUM(total_applies)
FROM dws_apply_daily;