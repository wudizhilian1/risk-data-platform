### 项目日报：Day 21 (2026-07-24)

**项目名称**：大数据风控数据平台 (Risk Data Platform)  
**阶段**：V3.0 深化 —— Hudi 湖仓一体环境搭建  
**核心任务**：集成 Apache Hudi 到现有 Spark 环境，验证基础功能  
**负责人**：刘震宇

---

#### 一、今日目标
- [x] 下载 Hudi Spark Bundle Jar（适配 Spark 3.5）
- [x] 编写 `scripts/lakehouse/hudi_env_check.py` 环境验证脚本
- [x] 在云服务器上成功加载 Hudi 依赖，创建测试 Hudi 表
- [x] 写入 3 条测试记录并成功读取
- [x] 编写 `docs/hudi-setup.md` 环境搭建文档
- [x] 提交代码至 Git

---

#### 二、已完成任务详情

**1. Hudi 环境集成**
- 下载 `hudi-spark3.5-bundle_2.12-0.15.0.jar` 至 `~/jars/`
- 启动 PySpark 时通过 `--jars` 参数加载 Hudi 依赖
- 配置 SparkSession：
  - `spark.serializer` = `org.apache.spark.serializer.KryoSerializer`
  - `spark.sql.extensions` = `org.apache.spark.sql.hudi.HoodieSparkSessionExtension`
  - `spark.sql.catalog.spark_catalog` = `org.apache.spark.sql.hudi.catalog.HoodieCatalog`

**2. 功能验证**
- 创建测试 DataFrame（id、name、age 三列，3 行）
- 写入 Hudi 表（COPY_ON_WRITE 模式，路径 `/tmp/hudi_test_day21`）
- 成功读取并显示数据，包含完整的 Hudi 元数据列：
  - `_hoodie_commit_time`: `20260724154203181`
  - `_hoodie_record_key`: 1、2、3
  - `_hoodie_partition_path`: `default`
- Spark 正常退出，无 ERROR 日志。

**3. 关键发现**
- Hudi 自动为每行数据添加 5 个元数据列，用于支持 Upsert、时间旅行、增量查询等高级特性。
- COPY_ON_WRITE 模式下，每次写入会生成新的 Parquet 文件，适合读多写少的场景（如批量导入）。

---

#### 三、明日计划 (Day 22)
- **核心任务**：将 Home Credit 30 万条数据批量写入 Hudi 表
- **详细行动**：
  1. 编写 `scripts/lakehouse/hudi_loader.py`
  2. 读取 `model/data/home_credit_cleaned.csv`
  3. 以 `apply_id` 为 record key，`target` 为分区键
  4. COW 模式写入，验证行数 = 307,511
  5. 记录写入耗时，与 Hive LOAD DATA 对比

---

#### 四、遇到的问题与解决方案
##### ❌ 问题 1：Spark Master 连接失败
- **现象**：  
  `Failed to connect to master localhost:7077`  
- **原因**：  
  提交命令未指定 `--master`，脚本中 `SparkSession.builder` 也未设置，默认尝试连接 Standalone 集群，但集群未启动。  
- **解决方法**：  
  在提交命令中添加 `--master local[2]`，或在 `SparkSession.builder` 中显式设置 `.master("local[2]")`。

---

##### ❌ 问题 2：KeyGenerator 实例化失败（缺少分区字段）
- **现象**：  
  `Unable to instantiate class org.apache.hudi.keygen.SimpleKeyGenerator`，并提示 `Property hoodie.datasource.write.partitionpath.field not found`。  
- **原因**：  
  `SimpleKeyGenerator` 要求必须配置分区字段，而代码中未指定。  
- **解决方法**：  
  在 DataFrame 中添加常量分区列（如 `withColumn("partition", lit("default"))`），并在写入选项中配置 `hoodie.datasource.write.partitionpath.field=partition`。

---

##### ❌ 问题 3：Hive 元数据兼容性错误
- **现象**：  
  `Identifier principalName is unresolved (not a static field)`，堆栈指向 Hive Metastore 访问。  
- **原因**：  
  Spark 3.5.1 内置的 Hive 客户端与独立部署的 Hive 4.0.0 版本不兼容，导致元数据调用失败。  
- **解决方法**：  
  在 `SparkSession` 配置中添加 `spark.sql.catalogImplementation=in-memory`，强制使用内存 Catalog，绕过 Hive Metastore，避免元数据交互。

---

##### ❌ 问题 4：HDFS 写入权限或路径问题（可选）
- **现象**：  
  写入 HDFS 路径时可能遇到权限或目录不存在的问题（虽未直接出现，但为简化测试，改用本地文件）。  
- **原因**：  
  HDFS 可能因安全模式或权限限制导致写入失败。  
- **解决方法**：  
  将写入路径改为本地文件系统 `file:///tmp/hudi_test_day21`，避开 HDFS 依赖，专注于 Hudi 功能验证。

---
##### ✅ 最终成功配置摘要
- **SparkSession 配置**：
  - `master("local[2]")`
  - `spark.sql.catalogImplementation = in-memory`
  - 启用 Hudi 扩展和 Catalog
- **写入参数**：
  - 添加常量分区列 `partition`，并配置 `hoodie.datasource.write.partitionpath.field`
  - 使用 `SimpleKeyGenerator`
  - 表类型 `COPY_ON_WRITE`
  - 写入模式 `overwrite`
  - 保存路径 `file:///tmp/hudi_test_day21`
- **提交命令**：
  ```bash
  spark-submit --master local[2] \
    --jars ~/jars/hudi-spark3.5-bundle_2.12-0.15.0.jar \
    --conf spark.driver.extraClassPath=~/jars/hudi-spark3.5-bundle_2.12-0.15.0.jar \
    scripts/lakehouse/hudi_env_check.py
  ```

---

##### 📌 经验教训
1. **Hudi 对分区字段要求严格**：即使不需要分区，也要显式提供，或使用 `NonpartitionedKeyGenerator`（需确认类名是否正确）。
2. **Spark 与独立 Hive 的兼容性**：使用 `in-memory` Catalog 可以快速绕过，但会牺牲 Hive 元数据同步能力。
3. **本地文件系统可用于快速验证**：避免 HDFS 权限、安全模式等干扰，专注功能测试。

#### 五、验收标准检查
- [x] Hudi jar 包加载成功
- [x] 测试表创建并写入数据
- [x] 读取数据成功，业务列完整
- [x] `docs/hudi-setup.md` 已编写
- [x] 代码已推送 GitHub
