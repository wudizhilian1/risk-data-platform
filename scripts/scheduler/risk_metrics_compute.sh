#!/bin/bash
# 风控指标计算脚本
# 路径：scripts/scheduler/risk_metrics_compute.sh

echo "===== 开始执行风控指标计算 ====="
beeline -u jdbc:hive2://localhost:10000 -n root \
  --hiveconf hive.exec.mode.local.auto=true \
  --hiveconf hive.exec.mode.local.auto.input.files.max=1000 \
  --hiveconf hive.mapred.local.mem=8192 \
  -f /root/risk-data-platform/sql/hive/dws_etl.sql

if [ $? -eq 0 ]; then
    echo "===== 风控指标计算完成 ====="
    exit 0
else
    echo "===== 风控指标计算失败 ====="
    exit 1
fi