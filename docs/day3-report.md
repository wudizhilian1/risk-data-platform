### 项目日报：Day 3 (2026-06-30)

**项目名称**：大数据风控数据平台 (Risk Data Platform)  
**阶段**：第一阶段 - 地基  
**核心任务**：开发 Kafka 生产者，将模拟数据实时发送至 Kafka  
**负责人**：刘震宇

---

#### 一、今日目标
- [x] 创建3个 Kafka Topic，用于接收不同事件流
- [x] 编写 `kafka/producer.py`，读取 CSV 并逐条发送消息
- [x] 编写消费者测试脚本，验证消息可达与格式正确
- [x] 完善 `kafka/README.md`，记录 Topic 信息与消息格式
- [x] 提交代码至 Git，打 Tag `v0.2-kafka-producer`

---

#### 二、已完成任务详情

**1. Kafka Topic 创建**
- **Topic 清单**：
  - `apply_events`：接收贷款申请事件，3分区
  - `txn_events`：接收还款记录事件，3分区
  - `user_behavior`：预留用户行为流，3分区
- **验证**：`kafka-topics.sh --list` 确认三个 Topic 均已创建成功。

**2. 生产者开发 (`kafka/producer.py`)**
- **核心功能**：
  - 使用 `kafka-python` 连接 Kafka Broker（`localhost:9092`）
  - 读取 `data/loan_apply.csv`（100,000条），按申请时间排序后逐条发送至 `apply_events`
  - 读取 `data/repayment.csv`（457,080条），逐条发送至 `txn_events`
  - 使用 `apply_id` / `repay_id` 作为消息 Key，确保同一条申请/还款的消息进入同一分区
  - 配置 `acks='all'` 保证消息可靠送达，`retries=3` 提高容错
  - 设置 `SEND_INTERVAL=0.05` 秒模拟真实流量节奏
- **运行结果**：
  - 生产者成功启动，发送进度正常（每1000条打印一次日志）
  - 申请事件已成功写入 `apply_events`

**3. 消费者验证 (`kafka/consumer_test.py`)**
- **核心功能**：
  - 订阅指定 Topic，从 `earliest` 开始消费
  - 打印前 N 条消息的 Offset、Partition、Key 和完整 JSON 数据
- **验证结果**：
  - 成功消费并解析 `apply_events` 的消息
  - JSON 格式完整，字段包含 `apply_id`、`user_id`、`apply_time`、`result` 等核心字段
  - 拒绝记录中 `refuse_reason` 正确显示，通过记录中该字段为 `null`
  - 消息 Key（`apply_id`）与消息体内一致

**4. 文档与版本控制**
- 编写了 `kafka/README.md`，包含 Topic 命名规则、分区设置、消息格式示例
- Git 提交记录：
  - `feat: add kafka producer and consumer test scripts`
  - Tag: `v0.2-kafka-producer`

---

#### 三、遇到的问题与解决方案

**问题1：消费者重跑时抛出 `JSONDecodeError`**
- **现象**：第一次消费验证成功，中途停止生产者后重跑消费者，报错 `Expecting value: line 1 column 1 (char 0)`
- **原因分析**：生产者被 `Ctrl + C` 中断时，最后一条消息可能只写入一半，导致消息体不完整。消费者从 `earliest` 位点开始读取时，读到该损坏消息后 JSON 解析失败。
- **解决方案**：
  1. 使用 `kafka-topics.sh --delete` 删除并重建 Topic，清空所有数据
  2. 修改 `SEND_INTERVAL` 为 `0` 快速完成全量数据重发
  3. 重新运行消费者，所有消息解析正常，错误不再出现
- **经验总结**：这是流处理调试中的常见问题。生产环境中应设置消息校验机制（如 Schema Registry），并在消费端增加异常捕获与死信队列处理。

**问题2：`DeprecationWarning` 提示**
- **现象**：消费者初始化时提示 `key_deserializer does not implement kafka.serializer.Deserializer`
- **影响**：不影响功能，仅为版本兼容提醒
- **处理**：当前版本不影响使用，后续可改为实现 `Deserializer` 接口的类来消除警告

---

#### 四、明日计划 (Day 4)
- **核心任务**：Hive ODS 层建表，将 Kafka 数据接入 Hive 离线数仓
- **详细行动**：
  1. 编写 `sql/hive/ods_ddl.sql`，创建 ODS 层三张原始数据表（`ods_user_profile`、`ods_loan_apply`、`ods_repayment`）
  2. 编写 `scripts/etl/ods_loader.py`，使用 PySpark 读取 CSV 并写入 Hive ODS 表
  3. 验证数据能否从 Hive 正常查询
  4. 补充 `sql/hive/README.md`，说明数仓分层设计

---

#### 五、验收标准检查
- [x] 3 个 Kafka Topic 成功创建并可用
- [x] 生产者能将申请和还款数据全部发送至 Kafka
- [x] 消费者能正确接收并解析 JSON 消息，字段完整无乱码
- [x] 中断导致的数据污染问题已排查并解决
- [x] 代码已推送至 GitHub，Tag 创建成功
- [x] `kafka/README.md` 文档完善