"""
Hudi 批量数据加载：将 Home Credit 清洗后数据写入 Hudi 表
"""
import os
import time
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, lit

# ==================== 配置 ====================
DATA_PATH = "file:///root/risk-data-platform/model/data/home_credit_cleaned.csv"
HUDI_TABLE_NAME = "risk_hudi_apply"
HUDI_BASE_PATH = "file:///tmp/hudi/risk_hudi_apply"

# ==================== SparkSession ====================
# 与 Day 21 验证成功完全一致的配置
spark = SparkSession.builder \
    .appName("Hudi Bulk Load - Home Credit") \
    .master("local[2]") \
    .config("spark.serializer", "org.apache.spark.serializer.KryoSerializer") \
    .config("spark.sql.extensions", "org.apache.spark.sql.hudi.HoodieSparkSessionExtension") \
    .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.hudi.catalog.HoodieCatalog") \
    .config("spark.sql.catalogImplementation", "in-memory") \
    .getOrCreate()

spark.sparkContext.setLogLevel("WARN")

# ==================== 读取 CSV ====================
print("读取 CSV 数据...")
start_time = time.time()

df = spark.read.option("header", "true").option("inferSchema", "true").csv(DATA_PATH)
total_rows = df.count()
print(f"原始数据行数: {total_rows}")

# ==================== 选取核心字段 ====================
selected_cols = [
    "apply_id", "user_id", "apply_amount", "age",
    "education", "gender", "credit_score", "target"
]
# 只保留 CSV 中存在的列
selected_cols = [c for c in selected_cols if c in df.columns]
df_selected = df.select(selected_cols)

# 类型转换确保一致
df_selected = df_selected.withColumn("apply_amount", col("apply_amount").cast("double")) \
                         .withColumn("age", col("age").cast("int")) \
                         .withColumn("credit_score", col("credit_score").cast("int")) \
                         .withColumn("target", col("target").cast("int"))

# 添加分区列（target 字段转字符串，作为分区路径）
df_selected = df_selected.withColumn("target_partition", col("target").cast("string"))

print(f"选取字段: {selected_cols}")
print("Sample 数据:")
df_selected.show(5, truncate=False)

# ==================== 写入 Hudi 表（COW 模式） ====================
print("\n开始写入 Hudi 表...")
hudi_start = time.time()

hudi_options = {
    "hoodie.table.name": HUDI_TABLE_NAME,
    "hoodie.datasource.write.recordkey.field": "apply_id",
    "hoodie.datasource.write.operation": "insert",
    "hoodie.datasource.write.precombine.field": "apply_id",
    "hoodie.datasource.write.partitionpath.field": "target_partition",
    "hoodie.datasource.write.keygenerator.class": "org.apache.hudi.keygen.SimpleKeyGenerator",
    "hoodie.datasource.write.table.type": "MERGE_ON_READ",
}

df_selected.write \
    .format("hudi") \
    .options(**hudi_options) \
    .mode("overwrite") \
    .save(HUDI_BASE_PATH)

hudi_end = time.time()
write_time = hudi_end - hudi_start
print(f"Hudi 表写入完成，耗时: {write_time:.2f} 秒")

# ==================== 验证数据完整性 ====================
print("\n验证数据完整性...")
hudi_df = spark.read.format("hudi").load(HUDI_BASE_PATH + "/*")
hudi_rows = hudi_df.count()
print(f"Hudi 表总行数: {hudi_rows}")

# 检查 target 分布
print("Target 分布:")
hudi_df.groupBy("target").count().show()

# 检查 Sample 数据（只看业务列，不看 _hoodie_ 元数据）
print("Sample 业务数据:")
hudi_df.select("apply_id", "user_id", "apply_amount", "age", "credit_score", "target").show(5, truncate=False)

# ==================== 对比 Hive LOAD DATA 耗时 ====================
# Hive LOAD DATA 30万条大约 5 秒（参考 Day 14）
print(f"\n====== 性能对比 ======")
print(f"Hive LOAD DATA (30万条): ~5 秒")
print(f"Hudi COW INSERT (30万条): {write_time:.2f} 秒")
print(f"Hudi 额外耗时: {write_time - 5:.2f} 秒（用于生成 Parquet 文件 + 元数据）")

spark.stop()

# ==================== 最终验证 ====================
if hudi_rows == total_rows:
    print(f"\n✅ 数据完整性验证通过：行数 = {total_rows}")
else:
    print(f"\n⚠️ 行数不匹配！CSV 原始 {total_rows} 行，Hudi 表 {hudi_rows} 行")