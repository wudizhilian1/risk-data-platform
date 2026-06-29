-- 创建 DWD 层明细宽表（清洗后数据）
-- 执行前确认 ODS 表已存在且数据完整

USE risk_db;

-- ==================== 用户画像 DWD 表 ====================
CREATE TABLE IF NOT EXISTS dwd_user_profile (
    user_id         STRING      COMMENT '用户唯一标识',
    name            STRING      COMMENT '脱敏姓名',
    gender          STRING      COMMENT '性别',
    age             INT         COMMENT '年龄(已清洗,18-65)',
    id_province     STRING      COMMENT '身份证归属省份',
    id_city         STRING      COMMENT '身份证归属城市',
    education       STRING      COMMENT '学历(已标准化)',
    marital_status  STRING      COMMENT '婚姻状态',
    occupation      STRING      COMMENT '职业类型',
    income_level    STRING      COMMENT '收入等级',
    credit_score    INT         COMMENT '信用分(已清洗,300-850)',
    reg_time        STRING      COMMENT '注册时间',
    etl_date        STRING      COMMENT 'ETL处理日期',
    data_source     STRING      COMMENT '数据来源标记'
)
COMMENT '用户画像明细宽表（DWD层-已清洗去重）'
STORED AS TEXTFILE;

-- ==================== 贷款申请 DWD 表 ====================
CREATE TABLE IF NOT EXISTS dwd_loan_apply (
    apply_id        STRING      COMMENT '申请唯一标识',
    user_id         STRING      COMMENT '关联用户ID',
    apply_time      STRING      COMMENT '申请时间(已标准化)',
    apply_amount    DECIMAL(10,2) COMMENT '申请金额(已清洗,>0)',
    apply_term      INT         COMMENT '申请期限(月)',
    apply_purpose   STRING      COMMENT '借款目的',
    device_id       STRING      COMMENT '申请设备ID',
    ip_address      STRING      COMMENT '申请IP',
    channel         STRING      COMMENT '进件渠道',
    result          STRING      COMMENT '审批结果',
    refuse_reason   STRING      COMMENT '拒绝原因',
    etl_date        STRING      COMMENT 'ETL处理日期',
    data_quality    INT         COMMENT '数据质量标记(1=正常,0=异常)'
)
COMMENT '贷款申请明细宽表（DWD层-已清洗去重）'
PARTITIONED BY (dt STRING COMMENT '按申请日期分区')
STORED AS TEXTFILE;

-- ==================== 还款记录 DWD 表 ====================
CREATE TABLE IF NOT EXISTS dwd_repayment (
    repay_id        STRING      COMMENT '还款记录唯一ID',
    apply_id        STRING      COMMENT '关联申请ID',
    user_id         STRING      COMMENT '关联用户ID',
    loan_date       STRING      COMMENT '放款日期(已标准化)',
    period_no       INT         COMMENT '还款期数',
    due_date        STRING      COMMENT '应还日期',
    repay_date      STRING      COMMENT '实还日期',
    due_amount      DECIMAL(10,2) COMMENT '应还总额(已清洗,>=0)',
    repay_amount    DECIMAL(10,2) COMMENT '实还总额(已清洗,>=0)',
    overdue_days    INT         COMMENT '逾期天数(已清洗,>=0)',
    etl_date        STRING      COMMENT 'ETL处理日期',
    data_quality    INT         COMMENT '数据质量标记(1=正常,0=异常)'
)
COMMENT '还款记录明细宽表（DWD层-已清洗去重）'
PARTITIONED BY (dt STRING COMMENT '按放款日期分区')
STORED AS TEXTFILE;

-- 验证
SHOW TABLES LIKE 'dwd*';
DESCRIBE dwd_user_profile;
DESCRIBE dwd_loan_apply;
DESCRIBE dwd_repayment;