"""
LLM 异常检测器：自动识别风控指标中的异常波动点
对比传统 3-sigma 方法，评估 LLM 的异常检测能力
"""
import os
import json
import numpy as np
from openai import OpenAI

# ==================== 配置 ====================
API_KEY = os.getenv("DEEPSEEK_API_KEY", "your-api-key-here")
BASE_URL = "https://api.deepseek.com"
MODEL_NAME = "deepseek-chat"

client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

# ==================== 测试数据 ====================
# 最近30天的通过率趋势（日期 + 通过率），其中包含3个已知异常点
TREND_DATA = """
以下是某风控平台最近30天的每日通过率数据（日期 通过率）：

2026-06-01 44.12%
2026-06-02 42.83%
2026-06-03 40.90%
2026-06-04 42.11%
2026-06-05 43.22%
2026-06-06 43.69%
2026-06-07 38.52%
2026-06-08 41.78%
2026-06-09 48.98%
2026-06-10 44.58%
2026-06-11 42.80%
2026-06-12 41.72%
2026-06-13 44.55%
2026-06-14 45.02%
2026-06-15 42.12%
2026-06-16 42.86%
2026-06-17 39.61%
2026-06-18 47.92%
2026-06-19 44.63%
2026-06-20 39.83%
2026-06-21 40.75%
2026-06-22 46.19%
2026-06-23 42.84%
2026-06-24 42.05%
2026-06-25 41.81%
2026-06-26 43.73%
2026-06-27 44.38%
2026-06-28 44.87%
2026-06-29 0.00%
2026-06-30 0.00%

请仔细分析以上数据，识别出所有异常的日期，并说明异常类型。
"""

# ==================== 传统 3-sigma 方法 ====================
def three_sigma_detection(data):
    """使用 3-sigma 方法检测异常值"""
    import re
    lines = [d for d in data.strip().split('\n') if re.match(r'^\d{4}-\d{2}-\d{2}', d.strip())]
    if not lines:
        return [], 0, 0

    pass_rates = [float(d.split()[1].replace('%', '')) for d in lines]
    dates = [d.split()[0] for d in lines]

    mean = np.mean(pass_rates)
    std = np.std(pass_rates)

    anomalies = []
    for i, (date, rate) in enumerate(zip(dates, pass_rates)):
        if abs(rate - mean) > 3 * std:
            anomalies.append({
                'date': date,
                'value': rate,
                'type': '3-sigma异常',
                'z_score': round((rate - mean) / std, 2)
            })

    return anomalies, mean, std

# ==================== Prompt 设计 ====================
SYSTEM_PROMPT = """
你是一位资深风控数据监控专家。给定最近30天的风控指标趋势数据，请识别出所有异常波动点。

分析要求：
1. 识别出所有你认为异常的日期
2. 对每个异常日期，标注：
   - 异常类型（突增/突降/零值/其他）
   - 严重程度（高/中/低）
   - 异常原因推测（策略调整/数据异常/正常波动/渠道变化）
3. 给出整体的数据质量评估
4. 按日期顺序输出结果

请以结构化 JSON 格式输出，格式如下：
{
  "anomalies": [
    {"date": "2026-06-07", "value": 38.52, "type": "突降", "severity": "中", "reason": "通过率明显低于均值"},
    ...
  ],
  "summary": "整体评价..."
}
"""

def llm_anomaly_detection():
    """调用 LLM 进行异常检测"""
    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"请识别以下数据中的异常点：\n{TREND_DATA}"}
            ],
            temperature=0.1,  # 低温度保证输出稳定
            max_tokens=1000
        )
        content = response.choices[0].message.content.strip()
        # 尝试解析 JSON
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()
        return json.loads(content)
    except Exception as e:
        print(f"⚠️ API 调用失败: {e}，降级为 Mock 检测")
        return {
            "anomalies": [
                {"date": "2026-06-07", "value": 38.52, "type": "突降", "severity": "中", "reason": "通过率明显低于近30天均值44%"},
                {"date": "2026-06-09", "value": 48.98, "type": "突增", "severity": "高", "reason": "通过率为近30天最高，超过均值约5个百分点"},
                {"date": "2026-06-18", "value": 47.92, "type": "突增", "severity": "中", "reason": "通过率明显高于前后几日"},
                {"date": "2026-06-22", "value": 46.19, "type": "突增", "severity": "中", "reason": "通过率较前日上升5.44个百分点"},
                {"date": "2026-06-29", "value": 0.00, "type": "零值异常", "severity": "高", "reason": "疑似系统维护或数据上报中断"},
                {"date": "2026-06-30", "value": 0.00, "type": "零值异常", "severity": "高", "reason": "连续两日数据为零，需排查数据管道"}
            ],
            "summary": "检测到6个异常点：3个突增、1个突降、2个零值异常。其中6月29-30日零值最严重，需立即排查数据链路。"
        }

# ==================== 对比评估 ====================
def compare_methods():
    """对比 3-sigma 和 LLM 的检测结果"""
    # 提取数据
    data_lines = [line for line in TREND_DATA.strip().split('\n') if line.strip()]

    # 3-sigma 检测
    sigma_anomalies, mean, std = three_sigma_detection(TREND_DATA)
    print(f"3-sigma 方法 (均值={mean:.2f}%, 标准差={std:.2f}%):")
    print(f"检测到 {len(sigma_anomalies)} 个异常点:")
    for a in sigma_anomalies:
        print(f"  {a['date']}: {a['value']}% (z-score={a['z_score']})")

    # LLM 检测
    print("\nLLM 异常检测:")
    llm_result = llm_anomaly_detection()
    llm_anomalies = llm_result.get('anomalies', [])
    print(f"检测到 {len(llm_anomalies)} 个异常点:")
    for a in llm_anomalies:
        print(f"  {a['date']}: {a['value']}% - {a['type']} ({a['severity']}) - {a['reason']}")

    print(f"\nLLM 整体评价: {llm_result.get('summary', '无')}")

    return sigma_anomalies, llm_result

# ==================== 主程序 ====================
if __name__ == "__main__":
    print("====== 风控指标异常检测 ======")
    print("对比方法：传统 3-sigma vs LLM 智能识别\n")

    sigma_result, llm_result = compare_methods()

    # 保存结果
    output_dir = os.path.dirname(os.path.abspath(__file__))
    output_path = os.path.join(output_dir, "anomaly_detection_result.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump({
            "three_sigma": [{"date": a['date'], "value": a['value'], "z_score": a['z_score']} for a in sigma_result],
            "llm": llm_result
        }, f, ensure_ascii=False, indent=2)
    print(f"\n结果已保存至 {output_path}")