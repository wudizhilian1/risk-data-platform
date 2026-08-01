
### 项目进展报告：Day 57 (2026-08-29)

**项目名称**：大数据风控数据平台 (Risk Data Platform)  
**阶段**：P1 优化 —— DolphinScheduler 完整工作流搭建  
**核心任务**：创建 Hive 四层数仓调度工作流，更新简历与 README  
**负责人**：刘震宇

---

#### 一、今日目标
- [x] 创建完整的 Hive 数仓调度工作流（3 个节点 + 依赖关系）
- [x] 配置定时触发和失败重试策略
- [x] 手动触发测试并截图保存
- [x] 更新简历技术栈
- [x] 更新 README 新增调度章节
- [x] 提交代码至 Git

---

#### 二、已完成任务详情

**1. 调度工作流设计**

由于服务器资源紧张，Doris 已卸载，工作流调整为**纯 Hive 离线数仓三层调度**：

```
开始 → ODS_Load → DWD_ETL → DWS_ADS_Compute → 结束
```

| 节点名称 | 执行脚本 | 功能 |
|----------|----------|------|
| `ODS_Load` | `ods_load.sh` | 从 CSV 加载原始数据到 ODS 层 |
| `DWD_ETL` | `dwd_etl.sh` | 数据清洗、去重、标准化 |
| `DWS_ADS` | `dws_ads_compute.sh` | DWS 汇总 + ADS 应用指标计算 |

**2. 调度配置**

| 配置项 | 值 |
|--------|-----|
| 失败策略 | 重试 3 次，间隔 5 分钟 |
| 超时时间 | 30 分钟 |
| 触发方式 | 手动触发已验证 + 定时触发（每天凌晨） |
| 依赖关系 | 前序任务成功才触发下游 |

**3. 验证结果**

- 手动触发工作流，3 个节点全部执行成功
- 截图保存：`images/dolphinscheduler_hive_workflow.png`

**4. 简历更新**

在技术栈中新增：

```markdown
调度：DolphinScheduler（Hive 四层数仓 ETL 定时调度：ODS→DWD→DWS→ADS，失败重试与告警）
```

**5. README 更新**

新增“工作流调度”章节，包含部署方式、工作流设计、调度策略和截图引用。

---

#### 三、今日产出

| 文件 | 路径 |
|------|------|
| ODS 加载脚本 | `scripts/scheduler/ods_load.sh` |
| DWD 清洗脚本 | `scripts/scheduler/dwd_etl.sh` |
| DWS/ADS 计算脚本 | `scripts/scheduler/dws_ads_compute.sh` |
| 工作流截图 | `images/dolphinscheduler_hive_workflow.png` |
| 更新后 README | `README.md` |

---

#### 四、P1 优化阶段总结

| 任务 | 状态 |
|------|:--:|
| 踩坑文档 `troubleshooting.md` | ✅ Day 56 前已完成 |
| DolphinScheduler 调度模块 | ✅ Day 56-57 完成 |
| 简历量化优化 | ✅ Day 55 前已完成 |
| 面试追问话术准备 | ✅ Day 54 已完成 |

---

#### 五、明日计划 (Day 58)
- **核心任务**：最终投递启动
- **详细行动**：
  1. 确认简历最终版本（含 DolphinScheduler 关键词）
  2. 同步更新 BOSS 直聘、脉脉、LinkedIn
  3. 联系 3 个目标公司的 HR 或猎头
  4. 准备投递记录表，跟踪反馈

---
