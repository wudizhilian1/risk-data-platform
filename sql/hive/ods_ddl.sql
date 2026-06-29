-- 创建数据库（如已存在可忽略）
CREATE DATABASE IF NOT EXISTS risk_db;
USE risk_db;

-- ==================== 用户画像 ODS 表 ====================
CREATE TABLE IF NOT EXISTS ods_user_profile (
    user_id         STRING      COMMENT '用户唯一标识',
    name            STRING      COMMENT '脱敏姓名',
    gender          STRING      COMMENT '性别',
    age             INT         COMMENT '年龄',
    id_province     STRING      COMMENT '身份证归属省份',
    id_city         STRING      COMMENT '身份证归属城市',
    education       STRING      COMMENT '学历',
    marital_status  STRING      COMMENT '婚姻状态',
    occupation      STRING      COMMENT '职业类型',
    income_level    STRING      COMMENT '收入等级',
    credit_score    INT         COMMENT '第三方信用分(300-850)',
    reg_time        STRING      COMMENT '注册时间'
)
COMMENT '用户画像原始数据'
ROW FORMAT DELIMITED
FIELDS TERMINATED BY ','
STORED AS TEXTFILE
TBLPROPERTIES ('skip.header.line.count'='1');

-- ==================== 贷款申请 ODS 表（分区表） ====================
CREATE TABLE IF NOT EXISTS ods_loan_apply (
    apply_id        STRING      COMMENT '申请唯一标识',
    user_id         STRING      COMMENT '关联用户ID',
    apply_time      STRING      COMMENT '申请时间',
    apply_amount    DECIMAL(10,2) COMMENT '申请金额(元)',
    apply_term      INT         COMMENT '申请期限(月)',
    apply_purpose   STRING      COMMENT '借款目的',
    device_id       STRING      COMMENT '申请设备ID',
    ip_address      STRING      COMMENT '申请IP',
    channel         STRING      COMMENT '进件渠道',
    result          STRING      COMMENT '审批结果',
    refuse_reason   STRING      COMMENT '拒绝原因'
)
COMMENT '贷款申请原始数据'
PARTITIONED BY (dt STRING COMMENT '按日期分区，格式yyyy-MM-dd')
ROW FORMAT DELIMITED
FIELDS TERMINATED BY ','
STORED AS TEXTFILE
TBLPROPERTIES ('skip.header.line.count'='1');

-- ==================== 还款记录 ODS 表（分区表） ====================
CREATE TABLE IF NOT EXISTS ods_repayment (
    repay_id        STRING      COMMENT '还款记录唯一ID',
    apply_id        STRING      COMMENT '关联申请ID',
    user_id         STRING      COMMENT '关联用户ID',
    loan_date       STRING      COMMENT '放款日期',
    period_no       INT         COMMENT '还款期数',
    due_date        STRING      COMMENT '应还日期',
    repay_date      STRING      COMMENT '实还日期',
    due_amount      DECIMAL(10,2) COMMENT '应还总额',
    repay_amount    DECIMAL(10,2) COMMENT '实还总额',
    overdue_days    INT         COMMENT '逾期天数'
)
COMMENT '还款记录原始数据'
PARTITIONED BY (dt STRING COMMENT '按日期分区，格式yyyy-MM-dd')
ROW FORMAT DELIMITED
FIELDS TERMINATED BY ','
STORED AS TEXTFILE
TBLPROPERTIES ('skip.header.line.count'='1');

-- ==================== 验证 ====================
SHOW TABLES;
DESCRIBE ods_user_profile;
DESCRIBE ods_loan_apply;
DESCRIBE ods_repayment;