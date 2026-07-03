package com.risk.flink;

import org.apache.flink.api.common.eventtime.TimestampAssigner;
import org.apache.flink.api.common.eventtime.TimestampAssignerSupplier;
import org.apache.flink.api.common.eventtime.WatermarkStrategy;
import org.apache.flink.api.common.serialization.SimpleStringSchema;
import org.apache.flink.cep.CEP;
import org.apache.flink.cep.PatternStream;
import org.apache.flink.cep.functions.PatternProcessFunction;
import org.apache.flink.cep.pattern.Pattern;
import org.apache.flink.cep.pattern.conditions.SimpleCondition;
import org.apache.flink.connector.kafka.sink.KafkaRecordSerializationSchema;
import org.apache.flink.connector.kafka.sink.KafkaSink;
import org.apache.flink.connector.kafka.source.KafkaSource;
import org.apache.flink.connector.kafka.source.enumerator.initializer.OffsetsInitializer;
import org.apache.flink.streaming.api.datastream.DataStream;
import org.apache.flink.streaming.api.environment.StreamExecutionEnvironment;
import org.apache.flink.streaming.api.windowing.time.Time;
import org.apache.flink.util.Collector;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;

import java.time.Duration;
import java.util.List;
import java.util.Map;

/**
 * 实时反欺诈检测器 Flink1.17 可编译版本
 */
public class FraudDetector {
    public static void main(String[] args) throws Exception {
        StreamExecutionEnvironment env = StreamExecutionEnvironment.getExecutionEnvironment();
        env.setParallelism(1);

        String kafkaBrokers = "172.24.241.66:9092";
        String inputTopic = "apply_events";
        String outputTopic = "fraud_alert";
        String consumerGroup = "flink-fraud-detector";

        KafkaSource<String> source = KafkaSource.<String>builder()
                .setBootstrapServers(kafkaBrokers)
                .setTopics(inputTopic)
                .setGroupId(consumerGroup)
                .setStartingOffsets(OffsetsInitializer.earliest())
                .setValueOnlyDeserializer(new SimpleStringSchema())
                .build();

        DataStream<String> rawStream = env.fromSource(source, WatermarkStrategy.noWatermarks(), "Kafka-Apply-Source");

        // ========== 单独定义水印策略，解决泛型编译报错 ==========
        WatermarkStrategy<ApplyEvent> watermarkStrategy = WatermarkStrategy
                .<ApplyEvent>forBoundedOutOfOrderness(Duration.ofSeconds(5))
                .withTimestampAssigner(new TimestampAssignerSupplier<ApplyEvent>() {
                    @Override
                    public TimestampAssigner<ApplyEvent> createTimestampAssigner(Context context) {
                        return new TimestampAssigner<ApplyEvent>() {
                            @Override
                            public long extractTimestamp(ApplyEvent element, long recordTimestamp) {
                                return element.getEventTime();
                            }
                        };
                    }
                });

        DataStream<ApplyEvent> eventStream = rawStream
                .map(json -> {
                    try {
                        ObjectMapper mapper = new ObjectMapper();
                        JsonNode node = mapper.readTree(json);
                        long eventTime = System.currentTimeMillis();
                        if (node.has("apply_time")) {
                            eventTime = node.get("apply_time").asLong();
                        }
                        ApplyEvent event = new ApplyEvent(
                                node.get("apply_id").asText(),
                                node.get("user_id").asText(),
                                node.get("device_id").asText(),
                                node.get("ip_address").asText(),
                                eventTime
                        );
                        System.out.println("Parsed event: " + event);
                        return event;
                    } catch (Exception e) {
                        System.err.println("JSON parse fail: " + json + " err:" + e.getMessage());
                        return null;
                    }
                })
                .filter(event -> event != null)
                .assignTimestampsAndWatermarks(watermarkStrategy)
                .name("Parse-JSON-With-Watermark");

        // CEP规则：窗口内>=3次触发告警
        Pattern<ApplyEvent, ApplyEvent> fraudPattern = Pattern.<ApplyEvent>begin("first")
                .where(new SimpleCondition<ApplyEvent>() {
                    @Override
                    public boolean filter(ApplyEvent event) {
                        return event != null;
                    }
                })
                .timesOrMore(3)
                .within(Time.seconds(30)); // 测试30秒，上线改为Time.hours(1)

        PatternStream<ApplyEvent> devicePatternStream = CEP.pattern(
                eventStream.keyBy(ApplyEvent::getDeviceId),
                fraudPattern
        );
        PatternStream<ApplyEvent> ipPatternStream = CEP.pattern(
                eventStream.keyBy(ApplyEvent::getIpAddress),
                fraudPattern
        );

        DataStream<String> deviceAlerts = devicePatternStream.process(new FraudAlertProcessor("device_id"));
        DataStream<String> ipAlerts = ipPatternStream.process(new FraudAlertProcessor("ip_address"));
        DataStream<String> allAlerts = deviceAlerts.union(ipAlerts);

        KafkaSink<String> sink = KafkaSink.<String>builder()
                .setBootstrapServers(kafkaBrokers)
                .setRecordSerializer(
                        KafkaRecordSerializationSchema.builder()
                                .setTopic(outputTopic)
                                .setValueSerializationSchema(new SimpleStringSchema())
                                .build()
                )
                .build();
        allAlerts.sinkTo(sink).name("Kafka-Alert-Sink");
        allAlerts.print("🚨 FRAUD ALERT");

        env.execute("Fraud Detector - CEP EventTime");
    }

