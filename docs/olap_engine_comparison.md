# OLAP 引擎技术选型对比报告

## 1. 调研背景
本项目当前使用 Hive 作为离线数仓的计算引擎，FineBI 直接查询 Hive ADS 层来展示风控看板。随着实时风控需求的增加，Hive 的查询延迟（30 秒 - 2 分钟）已成为瓶颈。本次调研旨在为项目选择一款合适的 OLAP 引擎，作为实时加速层。

## 2. 候选引擎

| 引擎 | 开发团队 | 开源协议 | 最新版本（截至 2026.07） |
|------|----------|----------|--------------------------|
| ClickHouse | ClickHouse Inc. | Apache 2.0 | 24.x |
| Apache Doris | Apache 基金会 | Apache 2.0 | 3.0.x |
| StarRocks | StarRocks Inc. | Apache 2.0 | 3.3.x |

## 3. 核心维度对比

### 3.1 架构与查询能力

| 维度 | ClickHouse | Doris | StarRocks |
|------|------------|-------|-----------|
| 架构 | 单机 + 分片（Scatter-Gather） | MPP（FE 元数据 + BE 计算） | MPP + 存算分离(3.0) |
| 查询优化器 | RBO | RBO + 简易 CBO | **完整 Cascades CBO** |
| 多表 JOIN | 弱，需手动 Colocate | Shuffle/Broadcast/Colocate Join | CBO 自动选择最优 Join 策略 |
| 高并发 | 低（建议 QPS < 100） | 中高（千级并发） | 高（资源隔离更完善） |
| SQL 标准 | 自研语法，兼容性一般 | 兼容 MySQL 协议 + ANSI SQL | 兼容 MySQL 协议 + 标准 SQL |

### 3.2 数据更新与存储

| 维度 | ClickHouse | Doris | StarRocks |
|------|------------|-------|-----------|
| 更新方式 | Mutation 异步，最终一致 | Unique Key 支持 Upsert | Primary Key 支持行级实时更新 |
| 更新性能 | 差，高频更新产生碎片 | 好，MoW 写入即合并 | 优，删除写入分离，无读合并开销 |
| CDC 同步 | 需额外工具 | Flink CDC 成熟 | Flink CDC 直连，吞吐稳定 |
| 存储模式 | MergeTree 系列 | 明细/聚合/唯一模型 | 明细/聚合/唯一/主键模型 |

### 3.3 湖仓一体能力

| 维度 | ClickHouse | Doris | StarRocks |
|------|------------|-------|-----------|
| 外部数据源 | Kafka/S3/HDFS | Hive/Iceberg/Hudi | Hive/Iceberg/Hudi/Paimon/MySQL/ES |
| 谓词下推 | 有限 | 基础下推 | **完整下推 + 聚合下推** |
| 本地热缓存 | 无 | 无 | **SSD 热缓存，湖查询接近本地表** |
| 存算分离 | 商业版支持 | 3.0 开源支持 | 3.0+ 原生支持，CN 节点弹性扩缩 |

### 3.4 物化视图

| 维度 | ClickHouse | Doris | StarRocks |
|------|------------|-------|-----------|
| 单表 MV | 同步 MV，无自动改写 | Rollup，CBO 自动改写 | 同步 Rollup，自动改写 |
| 多表 MV | 不支持 | 不支持 | **异步多表 MV，支持湖表预关联** |
| 刷新策略 | 同步触发 | 定时刷新 | 定时增量刷新 + 多层 MV 依赖 |

## 4. 适用场景总结

| 引擎 | 一句话定位 | 最适场景 | 不擅场景 |
|------|-----------|----------|----------|
| ClickHouse | 单表聚合天花板 | 日志分析、监控大盘、时序数据 | 多表关联、频繁更新、高并发 |
| Doris | 简单易用的实时 OLAP | 报表、用户画像、高并发看板 | 超大规模复杂 Adhoc、多表预计算 |
| StarRocks | 性能极致的实时数仓 | 湖仓一体、CDC 实时数仓、复杂多表 Adhoc | 单机极简部署、纯日志单表查询 |

## 5. 本项目推荐方案

### 5.1 当前架构与痛点
Hive 离线数仓 (ODS→DWD→DWS→ADS) → FineBI 看板


**痛点**：
- FineBI 查询 ADS 层时，每次都要跑 Hive SQL，延迟 30 秒 - 2 分钟
- 风控看板需要实时刷新，Hive 无法满足
- 50 个并发查询时，Hive 需排队等 YARN 资源，基本不可用

### 5.2 推荐方案：引入 StarRocks 作为实时加速层
Hive 离线数仓 (ODS→DWD→DWS→ADS) ──批量同步──→ StarRocks → FineBI 看板
Kafka 实时流 ──Flink CDC──→ StarRocks (实时指标)

**选型理由**：

1. **与现有技术栈无缝衔接**：已有 Flink CEP 和 Kafka 实时链路，可直接用 Flink CDC 把实时数据写进 StarRocks，无需引入新的数据同步工具。

2. **主键模型支持实时 Upsert**：风控指标需要实时更新（如当日申请量、通过率），StarRocks 的主键模型原生支持行级 Upsert，不用等 T+1 批量刷新。

3. **MySQL 协议兼容 FineBI**：FineBI 可直接连接 StarRocks，无需更换 BI 工具，迁移成本极低。

4. **外部表能力支持湖仓一体**：可以直接查询 Hive 历史数据，做离线+实时联合分析，避免了数据搬迁的成本。

### 5.3 备选方案

如果项目对多表关联的需求不强，且数据量较小（< 1TB），可以考虑 Apache Doris，它的部署更简单，稳定性经过更多大厂验证。

## 6. 核心结论

- **ClickHouse**：最适合作为“日志/事件数据的极速分析引擎”，不适合作为数仓的查询服务层。
- **Doris**：最适合“中小规模实时报表”，简单易用，稳定性好。
- **StarRocks**：最适合“复杂实时数仓”，多表关联、湖仓一体、CDC 实时更新场景下优势明显。
- **本项目推荐 StarRocks**，原因：已有 Flink+Kafka 实时链路，需要 Upsert 能力和多表关联查询，StarRocks 是三方中最匹配的选项。
