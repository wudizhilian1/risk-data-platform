"""
ODS 层数据加载脚本
功能：读取项目 data/ 目录下的 CSV 文件，写入 Hive ODS 层对应表
"""
import os
import sys
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, to_date, lit
from pyspark.sql.types import DecimalType

# ==================== 配置 ====================
# 自动定位项目根目录（脚本在 scripts/etl/ 下，根目录向上两级）
# BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# DATA_DIR = os.path.join(BASE_DIR, 'data')
# 自动定位项目根目录（如果脚本在 /root/risk_etl/scripts/etl/ 下）
# BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# 或者直接写绝对路径
DATA_DIR = '/root/data'
# 输入文件
USER_CSV   = os.path.join(DATA_DIR, 'user_profile.csv')
APPLY_CSV  = os.path.join(DATA_DIR, 'loan_apply.csv')
REPAY_CSV  = os.path.join(DATA_DIR, 'repayment.csv')

# Hive 数据库名
DB_NAME = 'risk_db'

# ==================== Spark 初始化 ====================
spark = SparkSession.builder \
    .appName("ODS_Loader") \
    .enableHiveSupport() \
    .getOrCreate()

spark.sql(f"USE {DB_NAME}")

# ==================== 1. 加载用户画像 ====================
print("开始加载用户画像数据...")
user_df = spark.read \
    .option("header", "true") \
    .option("inferSchema", "false") \
    .csv(USER_CSV)

# 类型转换（保证与 Hive 表定义一致）
user_df = user_df.select(
    col("user_id").cast("string"),
    col("name").cast("string"),
    col("gender").cast("string"),
    col("age").cast("int"),
    col("id_province").cast("string"),
    col("id_city").cast("string"),
    col("education").cast("string"),
    col("marital_status").cast("string"),
    col("occupation").cast("string"),
    col("income_level").cast("string"),
    col("credit_score").cast("int"),
    col("reg_time").cast("string")
)

print(f"用户画像记录数：{user_df.count()}")
user_df.write.mode("overwrite").insertInto("ods_user_profile")
print("用户画像数据写入完成。")

# ==================== 2. 加载贷款申请 ====================
print("开始加载贷款申请数据...")
apply_df = spark.read \
    .option("header", "true") \
    .option("inferSchema", "false") \
    .csv(APPLY_CSV)

apply_df = apply_df.select(
    col("apply_id").cast("string"),
    col("user_id").cast("string"),
    col("apply_time").cast("string"),
    col("apply_amount").cast(DecimalType(10, 2)),
    col("apply_term").cast("int"),
    col("apply_purpose").cast("string"),
    col("device_id").cast("string"),
    col("ip_address").cast("string"),
    col("channel").cast("string"),
    col("result").cast("string"),
    col("refuse_reason").cast("string")
)

# 添加分区列：取申请时间的日期部分
apply_df = apply_df.withColumn("dt", to_date(col("apply_time")))

print(f"贷款申请记录数：{apply_df.count()}")
apply_df.write.mode("overwrite").partitionBy("dt").insertInto("ods_loan_apply")
print("贷款申请数据写入完成。")

# ==================== 3. 加载还款记录 ====================
print("开始加载还款记录数据...")
repay_df = spark.read \
    .option("header", "true") \
    .option("inferSchema", "false") \
    .csv(REPAY_CSV)

repay_df = repay_df.select(
    col("repay_id").cast("string"),
    col("apply_id").cast("string"),
    col("user_id").cast("string"),
    col("loan_date").cast("string"),
    col("period_no").cast("int"),
    col("due_date").cast("string"),
    col("repay_date").cast("string"),
    col("due_amount").cast(DecimalType(10, 2)),
    col("repay_amount").cast(DecimalType(10, 2)),
    col("overdue_days").cast("int")
)

# 添加分区列：取放款日期的日期部分
repay_df = repay_df.withColumn("dt", to_date(col("loan_date")))

print(f"还款记录数：{repay_df.count()}")
repay_df.write.mode("overwrite").partitionBy("dt").insertInto("ods_repayment")
print("还款记录数据写入完成。")

# ==================== 验证 ====================
print("\n====== 验证数据行数 ======")
for tbl in ['ods_user_profile', 'ods_loan_apply', 'ods_repayment']:
    cnt = spark.sql(f"SELECT count(*) FROM {tbl}").collect()[0][0]
    print(f"{tbl}: {cnt} 行")

print("\n====== 贷款申请表分区示例 ======")
spark.sql("SHOW PARTITIONS ods_loan_apply").show()

print("ODS 层数据加载全部完成。")
spark.stop()