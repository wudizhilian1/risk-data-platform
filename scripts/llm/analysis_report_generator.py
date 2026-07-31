"""
LLM 数据分析报告生成器：根据风控指标摘要自动生成专业分析报告
"""
import os
import json
from openai import OpenAI
import mysql.connector

# ==================== 配置 ====================
API_KEY = os.getenv("DEEPSEEK_API_KEY", "your-api-key-here")
BASE_URL = "https://api.deepseek.com"
MODEL_NAME = "deepseek-chat"

client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

# Doris 连接配置（也可以从 Hive 获取，这里用 Doris 做实时查询）
DORIS_CONFIG = {
    "host": "127.0.0.1",
    "port": 9030,
    "user": "root",
    "password": "",
    "database": "risk_db"
}


# ==================== 数据提取 ====================
def fetch_risk_summary():
    """从 Doris 提取风控核心指标并整理成文本摘要"""
    try:
        conn = mysql.connector.connect(**DORIS_CONFIG)
        cursor = conn.cursor()

        # 查询1：最近30天通过率趋势
        cursor.execute("""
            SELECT dt, total_applies, approved, pass_rate, overdue_rate 
            FROM ads_risk_daily 
            ORDER BY dt DESC LIMIT 30
        """)
        rows = cursor.fetchall()
        trend_text = "最近30天通过率与逾期率趋势：\n"
        for row in rows[:10]:  # 只取前10行展示
            trend_text += f"  {row[0]} | 申请量: {row[1]} | 通过率: {row[3]:.2%} | 逾期率: {row[4]:.2%}\n"

        # 查询2：最新一天的渠道对比
        cursor.execute("""
            SELECT channel, total_applies, approved, pass_rate, apply_share 
            FROM ads_channel_compare 
            WHERE apply_date = (SELECT MAX(apply_date) FROM ads_channel_compare)
            ORDER BY total_applies DESC
        """)
        channel_rows = cursor.fetchall()
        channel_text = "最新一天各渠道表现：\n"
        for row in channel_rows:
            channel_text += f"  {row[0]} | 申请量: {row[1]} | 通过率: {row[3]:.2%} | 占比: {row[4]:.2%}\n"

        # 查询3：整体平均逾期率
        cursor.execute("SELECT AVG(overdue_rate) FROM ads_risk_daily")
        avg_overdue = cursor.fetchone()[0]

        conn.close()

        summary = f"""
以下是某金融风控平台最近30天的核心指标摘要：

{trend_text}

{channel_text}

整体平均逾期率：{avg_overdue:.2%}

请根据以上数据，生成一份专业的风控数据分析报告。
"""
        return summary
    except Exception as e:
        print(f"⚠️ 从 Doris 提取数据失败: {e}，使用预设数据摘要")
        # 使用预设数据摘要（避免因连接问题中断）
        return """
最近30天风控核心指标：
- 日均申请量：约800笔，整体呈上升趋势
- 通过率：38.5%-49%之间波动，6月7日达到38.5%
- 逾期率：5.3%-6.8%之间，整体稳定
- 渠道分布：APP占比57%，H5占19%，PC占13%，线下门店占10%
- 线下门店通过率最高（46.59%），H5最低（43.27%）
- 整体平均逾期率约为6%

请根据以上数据，生成一份专业的风控数据分析报告。
"""


# ==================== Prompt 设计 ====================
SYSTEM_PROMPT = """
你是一位资深金融风控数据分析师。根据提供的风控指标摘要，生成一份结构化的数据分析报告。

报告需包含以下部分：
1. **核心指标概览**：对申请量、通过率、逾期率等关键指标进行总结
2. **趋势分析**：分析近30天的指标变化趋势，识别上升或下降的信号
3. **渠道表现**：评估不同渠道的申请质量和风险水平
4. **异常识别**：指出任何值得关注的异常数据点或潜在风险
5. **业务建议**：基于分析结论，给出3条具体的风控策略优化建议

要求：
- 语言专业、简洁，适合直接呈现给业务部门
- 使用具体数字支撑观点
- 建议需具备可操作性
- 控制在500-800字
"""


def generate_analysis_report():
    """调用 LLM 生成分析报告"""
    data_summary = fetch_risk_summary()
    print("数据摘要：")
    print(data_summary)
    print("=" * 60)

    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"请根据以下数据摘要，生成风控分析报告：\n{data_summary}"}
            ],
            temperature=0.4,  # 平衡专业性和灵活性
            max_tokens=1500
        )
        report = response.choices[0].message.content.strip()
        return report
    except Exception as e:
        print(f"⚠️ API 调用失败: {e}，降级为 Mock 报告")
        return generate_mock_report(data_summary)


def generate_mock_report(data_summary: str) -> str:
    """Mock 报告模板，用于 API 不可用时的降级"""
    return """
## 风控数据分析报告（Mock 模式）

### 1. 核心指标概览
- 近30天日均申请量约800笔，整体呈上升趋势
- 通过率稳定在38.5%-49%区间，处于合理水平
- 逾期率平均6%左右，控制在可接受范围

### 2. 趋势分析
- 申请量从5月底的450笔攀升至6月底近880笔，增长约95%
- 通过率同步上升，说明风控策略在放量过程中保持相对稳定
- 逾期率未出现明显恶化，表明新增客户的资产质量可控

### 3. 渠道表现
- APP渠道贡献57%的申请量，是绝对主力
- 线下门店通过率最高(46.59%)，但申请量最低，可考虑加大线下推广力度
- H5渠道通过率最低(43.27%)，需关注该渠道的客群质量

### 4. 异常识别
- 未发现明显的异常波动
- 建议持续监控逾期率的环比变化，设置8%的预警阈值

### 5. 业务建议
- 针对H5渠道，建议增加二次验证或收紧通过阈值
- 线下门店通过率高且风险可控，可适当增加资源倾斜
- 继续监控整体逾期率，当超过8%时启动策略复盘
"""


# ==================== 主程序 ====================
if __name__ == "__main__":
    print("生成风控数据分析报告...")
    report = generate_analysis_report()
    print("\n====== LLM 生成的分析报告 ======")
    print(report)

    # 保存结果
    output_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "analysis_report.md")
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(report)
    print(f"\n报告已保存至 {output_path}")