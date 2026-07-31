"""
Agent 能力评估脚本：测试 5 个风控场景，记录响应质量和性能指标
"""
import os
import json
import time
from data_analyst_agent import agent_chat, ConversationHistory

# ==================== 测试场景 ====================
TEST_SCENARIOS = [
    {
        "id": "S1",
        "question": "最近一周的通过率怎么样？",
        "expected_sql_pattern": "ads_risk_daily",  # SQL 中应包含的表
        "expected_analysis_keywords": ["通过率", "趋势", "最高", "最低"],
        "category": "日报查询"
    },
    {
        "id": "S2",
        "question": "最近30天逾期率有没有上升的趋势？",
        "expected_sql_pattern": "ads_risk_daily",
        "expected_analysis_keywords": ["逾期率", "趋势", "上升", "波动"],
        "category": "趋势分析"
    },
    {
        "id": "S3",
        "question": "哪个渠道的通过率最高？渠道占比是怎么分布的？",
        "expected_sql_pattern": "ads_channel_compare",
        "expected_analysis_keywords": ["渠道", "通过率", "占比", "APP", "H5"],
        "category": "渠道对比"
    },
    {
        "id": "S4",
        "question": "6月22日通过率突然飙升到46.19%，帮我分析一下可能的原因",
        "expected_sql_pattern": "ads_risk_daily",
        "expected_analysis_keywords": ["原因", "策略", "渠道", "数据"],
        "category": "归因分析"
    },
    {
        "id": "S5",
        "question": "当前逾期率8%，通过率44%，有没有什么策略优化建议？",
        "expected_sql_pattern": "",  # 不强制查询数据库
        "expected_analysis_keywords": ["策略", "建议", "渠道", "阈值", "收紧"],
        "category": "策略建议"
    }
]

# ==================== 评估函数 ====================
def evaluate_scenario(scenario, history):
    """测试单个场景并返回评估指标"""
    print(f"\n{'='*60}")
    print(f"测试场景 {scenario['id']}: {scenario['category']}")
    print(f"问题: {scenario['question']}")
    print(f"{'='*60}")

    start_time = time.time()
    try:
        analysis = agent_chat(scenario['question'], history)
        elapsed = time.time() - start_time

        if analysis is None:
            return {
                "scenario_id": scenario['id'],
                "success": False,
                "error": "Agent 返回空结果",
                "elapsed_seconds": round(elapsed, 2),
                "sql_accuracy": 0,
                "analysis_quality_score": 0,
                "analysis_keywords_matched": []
            }

        # 检查 SQL 是否包含预期表名（从日志中截取）
        # 由于 agent_chat 内部打印了 SQL，我们无法直接从返回值获取，这里用耗时和是否成功作为指标
        # 分析内容关键词匹配
        matched_keywords = [kw for kw in scenario["expected_analysis_keywords"] if kw in analysis]
        keyword_score = len(matched_keywords) / len(scenario["expected_analysis_keywords"])

        return {
            "scenario_id": scenario['id'],
            "success": True,
            "elapsed_seconds": round(elapsed, 2),
            "analysis_quality_score": round(keyword_score, 2),
            "analysis_keywords_matched": matched_keywords,
            "analysis_preview": analysis[:200]
        }
    except Exception as e:
        elapsed = time.time() - start_time
        return {
            "scenario_id": scenario['id'],
            "success": False,
            "error": str(e),
            "elapsed_seconds": round(elapsed, 2),
            "analysis_quality_score": 0,
            "analysis_keywords_matched": []
        }

# ==================== 主程序 ====================
if __name__ == "__main__":
    print("====== Agent 能力评估测试 ======")
    history = ConversationHistory()

    results = []
    for scenario in TEST_SCENARIOS:
        result = evaluate_scenario(scenario, history)
        results.append(result)

    # 汇总评估
    print("\n\n====== 评估汇总 ======")
    total = len(results)
    success = sum(1 for r in results if r['success'])
    avg_time = sum(r['elapsed_seconds'] for r in results) / total
    avg_quality = sum(r['analysis_quality_score'] for r in results) / total

    print(f"测试总数: {total}")
    print(f"成功: {success}/{total}")
    print(f"平均响应时间: {avg_time:.2f} 秒")
    print(f"平均分析质量得分: {avg_quality:.2%}")

    print("\n详细结果:")
    for r in results:
        status = "✅" if r['success'] else "❌"
        print(f"  {status} {r['scenario_id']}: 耗时 {r['elapsed_seconds']}s, 质量 {r['analysis_quality_score']:.0%}")

    # 保存结果
    output_dir = os.path.dirname(os.path.abspath(__file__))
    output_path = os.path.join(output_dir, "agent_evaluation_results.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump({
            "summary": {
                "total": total,
                "success": success,
                "avg_elapsed_seconds": round(avg_time, 2),
                "avg_quality_score": round(avg_quality, 2)
            },
            "details": results
        }, f, ensure_ascii=False, indent=2)
    print(f"\n评估结果已保存至 {output_path}")