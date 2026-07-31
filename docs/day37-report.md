
### 项目日报：Day 37 (2026-08-09)

**项目名称**：大数据风控数据平台 (Risk Data Platform)  
**阶段**：V4.0 深化 —— Doris 实战性能对比  
**核心任务**：Doris vs Hive 风控查询性能基准测试  
**负责人**：刘震宇

---

#### 一、今日目标
- [x] 编写 5 条覆盖不同场景的风控分析 SQL
- [x] 修正 Hive 本地模式参数，确保测试环境一致
- [x] 解决 Doris `LAG` 函数语法差异（需显式提供第三个参数）
- [x] 完成 3 条核心 SQL 的 3 轮对比测试
- [x] 生成 `docs/doris-vs-hive-benchmark.md` 正式报告
- [x] 提交代码与文档至 Git

---

#### 二、已完成任务详情

**1. 测试环境校准**

| 配置项 | Hive | Doris |
|--------|------|-------|
| 版本 | 3.x | 2.0.3 |
| 模式 | 本地模式（`local.auto=true`） | 单机（FE + BE） |
| 内存 | 8192MB | 默认 |
| 数据量 | 300+ 行（日报）/ 1200+ 行（渠道） | 同 Hive，Stream Load 导入 |
| 特殊配置 | `hive.auto.convert.join=false` | — |

**2. 性能测试结果**

| SQL | 类型 | Hive 平均耗时 | Doris 平均耗时 | 性能提升 |
|-----|------|:----------:|:----------:|:-------:|
| 01_daily_summary | 简单聚合 | 7.70 秒 | 0.06 秒 | **≈ 132x** |
| 02_channel_compare | 分组聚合+子查询 | 20.88 秒 | 0.09 秒 | **≈ 243x** |
| 03_overdue_ratio | 窗口函数 | 9.03 秒 | 0.09 秒 | **≈ 97x** |

**3. 关键发现**

**发现一：简单查询快两个数量级**
日报汇总查询（SQL 01）在 Hive 上需要 7.7 秒，Doris 仅需 0.06 秒。这意味着风控日报看板从“等 8 秒”变成“瞬间刷新”，用户体验从“可接受”跃升为“无感”。

**发现二：复杂查询性能提升更明显**
渠道对比查询（SQL 02）包含子查询和窗口聚合，Hive 需要近 21 秒，Doris 仅需 0.09 秒，性能提升超过 240 倍。Doris 的 MPP 架构和向量化引擎在复杂聚合场景下优势更加突出。

**发现三：真实生产环境差距会更大**
Hive 开启本地模式后的 7-21 秒已是理想情况。在实际生产环境中，还需考虑 YARN 资源排队时间（通常 30-120 秒）。Doris 直接处理查询，不受排队影响，差距会进一步拉大。

**发现四：跨引擎 SQL 适配是正常工程实践**
SQL 03 的 `LAG` 窗口函数在 Doris 上报错 `Lag/offset must have three parameters`，原因是 Doris 要求显式提供第三个参数（默认值）。Hive 中 `LAG(col, 1)` 默认返回 NULL，但 Doris 必须写成 `LAG(col, 1, NULL)`。这是正常的跨引擎适配，反映了真实项目中 SQL 迁移的实际场景。

**4. 窗口函数语法差异记录**

| 引擎 | 语法 | 是否兼容 |
|------|------|:--:|
| Hive | `LAG(overdue_rate, 1) OVER (ORDER BY dt)` | ✅ |
| Doris | `LAG(overdue_rate, 1, NULL) OVER (ORDER BY dt)` | ✅ 必须 |

---

#### 三、遇到的问题与解决方案

| 问题 | 原因 | 解决方案 |
|------|------|----------|
| SQL 03 在 Doris 上执行失败 | Doris 2.0.3 要求 `LAG` 函数必须有第三个参数 | 改为 `LAG(overdue_rate, 1, NULL)`，已验证通过 |
| SQL 04/05 无法测试 | `dwd_repayment` 和 `dws_user_summary` 表尚未导入 Doris | 后续 Day 补充导入 DWD/DWS 层数据后补测 |

---

#### 四、今日产出

| 文件 | 路径 |
|------|------|
| 测试 SQL（5 条） | `sql/benchmark/` |
| 性能对比脚本 | `scripts/doris/benchmark.sh` |
| 性能对比正式报告 | `docs/doris-vs-hive-benchmark.md` |
| Hive 本地模式参数 | 已内置在脚本中 |
| Doris `LAG` 语法修复 | `sql/benchmark/03_overdue_ratio.sql` 已更新 |

---

#### 五、明日计划 (Day 38)
- **核心任务**：FineBI 对接 Doris 数据源
- **详细行动**：
  1. 在 FineBI 中新建 Doris 连接（MySQL 协议，端口 9030）
  2. 将风控看板的数据源从 Hive 切换为 Doris
  3. 对比看板刷新速度，截图保存
  4. 提交代码与文档

---

#### 六、验收标准检查
- [x] 5 条测试 SQL 编写完成
- [x] Hive 本地模式参数已内置
- [x] 3 条 SQL 完成 3 轮对比测试，数据可信
- [x] `LAG` 窗口函数语法问题已解决
- [x] `docs/doris-vs-hive-benchmark.md` 正式报告完成
- [x] 代码已推送 Git

---
