# 项目踩坑与问题排查记录

> 本文档记录了项目开发过程中遇到的典型技术问题、排查思路和解决方案，可作为面试中“项目难点”回答的真实素材。

## 目录
- [一、Apache Hudi 相关](#一apache-hudi-相关)
- [二、Apache Doris 相关](#二apache-doris-相关)
- [三、Hive 相关](#三hive-相关)
- [四、LLM 相关](#四llm-相关)
- [五、Spark 相关](#五spark-相关)
- [六、数据质量相关](#六数据质量相关)

---

## 一、Apache Hudi 相关

### 问题 1：COW 表启用 Compaction 配置导致写入报错

- **现象**：在 `hudi_streaming.py` 中添加 `hoodie.compact.inline=true` 后，Spark Streaming 作业报错终止
- **错误信息**：`org.apache.hudi.exception.HoodieNotSupportedException: Compaction is not supported on a CopyOnWrite table`
- **原因**：Compaction 是 MOR（Merge-on-Read）表的专属功能，用于合并增量日志文件和基础文件。COW 表每次写入都生成新的 Parquet 文件，不存在 compaction 的概念
- **解决方案**：去掉 `hoodie.compact.inline` 相关配置，仅对 MOR 表启用 Compaction
- **面试话术**：“COW 和 MOR 的适用场景不同，Compaction 机制也不同。COW 写时合并，不存在日志文件，所以 Hudi 直接抛异常。这个问题让我深入理解了两种模式的底层差异。”

### 问题 2：MOR 表不支持 Spark SQL 直接查询 Commit Timeline

- **现象**：读取 `.hoodie` 元数据目录时，找不到 `.commit` 文件，时间旅行查询失败
- **错误信息**：
  - `org.apache.hudi.exception.HoodieException: Invalid query type : commits for tableType: MERGE_ON_READ`
  - `org.apache.hudi.exception.HoodieException: Invalid query type : timeline for tableType: MERGE_ON_READ`
- **原因**：Hudi 0.15.0 的 MOR 表将元数据内嵌在文件组中，不支持通过 Spark SQL 的 `commits`/`timeline` 查询类型直接访问，`.hoodie` 目录也不直接暴露在表路径下
- **排查过程**：尝试了三种方法均失败——
  1. `spark.read.format("hudi").option("hoodie.datasource.query.type", "commits")` → 报错
  2. 直接扫描 `.hoodie` 目录 → 目录不存在
  3. `spark.read.format("hudi").option("hoodie.datasource.query.type", "timeline")` → 报错
- **最终方案**：改用 COW 表演示时间旅行，通过文件系统直接读取 `.hoodie/*.commit` 文件名提取时间戳，使用 `as.of.instant` 回溯历史版本
- **面试话术**：“三种方法都失败后，我发现 MOR 表的元数据访问机制和 COW 完全不同。查阅官方文档确认这是已知限制后，我选择用 COW 表来演示时间旅行能力。这个小调试让我深刻理解了 Hudi 不同表类型的元数据存储差异，也体会到开源软件不同版本之间可能存在行为差异，需要灵活应对。”

### 问题 3：Hudi 写入时找不到 key generator 类

- **现象**：PySpark 写入 Hudi 表时报 ClassNotFoundException
- **错误信息**：`java.lang.ClassNotFoundException: org.apache.hudi.keygen.SimpleKeyGenerator`
- **原因**：提交命令中 jar 包路径不正确，或者 `spark.driver.extraClassPath` 未正确配置
- **解决方案**：确认提交命令中使用绝对路径 `--jars /root/jars/hudi-spark3.5-bundle_2.12-0.15.0.jar`，并添加 `--conf spark.driver.extraClassPath=/root/jars/hudi-spark3.5-bundle_2.12-0.15.0.jar`
- **面试话术**：“这类 ClassNotFoundException 问题在提交 PySpark 作业时经常出现，核心是 jar 包路径和 ClassPath 配置。排查思路是先确认 jar 包位置，再检查 Spark 的 extraClassPath 是否正确指向。”

---

## 二、Apache Doris 相关

### 问题 4：Docker 镜像拉取失败，无法通过 Docker Compose 部署

- **现象**：执行 `docker-compose up -d` 后，镜像拉取长时间无响应
- **原因**：云服务器无法访问 Docker Hub 海外镜像仓库
- **解决方案**：放弃 Docker 方案，改为下载二进制包手动部署
  ```bash
  wget https://apache-doris-releases.oss-cn-beijing.aliyuncs.com/2.0.3/apache-doris-2.0.3-bin-x64.tar.gz
  tar -xzf apache-doris-2.0.3-bin-x64.tar.gz
  # 手动配置 fe.conf 和 be.conf 后启动
  ```
- **面试话术**：“Docker 在国内服务器上拉取镜像经常超时，这是基础设施层面的限制。我选择绕开 Docker，直接用二进制包手动部署，反而对 Doris 的配置文件、目录结构、启动流程有了更深入的理解。这种方式虽然多花了一点时间，但后续调优时对系统架构更熟悉。”

### 问题 5：Doris `LAG` 窗口函数语法报错

- **现象**：从 Hive 迁移的 SQL 03（逾期率环比计算）在 Doris 上执行失败
- **错误信息**：`ERROR 1105 (HY000): errCode = 2, detailMessage = Lag/offset must have three parameters`
- **原因**：Doris 2.0.3 的 `LAG` 函数要求必须显式提供第三个参数（默认值），而 Hive 中可以省略。Hive 语法 `LAG(overdue_rate, 1)` 在 Doris 中必须写成 `LAG(overdue_rate, 1, NULL)`
- **解决方案**：将所有 `LAG(col, offset)` 改为 `LAG(col, offset, NULL)`
- **面试话术**：“这是跨引擎 SQL 迁移中非常典型的语法兼容性问题。Doris 虽然兼容 MySQL 协议，但窗口函数的实现和 Hive 有差异。好在这种问题排查起来很快——直接看错误信息就知道了。改完语法后，SQL 03 在 Doris 上跑通了，耗时 0.09 秒，Hive 需要 9 秒。”

### 问题 6：Doris Stream Load 导入时 label 重复

- **现象**：第二次执行 Stream Load 时报错 `Label already exists`
- **原因**：Doris 的 Stream Load 使用 label 保证幂等性，同一个 label 不能重复使用
- **解决方案**：在 curl 命令中使用时间戳生成唯一 label：
  ```bash
  -H "label:ads_risk_daily_$(date +%s)"
  ```
- **面试话术**：“Doris 的 label 机制是为了防止数据重复导入，这在生产环境中非常重要。我用了时间戳来生成唯一标识，保证每次导入都能正常执行。”

### 问题 7：Doris 建表时分区字段类型不匹配

- **现象**：建表时报错，提示分区字段必须是 String 类型
- **原因**：Hive 中分区字段 `target` 是 INT 类型，但 Doris 要求分区字段必须是 String 类型
- **解决方案**：在 Doris 建表时将分区字段定义为 VARCHAR，数据导入前在 Spark 中将分区列转为字符串：
  ```python
  df = df.withColumn("target_partition", col("target").cast("string"))
  ```

---

## 三、Hive 相关

### 问题 8：Hive 子查询触发内存溢出

- **现象**：执行 `SELECT * FROM ads_channel_compare WHERE dt = (SELECT MAX(dt) FROM dws_apply_daily)` 时报内存不足
- **原因**：Hive 的 MapReduce 引擎在处理子查询时需要将结果暂存到内存，默认的 Map/Reduce 内存分配（1-2GB）不足以支撑子查询运算
- **解决方案**：在会话中增大 MapReduce 内存配置：
  ```sql
  SET mapred.child.java.opts=-Xmx4096m;
  SET mapreduce.map.memory.mb=4096;
  SET mapreduce.reduce.memory.mb=4096;
  ```
- **面试话术**：“这是资源受限环境下很常见的问题。Hive 默认的内存配置比较保守，遇到子查询或者多表 JOIN 时容易 OOM。调整内存参数后立即解决了。在生产环境中，这些参数通常会写入 hive-site.xml 作为持久配置。”

### 问题 9：Hive 动态分区写入时报分区数超限

- **现象**：`INSERT OVERWRITE TABLE ... PARTITION(dt) SELECT ...` 时报 `Number of partitions exceeded`
- **原因**：数据日期跨度较大（30 天），动态分区数超过了 Hive 默认的最大值（通常为 100）
- **解决方案**：增大动态分区数上限：
  ```sql
  SET hive.exec.max.dynamic.partitions=10000;
  SET hive.exec.max.dynamic.partitions.pernode=5000;
  SET mapreduce.job.reduces=1;
  ```
- **面试话术**：“数据有 30 天的日期分区，Hive 默认的最大分区数不够用。调大参数后就能正常写入了。同时增加了 Reducer 数量来并行写入，提升效率。”

### 问题 10：Hive 本地模式内存不足

- **现象**：开启 `hive.exec.mode.local.auto=true` 后，部分查询报 OOM
- **原因**：本地模式下所有计算在单个 JVM 中执行，默认内存不够处理复杂聚合
- **解决方案**：调大本地模式内存上限：
  ```sql
  SET hive.mapred.local.mem=8192;
  SET hive.exec.mode.local.auto.input.files.max=1000;
  ```

---

## 四、LLM 相关

### 问题 11：DeepSeek API 余额不足

- **现象**：API 返回 `Error code: 402 - Insufficient Balance`
- **原因**：DeepSeek 免费额度已用完或未正确配置
- **解决方案**：充值最低金额（5 元），或使用 Mock 模式降级处理
- **面试话术**：“我在 LLM 脚本中内置了 Mock 降级机制——当 API 不可用时自动切换到预设模板，保证业务流程不中断。这是生产环境中的标准做法。”

### 问题 12：LLM 生成英文枚举值与中文数据不匹配

- **现象**：规则挖掘中，R2/R3/R5 的条件验证失败，命中 0 人或全表命中
- **原因**：LLM 生成的条件使用了英文枚举值（如 `'blue_collar'`、`'freelance'`、`'high_school'`），但数据库中的职业和学历字段是中文值（“蓝领”、“自由职业”、“高中及以下”）
- **解决方案**：建立字段值映射层，将 LLM 输出的英文枚举值映射为中文值。或者在 Prompt 中明确要求 LLM 使用中文枚举值
- **面试话术**：“这是 LLM 输出和数据格式之间的‘翻译层’问题，不是规则逻辑本身的问题。LLM 训练数据中英文语料占比更高，生成条件时默认用英文枚举。解决方案是增加一个字段值映射层，或者优化 Prompt 约束输出格式。”

### 问题 13：LLM 异常检测中 3-sigma 被零值污染

- **现象**：30 天通过率数据中有 2 个 0% 的零值异常，导致 3-sigma 方法仅识别出 2 个异常点（LLM 识别出 8 个）
- **原因**：两个 0% 把均值从 ~43% 拉低到 40.28%，标准差从 ~2.3% 扩大到 10.99%。38.52% 这种明显的业务异常点，z-score 只有 -0.16，完全检测不到
- **解决方案**：先用 LLM 自动排除零值干扰，再重新判断其他点的异常程度。或者在使用 3-sigma 前增加数据清洗步骤
- **面试话术**：“这是统计方法对异常值敏感的一个典型案例。3-sigma 假设数据服从正态分布，但真实生产数据经常有脏数据。LLM 不会被统计参数绑架，它能结合上下文判断什么是真正的异常。这个对比实验恰好体现了 LLM 在数据探查中的独特价值。”

---

## 五、Spark 相关

### 问题 14：Spark 与 Hive 版本不兼容

- **现象**：PySpark 使用 `enableHiveSupport()` 连接 Hive 时，无法读写 Hive 表
- **原因**：Spark 3.5.1 内置的 Hive 客户端版本（2.x）与云服务器独立安装的 Hive 3.x Metastore 接口不匹配
- **解决方案**：改用纯 Hive SQL 脚本（`beeline -f`）完成数据加载和 ETL，完全绕过 Spark 的 Hive 连接
- **面试话术**：“这是异构组件之间很常见的兼容性问题。与其花大量时间调试版本兼容，我选择用 Hive 原生的 LOAD DATA 和动态分区插入来完成数据入仓。这种灵活选型的思路比强行适配更高效。”

### 问题 15：PySpark 找不到 Kafka 依赖

- **现象**：Spark Streaming 作业报 `ClassNotFoundException: org.apache.spark.sql.kafka`
- **原因**：提交命令中缺少 Kafka 连接器 jar 包
- **解决方案**：使用 `--packages` 自动下载依赖：
  ```bash
  --packages org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.1
  ```

---

## 六、数据质量相关

### 问题 16：数据穿越——`result` 字段 IV 值异常

- **现象**：特征工程中，`result`（审批结果）的 IV 值高达 4.73，远超正常范围
- **原因**：数据生成器中只有审批通过的申请才产生还款记录，被拒绝的申请无还款记录。`result` 与 `target`（逾期）形成了完全的信息泄露——知道审批结果就知道是否有逾期记录
- **解决方案**：将 `result` 从特征列表中排除，并记录在数据质量文档中
- **面试话术**：“这是风控建模中最典型的数据穿越问题。模型上线时审批结果还没产生，所以 `result` 绝对不能入模。如果保留这个特征，你会得到一个 AUC 接近 1.0 的‘完美’模型，但这完全是虚假的。发现这个问题并及时排除，体现了风控建模的基本素养。”

### 问题 17：模拟数据申请金额单一（均为 500 元）

- **现象**：DWS 汇总表中所有渠道、所有日期的 `avg_amount` 都是 500 元
- **原因**：数据生成器中使用了对数正态分布 `np.random.lognormal(mean=9.0, sigma=0.8)`，但 `round()` 和 `max/min` 截断导致生成的值被过度压缩至下限
- **解决方案**：调整生成器参数或使用均匀分布 `np.random.uniform(1000, 100000)` 生成更真实的金额分布
- **面试话术**：“这个问题不影响申请量、通过率等非金额类指标的分析，但金额相关的风险分析会失去区分度。我记录了这个缺陷，并在文档中说明了后续改进方向。这也提醒我，数据生成器需要和真实数据分布做对比验证。”
