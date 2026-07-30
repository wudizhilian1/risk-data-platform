
### 项目日报：Day 25 (2026-07-28)

**项目名称**：大数据风控数据平台 (Risk Data Platform)  
**阶段**：V3.0 深化 —— LLM 智能数据治理  
**核心任务**：LLM ETL 代码生成器开发与验证  
**负责人**：；刘震宇

---

#### 一、今日目标
- [x] 编写 `scripts/llm/etl_generator.py`，调用 DeepSeek API
- [x] 设计 System Prompt，约束输出规范（ORC、Snappy、分区、COMMENT）
- [x] 充值后成功调用 LLM，生成 5 张表的 Hive DDL
- [x] 全部 5/5 通过语法规范检查
- [x] 保存生成结果至 JSON，提交代码至 Git

---

#### 二、已完成任务详情

**1. Prompt 工程设计**

| 设计要素 | 内容 |
|----------|------|
| 角色定位 | 资深大数据开发工程师 |
| 输出格式 | `STORED AS ORC` + Snappy 压缩 |
| 分区策略 | 按 `dt STRING` 日期分区 |
| 注释要求 | 所有字段和表必须有 COMMENT |
| 类型约束 | 金额字段使用 `DECIMAL(18,2)` |
| 温度参数 | `temperature=0.1`（低温度保证规范性） |

**2. LLM 调用结果**

| 表名 | 类型 | 规范检查 |
|------|------|:--:|
| `ods_loan_apply` | 贷款申请 ODS 表（项目已有） | 5/5 ✅ |
| `dwd_repayment` | 还款明细 DWD 表（项目已有） | 5/5 ✅ |
| `ads_risk_daily` | 风控日报 ADS 表（项目已有） | 5/5 ✅ |
| `dws_insurance_claim` | 保险理赔 DWS 表（虚构） | 5/5 ✅ |
| `ads_agent_performance` | 代理人业绩 ADS 表（虚构） | 5/5 ✅ |

**3. 关键发现**

- **LLM 正确理解了保险业务场景**：对 `claim_amount`（理赔金额）和 `total_premium`（保费）自动使用了 `DECIMAL(18,2)` 类型，对其他字段使用了 `STRING`/`BIGINT`/`DOUBLE` 等合适类型。
- **所有 DDL 均包含 ORC + Snappy**：System Prompt 中的约束被严格遵循，未出现遗漏。
- **COMMENT 注释完整**：每张表、每个字段都有详细的中文注释，可直接用于生产环境的元数据管理。
- **虚构的保险表也生成了规范 DDL**：证明 Prompt 的泛化能力，不仅限于已有的借贷场景。

**4. API 调试过程**

| 阶段 | 状态 | 说明 |
|------|:--:|------|
| 首次运行 | ❌ 402 Insufficient Balance | DeepSeek 免费额度不足 |
| 充值后 | ✅ 全部通过 | 最低充值 5 元即可，5 次调用消耗不到 1 分钱 |
| Mock 降级 | ✅ 已实现 | 作为 API 不可用时的备选方案，代码中保留 |

---

#### 三、今日产出

| 文件 | 路径 |
|------|------|
| ETL 生成器脚本 | `scripts/llm/etl_generator.py` |
| 生成结果 | `scripts/llm/generated_ddl.json` |

**示例输出（`ods_loan_apply` 生成的 DDL）**：
```sql
CREATE TABLE ods_loan_apply (
    apply_id STRING COMMENT '申请唯一标识',
    user_id STRING COMMENT '关联用户ID',
    apply_time STRING COMMENT '申请时间',
    apply_amount DECIMAL(18,2) COMMENT '申请金额(元)',
    apply_term INT COMMENT '申请期限(月)',
    apply_purpose STRING COMMENT '借款目的',
    device_id STRING COMMENT '申请设备ID',
    ip_address STRING COMMENT '申请IP',
    channel STRING COMMENT '进件渠道',
    result STRING COMMENT '审批结果',
    refuse_reason STRING COMMENT '拒绝原因'
)
COMMENT '贷款申请原始数据表（ODS层）'
PARTITIONED BY (dt STRING COMMENT '按日期分区，格式yyyy-MM-dd')
STORED AS ORC
TBLPROPERTIES ('orc.compress'='SNAPPY');
```

---

#### 四、明日计划 (Day 26)
- **核心任务**：LLM 数据质量智能扫描器
- **详细行动**：
  1. 编写 `scripts/llm/data_quality_scanner.py`
  2. 输入 Day 13 产出的 `missing_values.csv`（67 个有缺失字段）
  3. 设计 Prompt：让 LLM 分析缺失原因，给出分层治理建议
  4. 对比 LLM 建议 vs Day 14 人工采用的策略
  5. 评估 LLM 建议的合理性与局限性

---

#### 五、验收标准检查
- [x] DeepSeek API 调用成功
- [x] 5 张表 DDL 全部生成
- [x] 语法规范检查 5/5 通过
- [x] `generated_ddl.json` 已保存
- [x] 代码已推送 GitHub

---
