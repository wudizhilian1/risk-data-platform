package com.risk.flink;

import org.apache.kafka.clients.producer.KafkaProducer;
import org.apache.kafka.clients.producer.ProducerConfig;
import org.apache.kafka.clients.producer.ProducerRecord;
import org.apache.kafka.common.serialization.StringSerializer;

import java.util.Properties;
import java.util.Random;

/**
 * 模拟数据生成器：为 Flink CEP 测试提供正常和欺诈申请流
 */
public class KafkaDataGenerator {

    private static final String KAFKA_BROKERS = "47.108.21.181:9092";
    private static final String TOPIC = "apply_events";
    private static final Random RAND = new Random();

    public static void main(String[] args) throws Exception {
        Properties props = new Properties();
        props.put(ProducerConfig.BOOTSTRAP_SERVERS_CONFIG, KAFKA_BROKERS);
        props.put(ProducerConfig.KEY_SERIALIZER_CLASS_CONFIG, StringSerializer.class.getName());
        props.put(ProducerConfig.VALUE_SERIALIZER_CLASS_CONFIG, StringSerializer.class.getName());

        KafkaProducer<String, String> producer = new KafkaProducer<>(props);

        String fraudDeviceId = "FRAUD-DEVICE-001";
        String fraudIp = "192.168.99.99";

        System.out.println("开始发送模拟申请数据...");

        // ========== 1. 发送 20 条正常申请 ==========
        System.out.println("阶段1: 发送正常申请（各设备不超过2次）...");
        for (int i = 1; i <= 20; i++) {
            String json = buildApplyJson(
                    "APP_NORMAL_" + i,
                    "USR_" + (1000 + i),
                    "DEVICE-NORMAL-" + (i % 10 + 1),
                    "192.168.1." + (i % 20 + 1)
            );
            producer.send(new ProducerRecord<>(TOPIC, json));
            System.out.println("  [正常] " + json);
            Thread.sleep(500); // 间隔 500ms
        }

        // ========== 2. 制造欺诈攻击：同一设备 1小时内 5 次申请 ==========
        System.out.println("\n阶段2: 模拟欺诈攻击（同一设备短时间高频申请）...");
        for (int i = 1; i <= 5; i++) {
            String json = buildApplyJson(
                    "APP_FRAUD_" + i,
                    "USR_FRAUD_" + (2000 + i),
                    fraudDeviceId,
                    fraudIp
            );
            producer.send(new ProducerRecord<>(TOPIC, json));
            System.out.println("  [欺诈] " + json);
            Thread.sleep(2000); // 间隔 2 秒，模拟高速申请
        }

        // ========== 3. 继续发送正常申请，稀释流量 ==========
        System.out.println("\n阶段3: 继续发送正常申请...");
        for (int i = 21; i <= 30; i++) {
            String json = buildApplyJson(
                    "APP_NORMAL_" + i,
                    "USR_" + (1000 + i),
                    "DEVICE-NORMAL-" + (i % 10 + 1),
                    "192.168.1." + (i % 20 + 1)
            );
            producer.send(new ProducerRecord<>(TOPIC, json));
            System.out.println("  [正常] " + json);
            Thread.sleep(500);
        }

        producer.flush();
        producer.close();
        System.out.println("\n数据发送完成！如果 Flink 作业正在运行，应能看到 FRAUD ALERT 输出。");
    }

    private static String buildApplyJson(String applyId, String userId, String deviceId, String ip) {
        return String.format(
                "{\"apply_id\":\"%s\",\"user_id\":\"%s\",\"device_id\":\"%s\",\"ip_address\":\"%s\",\"apply_time\":\"%d\"}",
                applyId, userId, deviceId, ip, System.currentTimeMillis()
        );
    }
}