# 大数据风控数据平台 (Risk Data Platform)

> 从零到一构建百万级风控数据管道与策略分析平台。项目覆盖**离线数仓、实时流处理、湖仓一体、风控建模、BI可视化、LLM智能治理、OLAP技术选型**全链路。

## 📊 项目总览

本项目经历了三个迭代阶段：
- **V1.0**：基于 Python 模拟数据，完成基础数仓 + BI看板 + 评分卡建模
- **V2.0**：替换为 Kaggle Home Credit 真实数据集，新增实时反欺诈 + Spark Streaming
- **V3.0**：引入 Apache Hudi 湖仓一体、LLM 智能数据治理、OLAP 引擎技术选型

## 🏗️ 技术架构 (V4.0)

![技术架构](images/architecture-v4.png)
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
| OLAP引擎 | **Apache Doris** | 实时加速层，Hive 查询 100-240x 性能提升 |
| LLM | **DeepSeek API** | ETL 生成、质量扫描、数据探查、数据挖掘、Agent |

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
---
### Apache Doris 实战（V4.0 新增）
- **环境搭建**：手动部署 Apache Doris 2.0.3（FE + BE），不依赖 Docker
- **数据导入**：通过 Stream Load 将 Hive ADS 层 1500+ 行风控指标数据实时同步至 Doris
- **性能对比**：Doris 查询延迟为 Hive 的 **1/100 ~ 1/240**（简单聚合 132x，复杂查询 243x）
- **FineBI 加速**：将风控看板切换至 Doris 数据源，看板刷新从 10-20 秒降至 **1 秒以内**
- 完整文档见 `docs/doris-setup.md` / `doris-data-import.md` / `doris-vs-hive-benchmark.md` / `finebi-doris-integration.md`
| [Doris 环境搭建](docs/doris-setup.md) | 手动部署 Apache Doris FE + BE |
| [Doris 数据导入](docs/doris-data-import.md) | Stream Load 从 Hive 同步 ADS 数据 |
| [Doris vs Hive 性能对比](docs/doris-vs-hive-benchmark.md) | 3 条风控 SQL，100-240x 提升 |
| [FineBI 对接 Doris](docs/finebi-doris-integration.md) | 看板数据源切换，刷新秒级响应 |
---
### LLM 深度数据探查（V4.0 新增）
- **自动报告生成**：输入风控指标摘要，LLM 自动生成结构化分析报告（概览/趋势/渠道/异常/建议）
- **归因分析**：当指标异常时，LLM 自动从策略、渠道、数据、客群四维度分析根因
- **异常检测**：对比传统 3-sigma 方法，LLM 识别出全部 8 个异常点（3-sigma 仅 2 个）
- 完整文档见 `docs/llm_data_exploration.md`
| [LLM 深度数据探查](docs/llm_data_exploration.md) | 自动报告生成、归因分析、异常检测 |
---
### LLM 数据挖掘（V4.0 新增）
- **自动特征工程**：LLM 建议 5 个新组合特征，其中 `age_marital_credit_ratio` 的 IV=0.34，超过最强人工特征
- **规则挖掘**：自动生成 5 条风控规则，R4 规则（金额>12万且信用分<600）召回率 60%，F1=0.20
- **策略建议**：基于当前风控指标给出 5 条渠道差异化策略建议，全部质量评分 ≥ 4/5
- 完整文档见 `docs/llm_data_mining.md`
| [LLM 数据挖掘](docs/llm_data_mining.md) | 自动特征工程、规则挖掘、策略建议 |
---
### LLM 数据分析师 Agent（V4.0 新增）
- **Agent 框架**：实现“自然语言提问 → SQL 生成 → Doris 查询 → 分析结论”全链路
- **多轮对话**：支持上下文记忆，理解“那逾期率呢？”等指代词追问
- **能力评估**：5 个风控场景 100% 成功，平均响应 3.62 秒，分析质量 87%
- **智能交互**：自动推荐图表类型（折线图/饼图/柱状图），主动提示可追问方向
- 完整文档见 `docs/llm_agent.md`、`docs/llm_agent_evaluation.md`
| [LLM 数据分析师 Agent](docs/llm_agent.md) | Agent 架构、能力、评估报告 |
| [Agent 能力评估报告](docs/llm_agent_evaluation.md) | 5 场景测试详情与分析 |
---
### 工作流调度（DolphinScheduler）
- 部署 DolphinScheduler 3.2.0 Standalone 模式，MySQL 作为元数据库
- 设计 Hive 离线数仓每日调度链：**ODS 加载 → DWD 清洗 → DWS/ADS 指标计算**
- 配置任务依赖、失败重试、定时触发
- 截图：`images/dolphinscheduler_hive_workflow.png`
- ![DolphinScheduler 完整工作流截图](images/dolphinscheduler_hive_workflow.png)
- ![DolphinScheduler 完整工作流截图](images/dolphinscheduler_hive_workflow2.png)
- ![DolphinScheduler 完整工作流截图](images/dolphinscheduler_hive_workflow3.png)
- ![DolphinScheduler 完整工作流截图](images/dolphinscheduler_hive_workflow4.png)

