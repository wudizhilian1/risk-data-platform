#!/bin/bash
# Doris ADS 层数据导入脚本
# 用法: bash scripts/doris/import_ads_data.sh

set -e

DORIS_HOST="127.0.0.1:8030"
DORIS_USER="root"
DORIS_PASS=""                          # 空密码
EXPORT_DIR="/tmp/doris_import"
HIVE_BEELINE="beeline -u jdbc:hive2://localhost:10000 -n root"

echo "====== 1. 从 Hive 导出 CSV 数据 ======"
mkdir -p ${EXPORT_DIR}

# 导出 ads_risk_daily
echo "导出 ads_risk_daily..."
${HIVE_BEELINE} -e "
SET hive.exec.mode.local.auto=true;
SET hive.exec.mode.local.auto.input.files.max=100;
USE risk_db;
INSERT OVERWRITE DIRECTORY '/tmp/ads_risk_daily_export'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
SELECT * FROM ads_risk_daily ORDER BY dt;
"
hdfs dfs -getmerge /tmp/ads_risk_daily_export ${EXPORT_DIR}/ads_risk_daily.csv
echo "  行数: $(wc -l < ${EXPORT_DIR}/ads_risk_daily.csv)"

# 导出 ads_channel_compare
echo "导出 ads_channel_compare..."
${HIVE_BEELINE} -e "
SET hive.exec.mode.local.auto=true;
SET hive.exec.mode.local.auto.input.files.max=1000;
USE risk_db;
INSERT OVERWRITE DIRECTORY '/tmp/ads_channel_compare_export'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
SELECT apply_date, channel, total_applies, approved, pass_rate,
       total_approved_amount, apply_share, etl_date
FROM ads_channel_compare
ORDER BY apply_date, channel;
"
hdfs dfs -getmerge /tmp/ads_channel_compare_export ${EXPORT_DIR}/ads_channel_compare.csv
echo "  行数: $(wc -l < ${EXPORT_DIR}/ads_channel_compare.csv)"

echo "====== 2. Stream Load 导入 Doris ======"

# 导入 ads_risk_daily
echo "导入 ads_risk_daily..."
curl -s --location-trusted -u ${DORIS_USER}:${DORIS_PASS} \
  -H "label:ads_risk_daily_$(date +%s)" \
  -H "column_separator:," \
  -H "format:csv" \
  -T ${EXPORT_DIR}/ads_risk_daily.csv \
  http://${DORIS_HOST}/api/risk_db/ads_risk_daily/_stream_load
echo ""

# 导入 ads_channel_compare
echo "导入 ads_channel_compare..."
curl -s --location-trusted -u ${DORIS_USER}:${DORIS_PASS} \
  -H "label:ads_channel_compare_$(date +%s)" \
  -H "column_separator:," \
  -H "format:csv" \
  -T ${EXPORT_DIR}/ads_channel_compare.csv \
  http://${DORIS_HOST}/api/risk_db/ads_channel_compare/_stream_load
echo ""

echo "====== 3. 验证导入结果 ======"
mysql -h 127.0.0.1 -P 9030 -u root -e "
USE risk_db;
SELECT 'ads_risk_daily' AS table_name, count(*) AS row_count FROM ads_risk_daily
UNION ALL
SELECT 'ads_channel_compare' AS table_name, count(*) AS row_count FROM ads_channel_compare;
"

echo "数据导入完成！"