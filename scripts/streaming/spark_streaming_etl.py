"""
Spark Streaming ETL: 从 Kafka 消费申请事件，实时写入 Hive 离线表
"""
from pyspark.sql import SparkSession
from pyspark.sql.functions import from_json, col, to_date, lit, current_timestamp
from pyspark.sql.types import StructType, StructField, StringType, DoubleType, IntegerType, TimestampType

# ==================== 配置 ====================
KAFKA_BROKER = "172.24.241.66:9092"  # 修改为实际地址
TOPIC = "apply_events"
HIVE_DB = "risk_db"
HIVE_TABLE = "ods_loan_apply_stream"
CHECKPOINT_DIR = "/tmp/spark_streaming_checkpoint"
# Hive 仓库路径（独立 Hive 的 warehouse 目录）
# WAREHOUSE_DIR = "/user/hive/warehouse/risk_db.db"
WAREHOUSE_PATH = f"/user/hive/warehouse/{HIVE_DB}.db/{HIVE_TABLE}"

# ==================== 1. 创建 SparkSession ====================
# spark = SparkSession.builder \
#     .appName("Spark Streaming ETL - Apply Events") \
#     .config("spark.sql.streaming.schemaInference", "true") \
#     .config("spark.sql.warehouse.dir", WAREHOUSE_DIR) \
#     .enableHiveSupport() \
#     .getOrCreate()
spark = SparkSession.builder \
    .appName("Spark Streaming ETL - Apply Events") \
    .config("spark.sql.streaming.schemaInference", "true") \
    .getOrCreate()   # 不加 enableHiveSupport()
spark.sparkContext.setLogLevel("WARN")
# ==================== 2. 定义 JSON 数据模式 ====================
# 根据 apply_events 的实际字段
apply_schema = StructType([
    StructField("apply_id", StringType(), True),
    StructField("user_id", StringType(), True),
    StructField("apply_time", StringType(), True),
    StructField("apply_amount", DoubleType(), True),
    StructField("apply_term", IntegerType(), True),
    StructField("apply_purpose", StringType(), True),
    StructField("device_id", StringType(), True),
    StructField("ip_address", StringType(), True),
    StructField("channel", StringType(), True),
    StructField("result", StringType(), True),
    StructField("refuse_reason", StringType(), True)
])
# ==================== 3. 连接 Kafka 读取流 ====================
raw_stream = spark.readStream \
    .format("kafka") \
    .option("kafka.bootstrap.servers", KAFKA_BROKER) \
    .option("subscribe", TOPIC) \
    .option("startingOffsets", "latest") \
    .option("failOnDataLoss", "false") \
    .load()
# 将 value 转为字符串并解析 JSON
json_stream = raw_stream.selectExpr("CAST(value AS STRING) as json_str") \
    .select(from_json(col("json_str"), apply_schema).alias("data")) \
    .select("data.*")
# ==================== 4. 数据清洗与转换 ====================
# 过滤空 apply_id
cleaned_stream = json_stream.filter(col("apply_id").isNotNull()) \
    .withColumn("apply_amount", col("apply_amount").cast(DoubleType())) \
    .withColumn("apply_term", col("apply_term").cast(IntegerType())) \
    .withColumn("dt", to_date(col("apply_time"))) \
    .withColumn("etl_time", current_timestamp())

# ==================== 5. 写入 Hive 表（使用流式 foreachBatch 写入） ====================
def write_to_hive(batch_df, batch_id):
    """将微批次数据写入 Hive 分区表"""
    if batch_df.isEmpty():
        return
    # 动态分区写入
    batch_df.write \
        .mode("append") \
        .partitionBy("dt") \
        .format("parquet") \
        .save(WAREHOUSE_PATH)
    print(f"Batch {batch_id}: 写入 {batch_df.count()} 条记录到 {WAREHOUSE_PATH}")
# 使用 foreachBatch 方式输出
query = cleaned_stream.writeStream \
    .foreachBatch(write_to_hive) \
    .outputMode("append") \
    .option("checkpointLocation", CHECKPOINT_DIR) \
    .trigger(processingTime="30 seconds") \
    .start()

print("Spark Streaming ETL 作业已启动，等待数据...")
query.awaitTermination()
