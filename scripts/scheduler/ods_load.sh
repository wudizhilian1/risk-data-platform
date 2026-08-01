#!/bin/bash
echo "===== 开始加载 ODS 层数据 ====="
beeline -u jdbc:hive2://localhost:10000 -n root \
  --hiveconf hive.exec.mode.local.auto=true \
  --hiveconf hive.exec.mode.local.auto.input.files.max=1000 \
  --hiveconf hive.mapred.local.mem=8192 \
  -f /root/risk-data-platform/sql/hive/ods_load.sql

if [ $? -eq 0 ]; then
    echo "===== ODS 加载成功 ====="
    exit 0
else
    echo "===== ODS 加载失败 ====="
    exit 1
fi