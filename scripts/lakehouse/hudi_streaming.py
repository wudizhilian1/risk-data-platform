"""
Hudi 流式写入：从 Kafka 消费申请事件，实时写入 Hudi 表（MOR 模式，Upsert）
"""
from pyspark.sql import SparkSession
from pyspark.sql.functions import from_json, col, lit
from pyspark.sql.types import StructType, StructField, StringType, DoubleType, IntegerType

# ==================== 配置 ====================
KAFKA_BROKER = "172.24.241.66:9092"  #内网地址
TOPIC = "apply_events"
HUDI_TABLE_NAME = "risk_hudi_apply"
HUDI_BASE_PATH = "file:///tmp/hudi/risk_hudi_apply"
CHECKPOINT_DIR = "file:///tmp/hudi_checkpoint_streaming"

# 定义 JSON 消息的 schema（与申请事件字段对应）
apply_schema = StructType([
    StructField("apply_id", StringType(), True),
    StructField("user_id", StringType(), True),
    StructField("apply_amount", DoubleType(), True),
    StructField("age", IntegerType(), True),
    StructField("education", StringType(), True),
    StructField("gender", StringType(), True),
    StructField("credit_score", IntegerType(), True),
    StructField("target", IntegerType(), True)   # 0/1，分区用
])

# ==================== SparkSession ====================
spark = SparkSession.builder \
    .appName("Hudi Streaming Upsert") \
    .master("local[2]") \
    .config("spark.serializer", "org.apache.spark.serializer.KryoSerializer") \
    .config("spark.sql.extensions", "org.apache.spark.sql.hudi.HoodieSparkSessionExtension") \
    .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.hudi.catalog.HoodieCatalog") \
    .config("spark.sql.catalogImplementation", "in-memory") \
    .getOrCreate()

spark.sparkContext.setLogLevel("WARN")

# ==================== 读取 Kafka 流 ====================
raw_stream = spark.readStream \
    .format("kafka") \
    .option("kafka.bootstrap.servers", KAFKA_BROKER) \
    .option("subscribe", TOPIC) \
    .option("startingOffsets", "latest") \
    .option("failOnDataLoss", "false") \
    .option("kafka.admin.timeout.ms", "60000") \
    .option("kafka.bootstrap.servers", "172.24.241.66:9092") \
    .load()

# 解析 JSON
json_stream = raw_stream.selectExpr("CAST(value AS STRING) as json_str") \
    .select(from_json(col("json_str"), apply_schema).alias("data")) \
    .select("data.*")

# 添加分区列（target 转字符串）
parsed_stream = json_stream.withColumn("target_partition", col("target").cast("string"))

# ==================== 定义 foreachBatch 写入 Hudi 的回调 ====================
def write_to_hudi(batch_df, batch_id):
    """将微批次数据以 Upsert 方式写入 Hudi 表"""
    if batch_df.isEmpty():
        print(f"Batch {batch_id}: 无数据，跳过")
        return

    count = batch_df.count()
    print(f"Batch {batch_id}: 写入 {count} 条记录")

    hudi_options = {
        "hoodie.table.name": HUDI_TABLE_NAME,
        "hoodie.datasource.write.recordkey.field": "apply_id",
        "hoodie.datasource.write.operation": "upsert",
        "hoodie.datasource.write.precombine.field": "apply_id",
        "hoodie.datasource.write.partitionpath.field": "target_partition",
        "hoodie.datasource.write.keygenerator.class": "org.apache.hudi.keygen.SimpleKeyGenerator",
        "hoodie.datasource.write.table.type": "MERGE_ON_READ",  # MOR 模式
        # 去掉 compaction 相关配置
    }

    batch_df.write \
        .format("hudi") \
        .options(**hudi_options) \
        .mode("append") \
        .save(HUDI_BASE_PATH)

# ==================== 启动流查询 ====================
query = parsed_stream.writeStream \
    .foreachBatch(write_to_hudi) \
    .outputMode("append") \
    .option("checkpointLocation", CHECKPOINT_DIR) \
    .trigger(processingTime="10 seconds") \
    .start()

print("Spark Streaming 作业已启动，等待 Kafka 数据...")
query.awaitTermination()