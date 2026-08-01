#!/bin/bash
echo "===== 开始执行 DWS 层汇总 ====="
beeline -u jdbc:hive2://localhost:10000 -n root \
  --hiveconf hive.exec.mode.local.auto=true \
  --hiveconf hive.exec.mode.local.auto.input.files.max=1000 \
  --hiveconf hive.mapred.local.mem=8192 \
  -f /root/risk-data-platform/sql/hive/dws_etl.sql

echo "===== 开始执行 ADS 层应用指标 ====="
beeline -u jdbc:hive2://localhost:10000 -n root \
  --hiveconf hive.exec.mode.local.auto=true \
  --hiveconf hive.exec.mode.local.auto.input.files.max=1000 \
  --hiveconf hive.mapred.local.mem=8192 \
  -f /root/risk-data-platform/sql/hive/ads_etl.sql

if [ $? -eq 0 ]; then
    echo "===== 指标计算成功 ====="
    exit 0
else
    echo "===== 指标计算失败 ====="
    exit 1
fi