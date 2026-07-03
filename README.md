# 大数据风控数据平台 (Risk Data Platform)

> 从零到一构建百万级风控数据管道与策略分析平台，覆盖**离线数仓、实时流处理、风控建模、BI可视化、大模型应用**全链路。
## 📊 项目总览

本项目模拟真实信贷场景，经历了两个迭代阶段：
- **V1.0**：基于 Python 模拟数据，完成基础数仓 + BI看板 + 评分卡建模
- **V2.0**：替换为 Kaggle Home Credit 真实数据集，新增实时反欺诈 + Spark Streaming + LLM 应用

## 🏗️ 技术架构

┌─────────────────────────┐
│ Kafka (KRaft) │
│ apply_events / txn_events│
└──────────┬──────────────┘
│
┌─────────────────────────┼─────────────────────────┐
│ │ │
▼ ▼ ▼
┌─────────────────┐ ┌─────────────────────┐ ┌─────────────────┐
│ Flink CEP │ │ Spark Streaming │ │ Hive 离线数仓 │
│ 实时反欺诈 │ │ 实时ETL入仓 │ │ ODS→DWD→DWS→ADS│
│ (欺诈告警) │ │ (写Parquet到HDFS) │ │ (批量指标计算) │
└────────┬────────┘ └──────────┬──────────┘ └────────┬────────┘
│ │ │
▼ ▼ ▼
┌─────────────────┐ ┌─────────────────────┐ ┌─────────────────┐
│ Kafka Alert │ │ Hive 表 │ │ FineBI 看板 │
│ (fraud_alert) │ │ (ods_loan_apply) │ │ 风控监控仪表盘 │
└─────────────────┘ └─────────────────────┘ └────────┬────────┘
│
▼
┌─────────────────┐
│ 风控模型层 │
│ 评分卡 + XGBoost│
│ (AUC=0.68) │
└────────┬────────┘
│
▼
┌─────────────────┐
│ LLM 应用层 │
│ 拒绝原因生成器 │
└─────────────────┘



- - ## 🛠️ 技术栈
  
    | 类别       | 技术                                 | 用途                 |
    | ---------- | ------------------------------------ | -------------------- |
    | 消息队列   | Kafka (KRaft)                        | 申请/还款事件流      |
    | 离线数仓   | Hive                                 | ODS/DWD/DWS/ADS 四层 |
    | 实时流处理 | Flink CEP                            | 反欺诈规则引擎       |
    | 实时ETL    | Spark Streaming                      | Kafka→Hive 流式入仓  |
    | 存储       | HDFS, MySQL, Redis                   | 数据持久化           |
    | 可视化     | FineBI 5.1                           | 风控监控仪表盘       |
    | 建模       | Python (Toad, Scikit-learn, XGBoost) | 评分卡 + ML对比      |
    | LLM        | DeepSeek / 通义千问                  | 拒绝原因生成         |
  
    ## 🚀 快速启动
  
    1. **环境准备**：安装 Hive, Kafka, Redis, MySQL，配置 Python 虚拟环境。
    2. **生成数据**：`python data-generator/generator.py`（或使用 Home Credit 真实数据）。
    3. **启动 Kafka**：`kafka-server-start.sh`，创建 Topic。
    4. **执行数仓**：依次运行 `sql/hive/` 下的 DDL 和 ETL。
    5. **启动实时流**：
       - Flink: `flink run -c com.risk.flink.FraudDetector target/fraud-detector-1.0.jar`
       - Spark: `spark-submit scripts/streaming/spark_streaming_etl.py`
    6. **搭建 BI**：参考 `docs/FineBI看板搭建说明.md`。
    7. **运行模型**：`python model/feature_engineering_v2.py` → `scorecard_train_v2.py` → `model_comparison.py`。
    8. **LLM 应用**：`python scripts/llm/reject_explainer.py`。
  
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
  │ └── llm/ # LLM 拒绝原因生成器
  ├── model/ # 风控模型代码与数据
  ├── images/ # BI 看板截图与架构图
  ├── docs/ # 项目文档与环境说明
  └── README.md
  
  ## 📈 核心成果

  ### 离线数仓
  - ODS→DWD→DWS→ADS 四层架构，处理 30万+ 真实信贷样本
  - 日指标汇总、渠道对比、用户风险分级等应用表
  
  ### 实时风控
  - **Flink CEP**：同一设备/IP 1小时内超3次申请 → 实时告警
  - **Spark Streaming**：Kafka → Hive 实时入仓，端到端延迟 <30秒
  
  ### 风控建模
  - 基于 Home Credit 真实数据，5特征入模（信用分、年龄、金额、学历、性别）
  - 评分卡 AUC=0.68, KS=0.28；XGBoost AUC=0.68, F1=0.23（阈值优化后）
  - 与模拟数据相比，AUC 提升 57%，KS 提升 170%
  
  ### BI 可视化
  - 6 个风控监控看板（日报总览、通过率趋势、渠道对比、逾期率监控、Vintage曲线、高风险用户）
  
  ### LLM 应用
  - 自动生成合规、人性化的拒绝原因，支持 API 降级容错
  
  ## 📄 文档索引
  
  - [数据字典](docs/数据字典.md)
  - [环境部署说明](docs/环境部署说明.md)
  - [数仓分层设计](sql/hive/README.md)
  - [BI看板搭建说明](docs/FineBI看板搭建说明.md)
  - [模型评估报告](docs/模型评估报告.md)
  - [开发日报 (18天)](docs/)
  
  ## 📝 License
  MIT
  
  ## 架构图
  
  ![架构图](images\architecture.png)
