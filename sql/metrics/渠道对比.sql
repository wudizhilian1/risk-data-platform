-- 最近一天各渠道申请占比、通过率、放款金额
-- 可直接查询 ads_channel_compare 表

SELECT
    apply_date,
    channel,
    total_applies,
    approved,
    pass_rate,
    total_approved_amount,
    apply_share
FROM ads_channel_compare
WHERE dt = (SELECT MAX(dt) FROM dws_apply_daily)
ORDER BY total_applies DESC;