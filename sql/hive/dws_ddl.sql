-- DWS 层建表：核心业务指标汇总
-- 依赖：DWD 层 dwd_loan_apply、dwd_repayment、dwd_user_profile 已就绪

USE risk_db;

-- ==================== 每日申请指标汇总表（按渠道） ====================
CREATE TABLE IF NOT EXISTS dws_apply_daily (
    apply_date      STRING      COMMENT '申请日期',
    channel         STRING      COMMENT '进件渠道',
    total_applies   BIGINT      COMMENT '申请总数',
    approved        BIGINT      COMMENT '通过数',
    rejected        BIGINT      COMMENT '拒绝数',
    pass_rate       DECIMAL(5,4) COMMENT '通过率',
    reject_rate     DECIMAL(5,4) COMMENT '拒绝率',
    total_amount    DECIMAL(18,2) COMMENT '申请总金额',
    avg_amount      DECIMAL(18,2) COMMENT '平均申请金额',
    approved_amount DECIMAL(18,2) COMMENT '放款总额（通过申请金额）',
    etl_date        STRING      COMMENT 'ETL处理日期'
)
COMMENT '每日各渠道申请指标汇总（DWS层）'
PARTITIONED BY (dt STRING COMMENT '按申请日期分区')
STORED AS TEXTFILE;

-- ==================== 用户行为汇总表 ====================
CREATE TABLE IF NOT EXISTS dws_user_summary (
    user_id         STRING      COMMENT '用户唯一标识',
    total_applies   BIGINT      COMMENT '累计申请次数',
    approved_count  BIGINT      COMMENT '通过次数',
    rejected_count  BIGINT      COMMENT '拒绝次数',
    pass_rate       DECIMAL(5,4) COMMENT '通过率',
    total_amount    DECIMAL(18,2) COMMENT '累计申请金额',
    approved_amount DECIMAL(18,2) COMMENT '累计放款金额',
    last_apply_time STRING      COMMENT '最近申请时间',
    is_overdue      INT         COMMENT '是否有逾期记录（1=是，0=否）',
    etl_date        STRING      COMMENT 'ETL处理日期'
)
COMMENT '用户维度申请行为汇总（DWS层）'
STORED AS TEXTFILE;

-- 验证
SHOW TABLES LIKE 'dws*';
DESCRIBE dws_apply_daily;
DESCRIBE dws_user_summary;