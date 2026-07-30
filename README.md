# 大数据风控数据平台 (Risk Data Platform)

> 从零到一构建百万级风控数据管道与策略分析平台。项目覆盖**离线数仓、实时流处理、湖仓一体、风控建模、BI可视化、LLM智能治理、OLAP技术选型**全链路。

## 📊 项目总览

本项目经历了三个迭代阶段：
- **V1.0**：基于 Python 模拟数据，完成基础数仓 + BI看板 + 评分卡建模
- **V2.0**：替换为 Kaggle Home Credit 真实数据集，新增实时反欺诈 + Spark Streaming
- **V3.0**：引入 Apache Hudi 湖仓一体、LLM 智能数据治理、OLAP 引擎技术选型

## 🏗️ 技术架构 (V3.0)

![技术架构](images/architecture-v3.png)
数据源 Kafka → 实时处理 Flink/Spark → 湖仓一体 Hudi + Hive → OLAP加速 StarRocks → FineBI 看板
↓
风控模型 (评分卡 + XGBoost) → LLM 智能治理

## 🛠️ 技术栈

| 类别 | 技术 | 用途 |
|------|------|------|
| 消息队列 | Kafka (KRaft) | 申请/还款事件流 |
| 实时流处理 | Flink CEP | 反欺诈规则引擎 |
| 实时ETL | Spark Streaming | Kafka→Hudi 流式入仓 |
| 湖仓一体 | **Apache Hudi** | 支持 Upsert 和时间旅行的湖仓存储 |
| 离线数仓 | Hive | ODS/DWD/DWS/ADS 四层架构 |
| OLAP引擎 | **StarRocks** (调研推荐) | 实时加速层，毫秒级查询 |
| 存储 | HDFS, MySQL, Redis | 数据持久化 |
| 可视化 | FineBI 5.1 | 风控监控仪表盘 |
| 建模 | Python (Toad, Scikit-learn, XGBoost) | 评分卡 + ML对比 |
| LLM | **DeepSeek API** | ETL代码生成 + 数据质量扫描 |

## 🚀 快速启动

1. **环境准备**：安装 Hive, Kafka, Redis, MySQL，配置 Python 虚拟环境
2. **生成数据**：`python data-generator/generator.py`（或使用 Home Credit 真实数据）
3. **启动 Kafka**：创建 Topic，启动 Broker
4. **执行数仓**：依次运行 `sql/hive/` 下的 DDL 和 ETL
5. **Hudi 集成**：`python scripts/lakehouse/hudi_loader.py`（批量导入）
6. **启动实时流**：
   - Flink: `flink run -c com.risk.flink.FraudDetector target/fraud-detector-1.0.jar`
   - Spark: `spark-submit scripts/streaming/spark_streaming_etl.py`
7. **搭建 BI**：参考 `docs/FineBI看板搭建说明.md`
8. **运行模型**：`python model/feature_engineering_v2.py` → `scorecard_train_v2.py` → `model_comparison.py`
9. **LLM 应用**：`python scripts/llm/etl_generator.py` / `python scripts/llm/data_quality_scanner.py`

## 📁 目录结构
risk-data-platform/
├── data-generator/ # 模拟数据生成
├── kafka/ # Kafka 生产者/消费者
├── sql/ # 数仓 DDL/ETL 和分析 SQL
│ ├── hive/ # ODS/DWD/DWS/ADS 层脚本
│ ├── metrics/ # 核心指标查询
│ └── analysis/ # Vintage/迁徙率分析
├── scripts/
│ ├── streaming/ # Spark Streaming ETL
│ ├── flink/ # Flink CEP 反欺诈
│ ├── lakehouse/ # Apache Hudi 集成脚本
│ └── llm/ # LLM ETL生成 + 质量扫描
├── model/ # 风控模型代码与数据
├── images/ # BI 看板截图与架构图
├── docs/ # 项目文档与环境说明
└── README.md

## 📈 核心成果

### 离线数仓
- ODS→DWD→DWS→ADS 四层架构，处理 **30.7万** 真实信贷样本
- 日指标汇总、渠道对比、用户风险分级等应用表
- 产出 6 套风控分析 SQL + 10+ ETL 脚本

### 实时风控
- **Flink CEP**：同一设备/IP 短时间内超 3 次申请 → 实时告警
- **Spark Streaming**：Kafka → Hudi/Hive 实时入仓，端到端延迟 <30 秒

### 湖仓一体 (V3.0 新增)
- 引入 **Apache Hudi** 构建湖仓一体存储，支持 COW/MOR 双模式
- 实现流式 **Upsert**，支持数据时间旅行查询
- 完整文档见 `docs/hudi_integration.md`

### LLM 智能数据治理 (V3.0 新增)
- **ETL 代码生成器**：输入表结构描述，LLM 自动生成标准化 Hive DDL，5/5 通过语法规范检查
- **数据质量扫描器**：自动分析缺失值报告，给出分层治理建议，与人工策略 100% 吻合
- 内置 API 降级容错，LLM 不可用时自动切换 Mock 模式
- 完整文档见 `docs/llm_data_governance.md`

### OLAP 技术选型 (V3.0 新增)
- 完成 **ClickHouse / Apache Doris / StarRocks** 三方对比（6 大维度）
- 推荐 **StarRocks** 作为本项目实时加速层
- 完整报告见 `docs/olap_engine_comparison.md`

### 风控建模
- 基于 Home Credit 真实数据，**5 特征**入模（信用分、年龄、金额、学历、性别）
- 评分卡 **AUC=0.68, KS=0.28**；XGBoost **AUC=0.68, F1=0.23**（阈值优化后）
- 与模拟数据相比，AUC 提升 **58%**，KS 提升 **180%**

### BI 可视化
- 6 个风控监控看板（日报总览、通过率趋势、渠道对比、逾期率监控、Vintage曲线、高风险用户）
- 完整截图见 `images/` 目录

## 📄 文档索引

| 文档 | 说明 |
|------|------|
| [数据字典](docs/数据字典.md) | 核心表的字段定义与业务逻辑 |
| [环境部署说明](docs/环境部署说明.md) | 各组件版本与配置 |
| [数仓分层设计](sql/hive/README.md) | ODS/DWD/DWS/ADS 四层架构说明 |
| [BI看板搭建说明](docs/FineBI看板搭建说明.md) | FineBI 数据源配置与看板设计 |
| [模型评估报告](docs/模型评估报告.md) | 评分卡 + ML 模型对比与分析 |
| [Hudi 湖仓一体集成](docs/hudi_integration.md) | Hudi 环境搭建、批量导入、流式 Upsert、时间旅行 |
| [LLM 智能数据治理](docs/llm_data_governance.md) | ETL 生成器 + 质量扫描器的设计与验证 |
| [OLAP 引擎技术选型](docs/olap_engine_comparison.md) | ClickHouse vs Doris vs StarRocks 对比报告 |
| [开发日报 (31天)](docs/) | Day 1 ~ Day 31 完整开发记录 |

## 📝 License
MIT