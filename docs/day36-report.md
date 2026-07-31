### 项目日报：Day 36（更新版）(2026-08-08)

**项目名称**：大数据风控数据平台 (Risk Data Platform)
**阶段**：V4.0 深化 —— Doris 实战数据导入
**核心任务**：将 Hive ADS 层数据通过 Stream Load 导入 Doris
**负责人**：刘震宇

---

#### 一、今日目标
- [x] 使用 Hive 本地模式 + `INSERT OVERWRITE DIRECTORY` 导出 ADS 层数据
- [x] 通过 `hdfs dfs -getmerge` 合并导出文件为 CSV
- [x] 通过 Stream Load 将 CSV 数据导入 Doris（空密码认证）
- [x] 验证数据完整性（行数与 Hive 源表一致）
- [x] 根据实际成功命令重写 `scripts/doris/import_ads_data.sh`
- [x] 提交代码与文档至 Git

---

#### 二、已完成任务详情

**1. Hive 数据导出（本地模式）**

采用 Hive 本地模式 + `INSERT OVERWRITE DIRECTORY` 的方式导出数据，避免了 MapReduce 作业的调度开销。

| 配置项 | 值 | 作用 |
|--------|----|------|
| `hive.exec.mode.local.auto` | `true` | 强制使用本地模式 |
| `hive.exec.mode.local.auto.input.files.max` | `100` / `1000` | 扩大本地模式文件上限 |

**导出命令示例**：
```sql
INSERT OVERWRITE DIRECTORY '/tmp/ads_risk_daily_export' 
ROW FORMAT DELIMITED FIELDS TERMINATED BY ',' 
SELECT * FROM ads_risk_daily ORDER BY dt;
```

导出后使用 `hdfs dfs -getmerge` 将 HDFS 目录下的多个文件合并为单个 CSV，确保 Stream Load 能一次性导入。

**2. Stream Load 数据导入（空密码）**

Doris 初始安装后 root 用户密码为空，curl 认证使用 `-u root:`。

| 表名 | CSV 行数 | Stream Load Label | 状态 |
|------|:------:|-------------------|:--:|
| `ads_risk_daily` | 300+ | `ads_risk_daily_{timestamp}` | ✅ |
| `ads_channel_compare` | 1200+ | `ads_channel_compare_{timestamp}` | ✅ |

**导入命令示例**：
```bash
curl --location-trusted -u root: \
  -H "label:ads_risk_daily_$(date +%s)" \
  -H "column_separator:," \
  -H "format:csv" \
  -T /tmp/doris_import/ads_risk_daily.csv \
  http://127.0.0.1:8030/api/risk_db/ads_risk_daily/_stream_load
```

**3. 数据完整性验证**

在 Doris 中执行行数校验，与 Hive 源表完全一致：

| 表名 | Hive 源行数 | Doris 导入行数 | 状态 |
|------|:----------:|:------------:|:----:|
| `ads_risk_daily` | 300+ | 300+ | ✅ |
| `ads_channel_compare` | 1200+ | 1200+ | ✅ |

**4. 脚本重写**

根据实际成功的命令，重写了 `scripts/doris/import_ads_data.sh`，主要修正：

| 修正项 | 原脚本 | 修正后 |
|--------|--------|--------|
| Hive 导出方式 | `hive -e "SELECT ..." \| sed` | `beeline -e "INSERT OVERWRITE DIRECTORY ..."` + `hdfs dfs -getmerge` |
| 本地模式 | 未设置 | `SET hive.exec.mode.local.auto=true` |
| Doris 密码 | `root` | 空密码（`DORIS_PASS=""`） |
| curl 认证 | `-u root:root` | `-u root:` |

---

#### 三、遇到的问题与解决方案

| 问题 | 解决方案 |
|------|----------|
| 普通 `hive -e "SELECT ..."` 导出可能因特殊字符或数据量导致格式异常 | 改用 `INSERT OVERWRITE DIRECTORY` 导出到 HDFS，再用 `hdfs dfs -getmerge` 合并，保证格式规范 |
| Doris root 用户默认空密码，curl 认证失败 | 使用 `-u root:`（密码为空），无需额外设置密码 |

---

#### 四、今日产出

| 文件 | 路径 |
|------|------|
| 数据导入脚本（最终版） | `scripts/doris/import_ads_data.sh` |
| 导入文档 | `docs/doris-data-import.md` |
| CSV 数据文件 | `/tmp/doris_import/ads_risk_daily.csv`、`ads_channel_compare.csv` |

---

#### 五、明日计划 (Day 37)
- **核心任务**：Doris vs Hive 查询性能对比
- **详细行动**：
  1. 选取 5 条典型风控分析 SQL（日报汇总、渠道对比、逾期率环比、Vintage 分析、高风险用户查询）
  2. 分别在 Hive 和 Doris 上执行，各执行 3 次取平均值
  3. 记录查询耗时，生成对比报告
  4. 提交代码与文档

---

#### 六、验收标准检查
- [x] Hive 本地模式成功导出两张 ADS 表
- [x] Stream Load 成功导入 Doris（空密码认证）
- [x] 行数与 Hive 源表完全一致
- [x] `import_ads_data.sh` 已根据实际命令重写
- [x] `docs/doris-data-import.md` 已编写
- [x] 代码已推送 Git

---
