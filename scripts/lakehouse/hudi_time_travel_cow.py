"""用 COW 表完整演示 Hudi 时间旅行（通过文件系统获取 commit）"""
import os
from pyspark.sql import SparkSession
from pyspark.sql.functions import lit

spark = SparkSession.builder \
    .appName("Hudi Time Travel - COW Demo") \
    .master("local[2]") \
    .config("spark.serializer", "org.apache.spark.serializer.KryoSerializer") \
    .config("spark.sql.extensions", "org.apache.spark.sql.hudi.HoodieSparkSessionExtension") \
    .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.hudi.catalog.HoodieCatalog") \
    .config("spark.sql.catalogImplementation", "in-memory") \
    .getOrCreate()

spark.sparkContext.setLogLevel("WARN")

COW_PATH = "/tmp/hudi/time_travel_demo"
FULL_PATH = "file://" + COW_PATH

# ---------- 1. 创建第一批数据 ----------
print("创建版本1数据...")
df1 = spark.createDataFrame(
    [("1", "Alice", 25), ("2", "Bob", 30), ("3", "Charlie", 35)],
    ["id", "name", "age"]
).withColumn("partition", lit("default"))

df1.write.format("hudi") \
    .option("hoodie.table.name", "demo_table") \
    .option("hoodie.datasource.write.recordkey.field", "id") \
    .option("hoodie.datasource.write.operation", "insert") \
    .option("hoodie.datasource.write.precombine.field", "id") \
    .option("hoodie.datasource.write.partitionpath.field", "partition") \
    .option("hoodie.datasource.write.keygenerator.class", "org.apache.hudi.keygen.SimpleKeyGenerator") \
    .option("hoodie.datasource.write.table.type", "COPY_ON_WRITE") \
    .mode("overwrite") \
    .save(FULL_PATH)

df_v1 = spark.read.format("hudi").load(FULL_PATH + "/*")
v1_count = df_v1.count()
print(f"版本1 行数: {v1_count}")

# ---------- 2. 第二批数据（更新 + 新增） ----------
print("\n创建版本2数据（更新 id=3 年龄，新增 id=4）...")
df2 = spark.createDataFrame(
    [("3", "Charlie", 36), ("4", "Diana", 28)],
    ["id", "name", "age"]
).withColumn("partition", lit("default"))

df2.write.format("hudi") \
    .option("hoodie.table.name", "demo_table") \
    .option("hoodie.datasource.write.recordkey.field", "id") \
    .option("hoodie.datasource.write.operation", "upsert") \
    .option("hoodie.datasource.write.precombine.field", "id") \
    .option("hoodie.datasource.write.partitionpath.field", "partition") \
    .option("hoodie.datasource.write.keygenerator.class", "org.apache.hudi.keygen.SimpleKeyGenerator") \
    .option("hoodie.datasource.write.table.type", "COPY_ON_WRITE") \
    .mode("append") \
    .save(FULL_PATH)

# ---------- 3. 读取当前版本 ----------
df_current = spark.read.format("hudi").load(FULL_PATH + "/*")
current_count = df_current.count()
print(f"当前版本行数: {current_count}")
print("当前数据:")
df_current.select("id", "name", "age").show()

# ---------- 4. 获取 commit 时间戳（直接读 .hoodie 目录） ----------
hoodie_dir = os.path.join(COW_PATH, ".hoodie")
if not os.path.exists(hoodie_dir):
    raise FileNotFoundError(f".hoodie 目录不存在: {hoodie_dir}")

commits = []
for fname in os.listdir(hoodie_dir):
    if fname.endswith(".commit"):
        ts = fname.replace(".commit", "")
        commits.append(ts)
commits.sort()
print(f"\n找到 {len(commits)} 个 commit: {commits}")

first_commit = commits[0]
print(f"使用最早 commit: {first_commit}")

# ---------- 5. 时间旅行 ----------
df_old = spark.read.format("hudi") \
    .option("as.of.instant", first_commit) \
    .load(FULL_PATH + "/*")
old_count = df_old.count()
print(f"历史版本行数: {old_count}")
print("历史数据（Charlie 年龄应为 35）:")
df_old.select("id", "name", "age").show()

print(f"\n新增行数: {current_count - old_count}")
charlie_age_current = df_current.filter("id='3'").select("age").first()[0]
charlie_age_old = df_old.filter("id='3'").select("age").first()[0]
print(f"Charlie 年龄: 历史版本={charlie_age_old}, 当前版本={charlie_age_current}")
if charlie_age_old == 35 and charlie_age_current == 36:
    print("✅ 时间旅行验证成功：数据正确回退，Upsert 生效")
else:
    print("⚠️ 数据异常")

spark.stop()