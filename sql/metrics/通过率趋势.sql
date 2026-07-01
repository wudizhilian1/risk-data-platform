-- 近30天申请量、通过量、通过率趋势
-- 数据来源：dws_apply_daily（已按日+渠道汇总，此处汇总到日维度）

SELECT
    dt,
    SUM(total_applies) AS apply_cnt,
    SUM(approved) AS approved_cnt,
    ROUND(SUM(approved) / SUM(total_applies), 4) AS pass_rate
FROM dws_apply_daily
WHERE dt >= DATE_SUB(CURRENT_DATE(), 30)
GROUP BY dt
ORDER BY dt;