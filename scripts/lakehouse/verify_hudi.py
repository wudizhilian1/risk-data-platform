"""验证 Hudi 流式 Upsert 结果"""
from pyspark.sql import SparkSession

spark = SparkSession.builder \
    .appName("Verify Hudi Upsert") \
    .master("local[2]") \
    .config("spark.serializer", "org.apache.spark.serializer.KryoSerializer") \
    .config("spark.sql.extensions", "org.apache.spark.sql.hudi.HoodieSparkSessionExtension") \
    .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.hudi.catalog.HoodieCatalog") \
    .config("spark.sql.catalogImplementation", "in-memory") \
    .getOrCreate()

spark.sparkContext.setLogLevel("WARN")

HUDI_BASE_PATH = "file:///tmp/hudi/risk_hudi_apply"

# 读取 Hudi 表
df = spark.read.format("hudi").load(HUDI_BASE_PATH + "/*")
total_rows = df.count()
print(f"总行数: {total_rows}")

# 查询新申请
print("\n新申请记录:")
df.filter(df.apply_id.isin("new_001", "new_002", "new_003")) \
  .select("apply_id", "user_id", "apply_amount", "target").show(truncate=False)

# 查询更新后金额
print("更新后金额 (100003, 100006):")
df.filter(df.apply_id.isin("100003", "100006")) \
  .select("apply_id", "apply_amount", "target").show(truncate=False)

spark.stop()