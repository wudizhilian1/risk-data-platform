# Doris 数据导入记录

## 1. 数据源
- Hive ADS 层：`ads_risk_daily`（风控日报）、`ads_channel_compare`（渠道对比）
- 导出格式：CSV（逗号分隔）

## 2. 导入方式
- Stream Load：直接通过 HTTP 协议推送 CSV 至 BE 节点
- 优点：无需中间存储，效率高，支持同步校验

## 3. 导入结果
| 表名 | Hive 源行数 | Doris 导入行数 | 状态 |
|------|:----------:|:------------:|:----:|
| ads_risk_daily | 300+ | 300+ | ✅ |
| ads_channel_compare | 1200+ | 1200+ | ✅ |

## 4. 验证 SQL
- 行数校验：`SELECT count(*) FROM ads_risk_daily;`
- 数据抽查：`SELECT * FROM ads_risk_daily ORDER BY dt DESC LIMIT 10;`

## 5. 注意事项
- CSV 导出去掉了 Hive 表头，导入时需指定列顺序与 Doris 表一致
- Stream Load 每次需要生成唯一 label，避免重复导入