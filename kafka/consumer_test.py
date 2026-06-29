from kafka import KafkaProducer, KafkaConsumer
import json

#配置
KAFKA_BROKER = '47.108.21.181:9092'
APPLY_TOPIC = 'apply_events'
TXN_TOPIC = 'txn_events'

def consume_and_display(topic, max_messages=5):
    """
    消费指定Topic消息，打印前max_message条
    """
    consumer = KafkaConsumer(
        topic,
        bootstrap_servers=KAFKA_BROKER,
        auto_offset_reset='earliest',
        enable_auto_commit=True,
        value_deserializer=lambda m: json.loads(m.decode('utf-8')) if m else {},
        key_deserializer=lambda k: k.decode('utf-8') if k else None
    )
    print(f"\n消费 Topic: {topic} (显示前 {max_messages} 条)")
    count = 0
    for msg in consumer:
        print(f"Offset: {msg.offset}, Partition: {msg.partition}, Key: {msg.key}")
        print(f"数据: {json.dumps(msg.value, indent=2, ensure_ascii=False)}")
        print("-" * 40)
        count += 1
        if count >= max_messages:
            break
    consumer.close()

if __name__ == '__main__':
    print("====== Kafka 消费者测试 ======")
    consume_and_display(APPLY_TOPIC, max_messages=3)
    consume_and_display(TXN_TOPIC, max_messages=3)