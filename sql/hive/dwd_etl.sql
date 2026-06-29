-- DWD 层 ETL 脚本：去重、异常值清洗、字段标准化
-- 依赖：ODS 层三张表已加载完成

USE risk_db;

-- 分区与性能参数
SET hive.exec.dynamic.partition=true;
SET hive.exec.dynamic.partition.mode=nonstrict;
SET hive.exec.max.dynamic.partitions=10000;
SET hive.exec.max.dynamic.partitions.pernode=5000;
SET mapreduce.job.reduces=10;

-- ==================== 1. 用户画像清洗 ====================
INSERT OVERWRITE TABLE dwd_user_profile
SELECT
    user_id,
    name,
    gender,
    CASE
        WHEN age >= 18 AND age <= 65 THEN age
        ELSE NULL
    END AS age,                                          -- 异常年龄置NULL
    id_province,
    id_city,
    CASE
        WHEN education IN ('高中及以下','大专','本科','硕士','博士') THEN education
        ELSE '未知'
    END AS education,                                     -- 学历标准化
    marital_status,
    occupation,
    income_level,
    CASE
        WHEN credit_score >= 300 AND credit_score <= 850 THEN credit_score
        ELSE NULL
    END AS credit_score,                                  -- 异常信用分置NULL
    reg_time,
    current_date() AS etl_date,
    'ods_csv' AS data_source
FROM (
    SELECT *,
        ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY reg_time DESC) AS rn
    FROM ods_user_profile
) t
WHERE rn = 1;                                              -- 按user_id去重，保留最新注册时间

-- ==================== 2. 贷款申请清洗 ====================
INSERT OVERWRITE TABLE dwd_loan_apply PARTITION(dt)
SELECT
    apply_id,
    user_id,
    apply_time,                                            -- 时间格式保留原始，后续分析再转换
    CASE
        WHEN apply_amount > 0 AND apply_amount <= 200000 THEN apply_amount
        ELSE NULL
    END AS apply_amount,                                   -- 异常金额置NULL
    CASE
        WHEN apply_term IN (3,6,12,24) THEN apply_term
        ELSE NULL
    END AS apply_term,                                     -- 异常期限置NULL
    apply_purpose,
    device_id,
    ip_address,
    channel,
    result,
    CASE
        WHEN result = '通过' THEN NULL
        ELSE refuse_reason
    END AS refuse_reason,                                  -- 通过的申请拒绝原因应为空
    current_date() AS etl_date,
    CASE
        WHEN apply_amount > 0 AND apply_amount <= 200000
         AND apply_term IN (3,6,12,24) THEN 1
        ELSE 0
    END AS data_quality,                                   -- 数据质量标记
    substr(apply_time, 1, 10) AS dt                        -- 分区字段
FROM (
    SELECT *,
        ROW_NUMBER() OVER (PARTITION BY apply_id ORDER BY apply_time DESC) AS rn
    FROM ods_loan_apply
) t
WHERE rn = 1;                                              -- 按apply_id去重

-- ==================== 3. 还款记录清洗 ====================
INSERT OVERWRITE TABLE dwd_repayment PARTITION(dt)
SELECT
    repay_id,
    apply_id,
    user_id,
    loan_date,
    period_no,
    due_date,
    repay_date,
    CASE
        WHEN due_amount >= 0 THEN due_amount
        ELSE NULL
    END AS due_amount,
    CASE
        WHEN repay_amount >= 0 THEN repay_amount
        ELSE NULL
    END AS repay_amount,
    CASE
        WHEN overdue_days >= 0 THEN overdue_days
        ELSE NULL
    END AS overdue_days,
    current_date() AS etl_date,
    CASE
        WHEN due_amount >= 0 AND repay_amount >= 0 AND overdue_days >= 0 THEN 1
        ELSE 0
    END AS data_quality,
    substr(loan_date, 1, 10) AS dt
FROM (
    SELECT *,
        ROW_NUMBER() OVER (PARTITION BY repay_id ORDER BY loan_date DESC) AS rn
    FROM ods_repayment
) t
WHERE rn = 1;

-- ==================== 数据质量报告 ====================
SELECT '=== DWD 数据质量报告 ===' AS report;

SELECT 'dwd_user_profile' AS table_name,
       count(*) AS total_rows,
       count(DISTINCT user_id) AS unique_users,
       sum(CASE WHEN age IS NULL THEN 1 ELSE 0 END) AS null_age,
       sum(CASE WHEN credit_score IS NULL THEN 1 ELSE 0 END) AS null_credit
FROM dwd_user_profile
UNION ALL
SELECT 'dwd_loan_apply',
       count(*),
       count(DISTINCT apply_id),
       sum(CASE WHEN apply_amount IS NULL THEN 1 ELSE 0 END),
       sum(CASE WHEN apply_term IS NULL THEN 1 ELSE 0 END)
FROM dwd_loan_apply
UNION ALL
SELECT 'dwd_repayment',
       count(*),
       count(DISTINCT repay_id),
       sum(CASE WHEN due_amount IS NULL THEN 1 ELSE 0 END),
       sum(CASE WHEN overdue_days IS NULL THEN 1 ELSE 0 END)
FROM dwd_repayment;

SELECT '=== 数据异常率 ===' AS report;
SELECT
    'dwd_loan_apply' AS table_name,
    round(sum(CASE WHEN data_quality = 0 THEN 1 ELSE 0 END) / count(*) * 100, 2) AS abnormal_pct
FROM dwd_loan_apply
UNION ALL
SELECT
    'dwd_repayment',
    round(sum(CASE WHEN data_quality = 0 THEN 1 ELSE 0 END) / count(*) * 100, 2)
FROM dwd_repayment;