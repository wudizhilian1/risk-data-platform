### 项目日报：Day 4 (2026-07-01)

**项目名称**：大数据风控数据平台 (Risk Data Platform)  
**阶段**：第二阶段 - 离线数仓  
**核心任务**：Hive ODS 层建表与数据加载  
**负责人**：刘震宇

---

#### 一、今日目标
- [x] 编写 Hive DDL，创建 ODS 层三张原始数据表
- [x] 编写数据加载脚本，将 CSV 数据导入 Hive ODS 表
- [x] 解决 Spark 与 Hive 版本不兼容问题，完成数据导入
- [x] 验证数据完整性（行数、分区、查询）
- [x] 提交全部脚本至 Git

---

#### 二、已完成任务详情

**1. ODS 层建表 (`sql/hive/ods_ddl.sql`)**
- 在 `risk_db` 库中创建三张表：
  - `ods_user_profile`：用户画像原始数据，普通表
  - `ods_loan_apply`：贷款申请原始数据，按 `dt` 分区
  - `ods_repayment`：还款记录原始数据，按 `dt` 分区
- 使用 `TEXTFILE` 格式、逗号分隔，兼容 CSV 直接加载。
- 执行方式：`beeline -u jdbc:hive2://localhost:10000 -n root -f /root/sql/hive/ods_load.sql`，所有表创建成功。

**2. 数据加载脚本 (`sql/hive/ods_load.sql`)**

- **背景**：原计划使用 PySpark 脚本 `ods_loader.py` 加载，但因 Spark 内置 Hive 客户端版本与云服务器独立安装的 Hive 版本不兼容，直接执行 `spark.sql()` 报错，无法完成数据写入。
- **解决方案**：改为纯 Hive SQL 加载脚本，通过 **LOAD DATA + 动态分区插入** 实现，完全绕过 Spark 依赖。
- **脚本设计**：
  1. 对无分区表 `ods_user_profile` 直接使用 `LOAD DATA LOCAL INPATH ... OVERWRITE`。
  2. 对分区表，创建结构完全相同的临时表（无分区），加载整个 CSV 到临时表。
  3. 开启动态分区后，使用 `INSERT OVERWRITE TABLE ... PARTITION(dt) SELECT ..., substr(time_col,1,10) as dt FROM tmp_table` 将数据写入正式分区表。
  4. 清理临时表。
- **关键参数优化**（解决之前分区写入失败问题）：
  ```sql
  SET hive.exec.dynamic.partition=true;
  SET hive.exec.dynamic.partition.mode=nonstrict;
  SET hive.exec.max.dynamic.partitions=10000;
  SET hive.exec.max.dynamic.partitions.pernode=5000;
  SET mapreduce.job.reduces=10;
  ```
- **执行结果**：脚本成功运行，三张表数据全部加载完毕，无报错。

**3. 数据验证**
- 行数核对：
  - `ods_user_profile`：10,000 行 ✅
  - `ods_loan_apply`：100,000 行 ✅
  - `ods_repayment`：457,080 行 ✅
- 分区检查：`SHOW PARTITIONS ods_loan_apply` 显示按日期正常分区。
- 数据抽样：`SELECT * FROM ods_loan_apply WHERE dt='2024-07-08' LIMIT 5` 返回正确记录，字段无错乱。

**4. 文档与版本控制**
- 新增文件：
  - `sql/hive/ods_ddl.sql`：ODS 层建表脚本
  - `sql/hive/ods_load.sql`：Hive 数据加载脚本（纯 SQL 方案）
  - 更新 `sql/hive/README.md`，说明数仓分层和加载流程
- Git 提交：
  - `feat: add ODS DDL and Hive load script (bypass Spark incompatibility)`
  - 记录下 Spark 兼容问题及解决方案在 commit message 中
- Tag：`v0.3-ods-ready`

---

#### 三、遇到的问题与解决方案

**问题：Spark 与 Hive 版本不兼容，PySpark 无法写入 Hive 表**
- **现象**：运行 `ods_loader.py` 时抛出 `NoSuchMethodError` 或 ClassNotFound 异常，无法通过 `spark.sql` 写入 Hive。
- **原因**：云服务器上 Spark (内置 Hive 2.x) 与独立安装的 Hive 3.x Metastore 接口不匹配。
- **尝试方案**：配置 `spark.sql.hive.metastore.version` 和 `jars`，但未生效。
- **最终方案**：放弃 PySpark 导入，改为 Hive 原生 SQL 加载，利用 `LOAD DATA` 和动态分区完成数据入库。该方案更轻量，且对后续纯 SQL 数仓建模没有影响。
- **附加价值**：展示了在异构组件间灵活选择工具链的工程能力。

**问题：Hive 动态分区写入时报分区数超限**
- **现象**：直接使用 `INSERT ... PARTITION(dt)` 时报 `Number of partitions exceeded` 错误。
- **解决**：增加动态分区数上限及单节点上限，并适当增加 Reducer 数量，脚本调整后执行成功。

---

#### 四、明日计划 (Day 5)
- **核心任务**：DWD 层数据清洗与标准化
- **详细行动**：
  1. 编写 DWD DDL，定义清洗后的三张明细宽表
  2. 编写 DWD ETL 脚本（Hive SQL），实现：
     - 去重（根据业务主键）
     - 异常值处理（如负金额剔除、日期格式标准化）
     - 字段类型统一与维度退化（如省份编码映射）
  3. 运行 ETL 并验证数据质量
  4. 提交代码至 Git

---

#### 五、验收标准检查
- [x] Hive 中三张 ODS 表创建成功，结构符合设计
- [x] 数据加载脚本执行无报错，行数与源 CSV 一致
- [x] 分区字段正常工作，可查询到对应分区数据
- [x] Spark 兼容问题已解决，数据入仓链路完整
- [x] 所有脚本已推送 GitHub