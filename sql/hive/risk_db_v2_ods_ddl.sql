CREATE DATABASE IF NOT EXISTS risk_db_v2;
USE risk_db_v2;

-- 用户画像表
CREATE TABLE ods_user_profile (
    user_id STRING, name STRING, gender STRING, age INT,
    id_province STRING, id_city STRING, education STRING,
    marital_status STRING, occupation STRING, income_level STRING,
    credit_score INT, reg_time STRING
) ROW FORMAT DELIMITED FIELDS TERMINATED BY ',' STORED AS TEXTFILE;

-- 贷款申请表
CREATE TABLE ods_loan_apply (
    apply_id STRING, user_id STRING, apply_time STRING,
    apply_amount DECIMAL(10,2), apply_term INT, apply_purpose STRING,
    device_id STRING, ip_address STRING, channel STRING,
    result STRING, refuse_reason STRING
) PARTITIONED BY (dt STRING)
ROW FORMAT DELIMITED FIELDS TERMINATED BY ',' STORED AS TEXTFILE;

-- 目标表（用于建模）
CREATE TABLE model_dataset (
    apply_id STRING, user_id STRING, apply_amount DECIMAL(10,2),
    age INT, education STRING, marital_status STRING,
    occupation STRING, income_level STRING, credit_score INT,
    target INT
) ROW FORMAT DELIMITED FIELDS TERMINATED BY ',' STORED AS TEXTFILE;