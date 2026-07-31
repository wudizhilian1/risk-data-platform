#!/bin/bash
# Doris vs Hive 查询性能对比脚本（Hive 本地模式参数已内置）
# 用法: bash scripts/doris/benchmark.sh

set -e

DORIS_HOST="127.0.0.1"
DORIS_PORT="9030"
HIVE_BEELINE="beeline -u jdbc:hive2://localhost:10000 -n root"
SQL_DIR="/root/risk-data-platform/sql/benchmark"
ROUNDS=3
RESULT_FILE="/tmp/benchmark_results.csv"

# Hive 本地模式必须设置的参数
HIVE_SETTINGS="
SET hive.exec.mode.local.auto=true;
SET hive.exec.mode.local.auto.input.files.max=1000;
SET hive.mapred.local.mem=8192;
SET hive.auto.convert.join=false;
"

echo "====== Doris vs Hive 查询性能对比 ======"
echo "每条 SQL 执行 ${ROUNDS} 次，取平均值"
echo "Hive 配置: 本地模式，最大文件数 1000，内存 8192MB，关闭自动 MapJoin"
echo ""

echo "sql_name,engine,round,elapsed_seconds" > ${RESULT_FILE}

for sql_file in ${SQL_DIR}/*.sql; do
    sql_name=$(basename ${sql_file} .sql)
    echo "--- SQL: ${sql_name} ---"

    # ===== Doris 测试 =====
    echo "  [Doris]"
    for i in $(seq 1 ${ROUNDS}); do
        start_time=$(date +%s.%N)
        mysql -h ${DORIS_HOST} -P ${DORIS_PORT} -u root -e "USE risk_db; $(cat ${sql_file})" > /dev/null 2>&1
        end_time=$(date +%s.%N)
        elapsed=$(echo "${end_time} - ${start_time}" | bc)
        echo "    第${i}次: ${elapsed}秒"
        echo "${sql_name},doris,${i},${elapsed}" >> ${RESULT_FILE}
    done

    # ===== Hive 测试（内置参数设置） =====
    echo "  [Hive]"
    for i in $(seq 1 ${ROUNDS}); do
        start_time=$(date +%s.%N)
        # 关键修改：将参数设置与 SQL 合并为一条语句
        ${HIVE_BEELINE} --silent=true -e "
            ${HIVE_SETTINGS}
            USE risk_db;
            $(cat ${sql_file});
        " > /dev/null 2>&1
        end_time=$(date +%s.%N)
        elapsed=$(echo "${end_time} - ${start_time}" | bc)
        echo "    第${i}次: ${elapsed}秒"
        echo "${sql_name},hive,${i},${elapsed}" >> ${RESULT_FILE}
    done
    echo ""
done

echo "====== 性能对比汇总 ======"
echo "结果已保存至: ${RESULT_FILE}"
cat ${RESULT_FILE}