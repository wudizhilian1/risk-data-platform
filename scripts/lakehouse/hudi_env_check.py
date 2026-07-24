# scripts/lakehouse/hudi_env_check.py
"""
Hudi 环境验证：检查 PySpark 能否正常加载 Hudi
"""
from pyspark.sql import SparkSession
import os
from pyspark.sql.functions import lit


def main():
    spark = SparkSession.builder \
        .appName("Hudi Env Check") \
        .master("local[2]") \
        .config("spark.serializer", "org.apache.spark.serializer.KryoSerializer") \
        .config("spark.sql.extensions", "org.apache.spark.sql.hudi.HoodieSparkSessionExtension") \
        .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.hudi.catalog.HoodieCatalog") \
        .config("spark.sql.catalogImplementation", "in-memory") \
        .getOrCreate()
    base_path = "file:///tmp/hudi_test_day21"
    # 创建测试数据
    df = spark.createDataFrame(
        [("1", "Alice", 25), ("2", "Bob", 30), ("3", "Charlie", 35)],
        ["id", "name", "age"]
    )

    df_with_partition = df.withColumn("partition", lit("default"))

    # 写入 Hudi 表
    df_with_partition.write.format("hudi") \
        .option("hoodie.table.name", "test_table") \
        .option("hoodie.datasource.write.recordkey.field", "id") \
        .option("hoodie.datasource.write.operation", "insert") \
        .option("hoodie.datasource.write.precombine.field", "id") \
        .option("hoodie.datasource.write.partitionpath.field", "partition") \
        .option("hoodie.datasource.write.keygenerator.class", "org.apache.hudi.keygen.SimpleKeyGenerator") \
        .option("hoodie.datasource.write.table.type", "COPY_ON_WRITE") \
        .mode("overwrite") \
        .save(base_path)

    print(f"Hudi 表写入成功，路径：{base_path}")

    # 读取 Hudi 表
    read_df = spark.read.format("hudi").load(base_path)
    print("Hudi 表数据：")
    read_df.show()

    spark.stop()

if __name__ == "__main__":
    main()