    public static class ApplyEvent {
        private String applyId;
        private String userId;
        private String deviceId;
        private String ipAddress;
        private long eventTime;

        public ApplyEvent() {}

        public ApplyEvent(String applyId, String userId, String deviceId, String ipAddress, long eventTime) {
            this.applyId = applyId;
            this.userId = userId;
            this.deviceId = deviceId;
            this.ipAddress = ipAddress;
            this.eventTime = eventTime;
        }

        public String getApplyId() { return applyId; }
        public String getUserId() { return userId; }
        public String getDeviceId() { return deviceId; }
        public String getIpAddress() { return ipAddress; }
        public long getEventTime() { return eventTime; }

        @Override
        public String toString() {
            return String.format("ApplyEvent[applyId=%s, userId=%s, deviceId=%s, ip=%s, time=%d]",
                    applyId, userId, deviceId, ipAddress, eventTime);
        }
    }

    public static class FraudAlertProcessor extends PatternProcessFunction<ApplyEvent, String> {
        private final String matchType;

        public FraudAlertProcessor(String matchType) {
            this.matchType = matchType;
        }

        @Override
        public void processMatch(Map<String, List<ApplyEvent>> match, Context ctx, Collector<String> out) {
            List<ApplyEvent> events = match.get("first");
            if (events == null || events.size() < 3) {
                return;
            }
            System.out.println("===== MATCH TRIGGERED | type:" + matchType + " count:" + events.size() + " =====");

            StringBuilder sb = new StringBuilder();
            sb.append("{");
            sb.append("\"alert_type\":\"fraud_suspicion\",");
            sb.append("\"match_type\":\"").append(matchType).append("\",");
            sb.append("\"event_count\":").append(events.size()).append(",");
            sb.append("\"time_window\":\"30s_test\",");
            sb.append("\"rule\":\"同一").append(matchType).append("短时间申请超过3次\",");

            if ("device_id".equals(matchType)) {
                sb.append("\"device_id\":\"").append(events.get(0).getDeviceId()).append("\"");
            } else {
                sb.append("\"ip_address\":\"").append(events.get(0).getIpAddress()).append("\"");
            }

            sb.append(",\"involved_applies\":[");
            for (int i = 0; i < events.size(); i++) {
                if (i > 0) sb.append(",");
                sb.append("\"").append(events.get(i).getApplyId()).append("\"");
            }
            sb.append("],");

            sb.append("\"involved_users\":[");
            for (int i = 0; i < events.size(); i++) {
                if (i > 0) sb.append(",");
                sb.append("\"").append(events.get(i).getUserId()).append("\"");
            }
            sb.append("],");

            sb.append("\"timestamp\":").append(System.currentTimeMillis());
            sb.append("}");

            String alertJson = sb.toString();
            out.collect(alertJson);
            System.out.println("Alert JSON: " + alertJson);
        }
    }
}