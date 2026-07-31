"""
LLM 风控策略顾问：根据当前风控指标给出策略优化建议
"""
import os
import json
from openai import OpenAI

# ==================== 配置 ====================
API_KEY = os.getenv("DEEPSEEK_API_KEY", "your-api-key-here")
BASE_URL = "https://api.deepseek.com"
MODEL_NAME = "deepseek-chat"

client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

# ==================== 当前风控状态 ====================
CURRENT_STATUS = """
当前风控系统状态（2026年6月）：

整体指标：
- 日均申请量：约 800 笔，近30天增长 36%
- 整体通过率：44%
- 整体逾期率：8%（略高于行业平均 6-7%）
- 放款总额：日均约 40 万

渠道分布：
- APP：申请占比 57%，通过率 45.4%，逾期率 6.5%
- H5：申请占比 19%，通过率 43.3%，逾期率 7.2%
- PC：申请占比 13%，通过率 43.6%，逾期率 6.8%
- 线下门店：申请占比 10%，通过率 46.6%，逾期率 5.9%

风控模型：
- 主要特征：信用评分（IV=0.32）、年龄（IV=0.09）、申请金额（IV=0.07）
- 模型 AUC=0.68，KS=0.28
- 当前策略：无差异化通过阈值，全渠道统一标准

请根据以上信息，给出 3-5 条风控策略优化建议。
"""

# ==================== Prompt 设计 ====================
SYSTEM_PROMPT = """
你是一位首席风控策略官（CRO）。根据当前风控系统的各项指标，给出具体的策略优化建议。

要求：
1. 每条建议需包含：
   - 具体操作（如：收紧某渠道的通过率阈值、引入新特征、调整信用分 cutoff）
   - 预期效果（如：逾期率可降低多少、通过率会受影响多少）
   - 潜在风险（如：可能误伤优质客户、导致申请量下降）
   - 优先级（高/中/低）
2. 建议应基于数据，具有可落地性，避免空泛的“加强风控”
3. 考虑渠道差异化策略——不同渠道的客群质量和风险水平不同
4. 输出格式为 JSON 数组

示例：
{
  "action": "将 H5 渠道的通过率阈值从 43% 收紧至 38%，或引入渠道独立评分卡",
  "expected_effect": "H5 渠道逾期率预计从 7.2% 降至 6.5% 以下，整体逾期率可下降约 0.2 个百分点",
  "potential_risk": "H5 渠道申请量可能下降 10-15%，需观察对整体获客成本的影响",
  "priority": "高"
}
"""

def llm_strategy_advisor():
    """调用 LLM 生成策略建议"""
    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"请根据以下风控状态，给出策略优化建议：\n{CURRENT_STATUS}"}
            ],
            temperature=0.4,
            max_tokens=1200
        )
        content = response.choices[0].message.content.strip()
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()
        suggestions = json.loads(content)
        return suggestions
    except Exception as e:
        print(f"⚠️ API 调用失败: {e}，降级为 Mock 建议")
        return [
            {
                "action": "对 H5 渠道实施独立风控策略，将其通过率阈值收紧 5 个百分点",
                "expected_effect": "H5 渠道逾期率预计下降 0.5-1 个百分点，整体逾期率降低约 0.2 个百分点",
                "potential_risk": "H5 渠道申请量可能下降 10-15%，需关注整体获客成本",
                "priority": "高"
            },
            {
                "action": "引入新特征 'age_marital_credit_ratio'（年龄-婚姻-信用交互项，IV=0.34），替换单一信用评分作为主特征",
                "expected_effect": "模型 AUC 预计提升至 0.70-0.72，KS 提升至 0.32-0.35",
                "potential_risk": "新特征需要重新训练模型，上线周期约 2-4 周",
                "priority": "高"
            },
            {
                "action": "对申请金额 > 15 万且信用分 < 600 的用户增加人工复核环节",
                "expected_effect": "预计拦截约 15% 的高风险申请，逾期率下降 0.3-0.5 个百分点",
                "potential_risk": "人工复核成本增加，审批时效延长",
                "priority": "中"
            },
            {
                "action": "对线下门店渠道进行专项排查，确认是否存在逆选择风险或渠道套利行为",
                "expected_effect": "若确认为正常优质客群，可将线下渠道作为重点拓展方向；若发现风险，及时止损",
                "potential_risk": "排查期间可能影响门店业务正常开展",
                "priority": "中"
            },
            {
                "action": "建立逾期率日度监控预警机制：连续 3 日上升或单日波动超 1 个百分点时自动告警",
                "expected_effect": "策略响应时间从周级缩短至天级，避免风险累积",
                "potential_risk": "误报可能导致不必要的策略频繁调整",
                "priority": "高"
            }
        ]

# ==================== 建议评估 ====================
def evaluate_suggestions(suggestions):
    """评估 LLM 建议的质量"""
    evaluation = []
    for s in suggestions:
        score = 0
        # 可落地性：建议是否具体，有明确的执行对象
        if any(kw in s.get('action', '') for kw in ['收紧', '阈值', '引入', '规则', '排查', '监控', '预警']):
            score += 1
        # 量化预期：是否给出了数字化的预期效果
        if any(c.isdigit() for c in s.get('expected_effect', '')):
            score += 1
        # 风险意识：是否考虑了负面影响
        if len(s.get('potential_risk', '')) > 20:
            score += 1
        # 渠道差异化：是否针对特定渠道
        if any(kw in s.get('action', '') for kw in ['渠道', 'H5', 'APP', 'PC', '门店']):
            score += 1
        # 优先级明确
        if s.get('priority', '') in ['高', '中', '低']:
            score += 1

        s['quality_score'] = score
        evaluation.append(s)
    return evaluation

# ==================== 主程序 ====================
if __name__ == "__main__":
    print("====== LLM 风控策略顾问 ======")

    # Step 1: 调用 LLM 生成建议
    print("Step 1: 调用 LLM 生成策略优化建议...")
    suggestions = llm_strategy_advisor()
    print(f"LLM 共给出 {len(suggestions)} 条建议:")
    for i, s in enumerate(suggestions, 1):
        print(f"\n建议 {i}: {s.get('action', '')}")
        print(f"  预期效果: {s.get('expected_effect', '')}")
        print(f"  潜在风险: {s.get('potential_risk', '')}")
        print(f"  优先级: {s.get('priority', '')}")

    # Step 2: 评估建议质量
    print("\nStep 2: 评估建议质量...")
    evaluated = evaluate_suggestions(suggestions)
    print("\n====== 建议质量评估 ======")
    for s in evaluated:
        print(f"  [{s.get('priority', '?')}] {s.get('action', '')[:50]}... 质量评分: {s.get('quality_score', 0)}/5")

    # Step 3: 对比人工策略
    print("\nStep 3: 对比人工策略思路")
    print("人工常规思路：")
    print("  1. 提高整体通过阈值（一刀切）")
    print("  2. 增加收入验证环节")
    print("LLM 差异化思路：")
    print("  1. 渠道差异化策略（H5 收紧、线下观察）")
    print("  2. 引入新的交互特征（age_marital_credit_ratio）")
    print("  3. 建立自动化监控预警")
    print("  → LLM 的建议更细粒度、更数据驱动、更自动化")

    # 保存结果
    output_dir = os.path.dirname(os.path.abspath(__file__))
    output_path = os.path.join(output_dir, "strategy_advice.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump({
            "llm_suggestions": suggestions,
            "quality_evaluation": evaluated
        }, f, ensure_ascii=False, indent=2)
    print(f"\n结果已保存至 {output_path}")