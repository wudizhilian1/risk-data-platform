-- 文件: sql/benchmark/02_channel_compare.sql
-- 查询最近一天的渠道申请占比
--SET hive.exec.mode.local.auto.input.files.max=1000;
--set hive.exec.mode.local.auto=true;
--set hive.mapred.local.mem=8192;
--set hive.auto.convert.join=false;
SELECT
    channel,
    SUM(total_applies) AS total_applies,
    SUM(approved) AS approved,
    ROUND(SUM(approved) / SUM(total_applies), 4) AS pass_rate,
    ROUND(SUM(total_applies) * 100.0 / SUM(SUM(total_applies)) OVER(), 2) AS apply_share
FROM risk_db.ads_channel_compare
WHERE apply_date = (SELECT MAX(apply_date) FROM risk_db.ads_channel_compare)
GROUP BY channel
ORDER BY total_applies DESC;