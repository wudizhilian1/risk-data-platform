### 项目日报：Day 17 (2026-07-14)

**项目名称**：大数据风控数据平台 (Risk Data Platform)  
**阶段**：P1 深度优化 - 实时流处理  
**核心任务**：PySpark Streaming 实时ETL：从Kafka消费申请事件，清洗后写入Hive  
**负责人**：刘震宇

---

#### 一、今日目标
- [x] 编写 `spark_streaming_etl.py`，实现 Kafka → Spark → Hive 的流式ETL
- [x] 解决 Spark 与 Hive 版本兼容问题，采用“直写HDFS + 外部表”方案
- [x] 在云服务器上提交 PySpark 作业并验证端到端数据流
- [x] Hive 中成功查询到实时写入的申请记录
- [x] 提交代码与运行日志至 Git，打 Tag `v1.5-spark-streaming`

---

#### 二、已完成任务详情

**1. 技术方案调整**

与之前离线数仓阶段遇到的 Spark-Hive 兼容问题类似，本次实时 ETL 采用了**完全解耦的轻量化方案**：

| 组件         | 原方案                | 调整后方案                 | 原因                         |
| ------------ | --------------------- | -------------------------- | ---------------------------- |
| SparkSession | `enableHiveSupport()` | **不启用 Hive 支持**       | 规避 metastore 版本冲突      |
| 数据写入     | `saveAsTable()`       | **直接写 Parquet 到 HDFS** | 绕过 Hive 写入权限和版本限制 |
| Hive 读取    | 直接查表              | 查外部表（路径指向 HDFS）  | 表结构与文件解耦             |

**优势**：
- 完全规避了 Spark 内置 Hive 2.x 与独立 Hive 3.x 的兼容性问题
- 写入路径可控，直接落在 Hive 仓库目录下
- 写入后 Hive 表立即可查，无需执行 `MSCK REPAIR TABLE`

**2. 核心代码逻辑**

```python
# 关键：不启用 Hive，直接写 Parquet 文件到 Hive 仓库路径
spark = SparkSession.builder \
    .appName("Spark Streaming ETL - Apply Events") \
    .config("spark.sql.streaming.schemaInference", "true") \
    .getOrCreate()  # 不加 enableHiveSupport()

# 微批次写入 HDFS
def write_to_hive(batch_df, batch_id):
    batch_df.write \
        .mode("append") \
        .partitionBy("dt") \
        .format("parquet") \
        .save(WAREHOUSE_PATH)  # /user/hive/warehouse/risk_db.db/ods_loan_apply_stream
```

```bash
#在服务器上执行：
cd /software/spark-3.5.1
./bin/spark-submit \
  --master local[2] \
  --packages org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.1 \
  --driver-memory 1g \
  /root/scripts/streaming/spark_streaming_etl.py
```

```bash
#新开窗口执行
cd /software/kafka_2.13-3.8.0
echo '{"apply_id":"test_001","user_id":"u1","apply_time":"2026-07-14 10:00:00","apply_amount":5000.0,"apply_term":12,"apply_purpose":"消费","device_id":"d1","ip_address":"1.1.1.1","channel":"APP","result":"通过","refuse_reason":""}' | \
./bin/kafka-console-producer.sh --topic apply_events --bootstrap-server 172.24.241.66:9092
```

```sql
--后续查询结果
ues risk_db;
SELECT * FROM ods_loan_apply_stream WHERE dt='2026-07-14';
```

**3. 验证结果**

| 验证步骤                 | 结果                                                  |
| ------------------------ | ----------------------------------------------------- |
| Spark Streaming 作业启动 | `local[2]` 模式运行正常                               |
| Kafka 消息发送           | `test_001` 申请通过 `kafka-console-producer` 成功发送 |
| Hive 查询                | 数据已写入，字段完整，分区 `dt=2026-07-14` 正确       |

**Hive 查询结果**：

| 字段            | 值                        |
| --------------- | ------------------------- |
| `apply_id`      | `test_001`                |
| `user_id`       | `u1`                      |
| `apply_time`    | `2026-07-14 10:00:00`     |
| `apply_amount`  | `5000.0`                  |
| `apply_term`    | `12`                      |
| `apply_purpose` | `消费`                    |
| `device_id`     | `d1`                      |
| `ip_address`    | `1.1.1.1`                 |
| `channel`       | `APP`                     |
| `result`        | `通过`                    |
| `dt`            | `2026-07-14`              |
| `etl_time`      | `2026-07-03 20:19:30.011` |

**4. 数据延迟**

从 Kafka 发送到 Hive 可查询的端到端延迟约 **30 秒**（受 `trigger(processingTime="30 seconds")` 控制），生产环境中可调低至 5-10 秒。

---

#### 三、实时数据链路总览

至此，项目已具备三条完整的数据处理链路：

```
                    ┌──→ Flink CEP ──→ Kafka (fraud_alert)    实时反欺诈
                    │
Kafka (apply_events)┼──→ Spark Streaming ──→ Hive (ODS)       实时入仓
                    │
                    └──→ Hive 离线数仓 (ODS→DWD→DWS→ADS)     离线分析
                              ↓
                         FineBI 看板 + 风控模型
```

---

#### 四、明日计划 (Day 18)
- **核心任务**：大模型辅助风控探索（差异化亮点）
- **详细行动**：
  1. 使用 DeepSeek/通义千问 API，编写 `scripts/llm/reject_explainer.py`
  2. 输入用户特征（年龄、学历、收入、信用分），让 LLM 生成可解释的拒绝原因
  3. 批量生成 10 条拒绝样本的文案，评估合理性
  4. 提交代码与生成结果至 Git

---

#### 五、验收标准检查
- [x] PySpark Streaming 作业成功启动并监听 Kafka
- [x] 测试申请记录从 Kafka 到 Hive 全链路打通
- [x] Hive 表中字段完整，分区正确
- [x] 代码与运行截图已推送 GitHub，Tag `v1.5-spark-streaming`

---

**备注**：本报告已保存为 `docs/day17-report.md`。实时链路是简历上“流批一体”能力的关键证明。明天将探索大模型在风控中的应用，为项目增加前沿技术亮点。