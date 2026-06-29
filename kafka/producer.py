import json
import time
import pandas as pd
from kafka import KafkaProducer
import os

# 配置
KAFKA_BROKER = '47.108.21.181:9092'
APPLY_TOPIC = 'apply_events'
TXN_TOPIC = 'txn_events'

# 数据文件路径（相对于项目根目录）
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, 'data')
APPLY_CSV = os.path.join(DATA_DIR, 'loan_apply.csv')
REPAY_CSV = os.path.join(DATA_DIR, 'repayment.csv')

# 发送间隔（秒），模拟真实流量的时间节奏
SEND_INTERVAL = 0.001

#初始化
producer = KafkaProducer(
    bootstrap_servers=KAFKA_BROKER,
    value_serializer=lambda v: json.dumps(v, default=str).encode('utf-8'),
    key_serializer=lambda k: k.encode('utf-8') if k else None,
    acks='all',
    retries=3,
)

def send_csv_to_kafka(csv_path, topic, key_col, time_col=None):
    """
        读取CSV文件，逐行发送到指定Kafka Topic
        :param csv_path: CSV文件路径
        :param topic: Kafka Topic名称
        :param key_col: 作为消息Key的列名
        :param time_col: 用于排序的时间列名（可选）
        """
    df = pd.read_csv(csv_path)
    print(f"读取 {len(df)} 条记录，准备发送到 {topic}")
    # 如果指定了时间列，则按时间排序以模拟真实时序
    if time_col and time_col in df.columns:
        df[time_col] = pd.to_datetime(df[time_col])
        df = df.sort_values(time_col)

    sent_count = 0
    for _, row in df.iterrows():
        #将行转化为字典，作为消息体
        msg = row.to_dict()
        #处理NaN转化为None
        for k,v in msg.items():
            if pd.isnull(v):
                msg[k] = None
        key = str(msg.get(key_col, ''))
        #发送消息
        future = producer.send(topic, key=key, value=msg)
        # 可选择同步等待确认
        try:
            future.get(timeout=10)
        except Exception as e:
            print(f"发送失败: {e}")
            continue
        sent_count += 1
        if sent_count % 1000 == 0:
            print(f"已发送 {sent_count} 条...")
        time.sleep(SEND_INTERVAL)
    #确保所有消息发送完毕
    producer.flush()
    print(f"发送完成：{sent_count} 条消息成功发送至 {topic}")

if __name__ == '__main__':
    print("====== Kafka 数据生产者 ======")

    print("\n[1/2] 发送贷款申请事件...")
    send_csv_to_kafka(APPLY_CSV, APPLY_TOPIC, 'apply_id', 'apply_time')

    print("\n[2/2] 发送还款记录事件...")
    send_csv_to_kafka(REPAY_CSV, TXN_TOPIC, 'repay_id')

    print("\n全部数据发送完毕。")