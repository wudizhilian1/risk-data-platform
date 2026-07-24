# Apache Hudi 环境搭建记录

## 1. 版本信息
| 组件 | 版本 | 备注 |
|------|------|------|
| Apache Spark | 3.5.1 | 已安装于 `/software/spark-3.5.1` |
| Apache Hudi | 0.15.0 | 使用 `hudi-spark3.5-bundle_2.12` |
| Scala | 2.12 | 与 Spark 编译版本一致 |
| Java | 1.8 / 11 | 建议使用 JDK 8 或 11 |
| Python | 3.x | PySpark 环境 |

## 2. 安装步骤

### 2.1 下载 Hudi Spark Bundle Jar
```bash
mkdir -p ~/jars
wget https://repo1.maven.org/maven2/org/apache/hudi/hudi-spark3.5-bundle_2.12/0.15.0/hudi-spark3.5-bundle_2.12-0.15.0.jar -P ~/jars/
```

> 如果 Maven 下载缓慢，可前往 Hudi 官方 GitHub Releases 页面手动下载。

### 2.2 启动 PySpark 时引入 Hudi 依赖
```bash
  spark-submit --master local[2] \
    --jars ~/jars/hudi-spark3.5-bundle_2.12-0.15.0.jar \
    --conf spark.driver.extraClassPath=~/jars/hudi-spark3.5-bundle_2.12-0.15.0.jar \
    scripts/lakehouse/hudi_env_check.py
```

或者在 PySpark 代码中直接配置 SparkSession：
```python
spark = SparkSession.builder \
        .appName("Hudi Env Check") \
        .master("local[2]") \
        .config("spark.serializer", "org.apache.spark.serializer.KryoSerializer") \
        .config("spark.sql.extensions", "org.apache.spark.sql.hudi.HoodieSparkSessionExtension") \
        .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.hudi.catalog.HoodieCatalog") \
        .config("spark.sql.catalogImplementation", "in-memory") \
        .getOrCreate()
```

### 2.3 环境验证脚本
创建测试表并读写验证（见 `scripts/lakehouse/hudi_env_check.py`）。

## 3. 验证结果
- ✅ Hudi jar 包加载成功
- ✅ 测试表写入 3 条记录（COPY_ON_WRITE 模式）
- ✅ 数据读取正常，包含完整业务列
- ✅ Hudi 元数据列（_hoodie_commit_time, _hoodie_record_key 等）自动生成

## 4. 关键配置说明
| 配置项 | 值 | 说明 |
|--------|----|------|
| `hoodie.datasource.write.recordkey.field` | `id` | 主键字段，用于 Upsert 和去重 |
| `hoodie.datasource.write.operation` | `insert` / `upsert` | 操作类型：insert 仅插入，upsert 覆盖更新 |
| `hoodie.datasource.write.table.type` | `COPY_ON_WRITE` | 存储模式：COW 读优化，MOR 写优化 |
| `hoodie.datasource.write.keygenerator.class` | `org.apache.hudi.keygen.SimpleKeyGenerator` | 键生成器：SimpleKeyGenerator 单字段主键 |

## 5. 下一步
- 批量导入 Home Credit 数据集
- 验证流式 Upsert 和时间旅行查询
