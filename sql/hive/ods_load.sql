SET hive.exec.dynamic.partition=true;
SET hive.exec.dynamic.partition.mode=nonstrict;
SET hive.exec.max.dynamic.partitions=10000;      -- 总分区数上限
SET hive.exec.max.dynamic.partitions.pernode=5000; -- 每个节点最大分区数
SET mapreduce.job.reduces=10;   -- 增大 Reduce 数量（根据数据量调整）
USE risk_db;

-- 用户表（无分区）
LOAD DATA LOCAL INPATH '/root/data/user_profile.csv' OVERWRITE INTO TABLE ods_user_profile;

-- 申请临时表
CREATE TABLE IF NOT EXISTS tmp_loan_apply (
    apply_id string, user_id string, apply_time string, apply_amount decimal(10,2),
    apply_term int, apply_purpose string, device_id string, ip_address string,
    channel string, result string, refuse_reason string
) ROW FORMAT DELIMITED FIELDS TERMINATED BY ',' STORED AS TEXTFILE
TBLPROPERTIES ('skip.header.line.count'='1');

LOAD DATA LOCAL INPATH '/root/data/loan_apply.csv' OVERWRITE INTO TABLE tmp_loan_apply;

SET hive.exec.dynamic.partition=true;
SET hive.exec.dynamic.partition.mode=nonstrict;

INSERT OVERWRITE TABLE ods_loan_apply PARTITION(dt)
SELECT apply_id, user_id, apply_time, apply_amount, apply_term, apply_purpose,
       device_id, ip_address, channel, result, refuse_reason,
       substr(apply_time, 1, 10) as dt
FROM tmp_loan_apply;

-- 还款临时表
CREATE TABLE IF NOT EXISTS tmp_repayment (
    repay_id string, apply_id string, user_id string, loan_date string,
    period_no int, due_date string, repay_date string, due_amount decimal(10,2),
    repay_amount decimal(10,2), overdue_days int
) ROW FORMAT DELIMITED FIELDS TERMINATED BY ',' STORED AS TEXTFILE
TBLPROPERTIES ('skip.header.line.count'='1');

LOAD DATA LOCAL INPATH '/root/data/repayment.csv' OVERWRITE INTO TABLE tmp_repayment;

INSERT OVERWRITE TABLE ods_repayment PARTITION(dt)
SELECT repay_id, apply_id, user_id, loan_date, period_no, due_date, repay_date,
       due_amount, repay_amount, overdue_days,
       substr(loan_date, 1, 10) as dt
FROM tmp_repayment;

-- 清理临时表
DROP TABLE IF EXISTS tmp_loan_apply;
DROP TABLE IF EXISTS tmp_repayment;