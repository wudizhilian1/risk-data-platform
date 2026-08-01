#!/bin/bash
echo "===== 开始执行 DWD 层清洗 ====="
beeline -u jdbc:hive2://localhost:10000 -n root \
  --hiveconf hive.exec.mode.local.auto=true \
  --hiveconf hive.exec.mode.local.auto.input.files.max=1000 \
  --hiveconf hive.mapred.local.mem=8192 \
  -f /root/risk-data-platform/sql/hive/dwd_etl.sql

if [ $? -eq 0 ]; then
    echo "===== DWD 清洗成功 ====="
    exit 0
else
    echo "===== DWD 清洗失败 ====="
    exit 1
fi