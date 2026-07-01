-- ADS 应用数据层建表：风控日报、渠道对比、用户风险分级
-- 依赖：DWS 层 dws_apply_daily、dws_user_summary，DWD 层 dwd_repayment

USE risk_db;

-- ==================== 风控日报表 ====================
CREATE TABLE IF NOT EXISTS ads_risk_daily (
    dt                  STRING      COMMENT '统计日期',
    total_applies       BIGINT      COMMENT '申请总数',
    approved            BIGINT      COMMENT '通过数',
    pass_rate           DECIMAL(5,4) COMMENT '通过率',
    total_approved_amount DECIMAL(18,2) COMMENT '放款总额（当日通过申请金额）',
    total_repayments    BIGINT      COMMENT '当日放款的还款记录总数',
    overdue_count       BIGINT      COMMENT '逾期记录数（逾期天数>0）',
    overdue_rate        DECIMAL(5,4) COMMENT '逾期率',
    etl_date            STRING      COMMENT 'ETL处理日期'
)
COMMENT '风控日报核心指标（ADS层）'
STORED AS TEXTFILE;

-- ==================== 渠道对比表 ====================
CREATE TABLE IF NOT EXISTS ads_channel_compare (
    apply_date          STRING      COMMENT '申请日期',
    channel             STRING      COMMENT '进件渠道',
    total_applies       BIGINT      COMMENT '申请总数',
    approved            BIGINT      COMMENT '通过数',
    pass_rate           DECIMAL(5,4) COMMENT '通过率',
    total_approved_amount DECIMAL(18,2) COMMENT '放款总额',
    apply_share         DECIMAL(5,4) COMMENT '当日该渠道申请占比',
    etl_date            STRING      COMMENT 'ETL处理日期'
)
COMMENT '各渠道风控指标对比（ADS层）'
PARTITIONED BY (dt STRING COMMENT '按申请日期分区')
STORED AS TEXTFILE;

-- ==================== 用户风险分级表 ====================
CREATE TABLE IF NOT EXISTS ads_user_risk_level (
    user_id             STRING      COMMENT '用户ID',
    total_applies       BIGINT      COMMENT '累计申请次数',
    pass_rate           DECIMAL(5,4) COMMENT '通过率',
    is_overdue          INT         COMMENT '是否有逾期',
    risk_level          STRING      COMMENT '风险等级（A/B/C/D）',
    etl_date            STRING      COMMENT 'ETL处理日期'
)
COMMENT '用户风险分级（ADS层）'
STORED AS TEXTFILE;

-- 验证
SHOW TABLES LIKE 'ads*';
DESCRIBE ads_risk_daily;
DESCRIBE ads_channel_compare;
DESCRIBE ads_user_risk_level;