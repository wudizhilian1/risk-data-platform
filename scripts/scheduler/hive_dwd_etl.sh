#!/bin/bash
# Hive DWD 层 ETL 脚本
# 路径：scripts/scheduler/hive_dwd_etl.sh

echo "===== 开始执行 Hive DWD ETL ====="
beeline -u jdbc:hive2://localhost:10000 -n root \
  --hiveconf hive.exec.mode.local.auto=true \
  --hiveconf hive.exec.mode.local.auto.input.files.max=1000 \
  --hiveconf hive.mapred.local.mem=8192 \
  -f /root/risk-data-platform/sql/hive/dwd_etl.sql

if [ $? -eq 0 ]; then
    echo "===== Hive DWD ETL 执行成功 ====="
    exit 0
else
    echo "===== Hive DWD ETL 执行失败 ====="
    exit 1
fi