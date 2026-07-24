"""
Hudi 时间旅行验证（兼容 MOR 表）
通过 Spark Hoodie API 读取 commit 时间线并执行时间旅行查询
"""
import os
from pyspark.sql import SparkSession

spark = SparkSession.builder \
    .appName("Hudi Time Travel - MOR") \
    .master("local[2]") \
    .config("spark.serializer", "org.apache.spark.serializer.KryoSerializer") \
    .config("spark.sql.extensions", "org.apache.spark.sql.hudi.HoodieSparkSessionExtension") \
    .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.hudi.catalog.HoodieCatalog") \
    .config("spark.sql.catalogImplementation", "in-memory") \
    .getOrCreate()

spark.sparkContext.setLogLevel("WARN")

# 配置 Hudi 表路径
HUDI_BASE_PATH = "file:///tmp/hudi/risk_hudi_apply"

# ---------- 方法1：通过 Hoodie 表对象获取 commit 时间线 ----------
print("====== 尝试通过 Hoodie 表对象获取 Commit 时间线 ======")
try:
    # 使用 Hoodie 的 DataSource 直接读取时间线
    timeline_df = spark.read.format("hudi") \
        .option("hoodie.datasource.query.type", "timeline") \
        .load(HUDI_BASE_PATH + "/*")

    print("Timeline Schema:")
    timeline_df.printSchema()
    print("\nTimeline 数据:")
    timeline_df.show(20, truncate=False)

    # 提取时间戳
    if "timestamp" in timeline_df.columns:
        timestamps = [row.timestamp for row in timeline_df.select("timestamp").distinct().orderBy("timestamp").collect()]
        print(f"\n提取到 {len(timestamps)} 个时间戳:")
        for ts in timestamps:
            print(f"  {ts}")
    else:
        print("\n未找到 timestamp 列，尝试其他列名...")
        timeline_df.columns[:10]

except Exception as e:
    print(f"方法1失败: {e}")

    # ---------- 方法2：直接用 Hadoop FileSystem 列出 .hoodie 目录 ----------
    print("\n====== 方法2：直接扫描 .hoodie 元数据目录 ======")
    hadoop_conf = spark.sparkContext._jsc.hadoopConfiguration()
    fs = spark.sparkContext._jvm.java.net.URI.create("file:///tmp/hudi/risk_hudi_apply/.hoodie")
    path = spark.sparkContext._jvm.org.apache.hadoop.fs.Path("/tmp/hudi/risk_hudi_apply/.hoodie")
    file_system = path.getFileSystem(hadoop_conf)

    if file_system.exists(path):
        file_statuses = file_system.listStatus(path)
        commits = []
        for status in file_statuses:
            fname = status.getPath().getName()
            # 收集所有 .commit 或 .deltacommit 文件
            if ".commit" in fname or ".deltacommit" in fname:
                ts = fname.split(".")[0]  # 时间戳是文件名第一部分
                commits.append(ts)
        commits = sorted(set(commits))
        print(f"找到 {len(commits)} 个 commit:")
        for c in commits:
            print(f"  {c}")

        if len(commits) >= 2:
            old_commit = commits[0]
            latest_commit = commits[-1]
            print(f"\n最早 commit: {old_commit}")
            print(f"最新 commit: {latest_commit}")

            # 时间旅行查询
            print(f"\n====== 时间旅行：回到 {old_commit} ======")
            df_old = spark.read.format("hudi") \
                .option("as.of.instant", old_commit) \
                .load(HUDI_BASE_PATH + "/*")
            old_count = df_old.count()
            print(f"历史版本行数: {old_count}")

            # 当前版本
            df_current = spark.read.format("hudi").load(HUDI_BASE_PATH + "/*")
            current_count = df_current.count()
            print(f"当前版本行数: {current_count}")
            print(f"新增行数: {current_count - old_count}")

            # 新增的 apply_id
            new_ids = df_current.select("apply_id").subtract(df_old.select("apply_id"))
            print("新增的 apply_id:")
            new_ids.show(truncate=False)
        else:
            print("commit 数量不足，无法对比两个版本")
    else:
        print(f".hoodie 目录不存在: {path}")

spark.stop()