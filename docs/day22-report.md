
### 项目日报：Day 22 (2026-07-25)

**项目名称**：大数据风控数据平台 (Risk Data Platform)  
**阶段**：V3.0 深化 —— Hudi 湖仓一体  
**核心任务**：将 Home Credit 30 万条数据批量写入 Hudi 表  
**负责人**：刘震宇

---

#### 一、今日目标
- [x] 编写 `scripts/lakehouse/hudi_loader.py`，配置与 Day 21 验证成功的环境一致
- [x] 读取 `home_credit_cleaned.csv`（307,511 行），选取 8 个核心字段
- [x] 以 `apply_id` 为 record key，`target_partition` 为分区键，COW 模式写入 Hudi
- [x] 验证数据完整性：行数、target 分布、字段准确性
- [x] 记录写入耗时，与 Hive LOAD DATA 进行性能对比
- [x] 提交代码至 Git

---

#### 二、已完成任务详情

**1. 环境配置对齐**

根据 Day 21 成功执行的经验，确保 `hudi_loader.py` 使用完全一致的配置：
- `master("local[2]")`：显式指定本地模式
- `catalogImplementation = "in-memory"`：避免 Hive 版本冲突
- 分区字段使用字符串类型 `target_partition`：满足 Hudi 分区字段必须为 String 的要求
- 提交命令使用 `--master local[2]` 和 `--conf spark.driver.extraClassPath`

**2. 数据写入**

| 配置项 | 值 |
|--------|-----|
| 数据源 | `file:///root/risk-data-platform/model/data/home_credit_cleaned.csv` |
| 选取字段 | `apply_id, user_id, apply_amount, age, education, gender, credit_score, target` |
| Record Key | `apply_id` |
| 分区字段 | `target_partition`（target 转 String） |
| 写入模式 | COPY_ON_WRITE |
| Hudi 表路径 | `file:///tmp/hudi/risk_hudi_apply` |
**启动命令**
```bash
cd /root/risk-data-platform
spark-submit --master local[2] \
  --jars ~/jars/hudi-spark3.5-bundle_2.12-0.15.0.jar \
  --conf spark.driver.extraClassPath=~/jars/hudi-spark3.5-bundle_2.12-0.15.0.jar \
  scripts/lakehouse/hudi_loader.py
```
**3. 数据验证结果**

| 验证项 | 结果 |
|--------|:--:|
| Hudi 表总行数 | 307,511 ✅ |
| target=0 数量 | 282,686 ✅ |
| target=1 数量 | 24,825 ✅ |
| Sample 数据字段 | apply_id、user_id、apply_amount、age、credit_score 均正确 |
| 行数匹配 | 与 CSV 原始行数一致 ✅ |

**4. 性能对比**

| 导入方式 | 耗时 |
|----------|:--:|
| Hive LOAD DATA（Day 14） | ~5 秒 |
| Hudi COW INSERT（Day 22） | 28.23 秒 |
| Hudi 额外耗时 | 23.23 秒 |

**差异分析**：Hudi 的 COW 模式需要对每条数据进行序列化、生成 Parquet 文件、写入元数据（`.hoodie/` 目录下的 commit 日志），而 Hive LOAD DATA 仅是简单的文件移动操作。28 秒写入 30 万条数据的性能在生产环境中完全可接受，且换来了 Upsert 和时间旅行等核心能力。

**5. 遇到的 Warning 与解读**

执行过程中出现了两个 WARN 日志：

- `Cannot find HUDI_CONF_DIR`：Hudi 在寻找默认配置文件 `hudi-defaults.conf`。当前环境不需要此文件，所有配置已通过 SparkSession 传入，**不影响功能**。
- `Unable to attach Serviceability Agent`：JDK 的 JOL（Java Object Layout）工具无法附加。这是 Java 版本兼容性的小问题，**不影响数据读写**。

这些 Warning 是正常的非功能性提示，无需处理。

---

#### 三、今日产出

| 文件 | 路径 |
|------|------|
| Hudi 批量加载脚本 | `scripts/lakehouse/hudi_loader.py` |
| Hudi 表数据 | `file:///tmp/hudi/risk_hudi_apply` |

---

#### 四、明日计划 (Day 23)
- **核心任务**：Hudi 流式写入 + Upsert 验证
- **详细行动**：
  1. 编写 `scripts/lakehouse/hudi_streaming.py`
  2. 用 Kafka 模拟 3 条新申请 + 2 条更新申请
  3. Spark Streaming 消费 Kafka，MOR 模式写入 Hudi
  4. 验证：新申请被追加，更新申请被覆盖
  5. 验证 MOR 模式下的读时合并

---

#### 五、验收标准检查
- [x] `hudi_loader.py` 成功执行，配置与 Day 21 一致
- [x] Hudi 表行数 = 307,511，target 分布正确
- [x] Sample 数据字段完整、数值准确
- [x] 写入耗时已记录（28.23 秒）
- [x] 代码已推送 GitHub

---