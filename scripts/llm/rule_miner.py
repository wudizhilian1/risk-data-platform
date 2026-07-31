"""
LLM 规则挖掘器：自动生成可解释的风控规则并验证
"""
import os
import json
import pandas as pd
import numpy as np
from openai import OpenAI
from sklearn.metrics import precision_score, recall_score, f1_score

# ==================== 配置 ====================
API_KEY = os.getenv("DEEPSEEK_API_KEY", "your-api-key-here")
BASE_URL = "https://api.deepseek.com"
MODEL_NAME = "deepseek-chat"

client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

# ==================== 高风险用户特征统计 ====================
HIGH_RISK_PROFILE = """
高风险用户特征统计（逾期 > 3 次，样本量约 5000 人）：

1. 信用分：平均 580 分（正常用户 630 分），低于 500 分的占比 35%
2. 年龄：平均 35 岁（正常用户 44 岁），25 岁以下占比 28%
3. 学历：高中及以下 40%、大专 35%、本科 20%、硕士 5%
4. 收入等级：L1 30%、L2 40%、L3 20%、L4 8%、L5 2%
5. 职业：蓝领 45%、白领 30%、自由职业 15%、公务员 5%、其他 5%
6. 婚姻状态：未婚 50%、已婚 35%、离异 15%
7. 平均申请金额：120,000（正常用户 95,000）

请根据以上特征分布，生成 3-5 条可解释的风控规则，用于识别高风险申请。
"""

# ==================== Prompt 设计 ====================
SYSTEM_PROMPT = """
你是一位资深风控策略专家。根据给定的高风险用户特征统计，生成可解释的风控规则。

要求：
1. 每条规则应包含 1-3 个条件，条件用 AND 连接
2. 规则应有高召回率（能识别大部分高风险用户）和高准确率（误判少）
3. 规则必须具有可解释性，符合金融风控的业务逻辑
4. 输出格式为 JSON 数组，每个元素包含：
   - rule_id: 规则编号
   - description: 规则的中文描述
   - condition: SQL 风格的 WHERE 条件
   - expected_recall: 预期召回率（基于统计估算）
   - business_logic: 业务逻辑解释

示例：
{
  "rule_id": "R1",
  "description": "信用分 < 500 且年龄 < 25 岁",
  "condition": "credit_score < 500 AND age < 25",
  "expected_recall": "约 20%",
  "business_logic": "年轻且信用低的人群还款能力和意愿都较弱"
}
"""


def llm_rule_mining():
    """调用 LLM 生成风控规则"""
    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"请根据以下高风险用户特征，生成风控规则：\n{HIGH_RISK_PROFILE}"}
            ],
            temperature=0.3,
            max_tokens=800
        )
        content = response.choices[0].message.content.strip()
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()
        rules = json.loads(content)
        return rules
    except Exception as e:
        print(f"⚠️ API 调用失败: {e}，降级为 Mock 规则")
        return [
            {
                "rule_id": "R1",
                "description": "信用分 < 500 且年龄 < 25",
                "condition": "credit_score < 500 AND age < 25",
                "expected_recall": "约 20%",
                "business_logic": "年轻且信用低的人群还款能力和意愿都较弱"
            },
            {
                "rule_id": "R2",
                "description": "蓝领职业且收入等级 L1 或 L2",
                "condition": "occupation = '蓝领' AND income_level IN ('L1', 'L2')",
                "expected_recall": "约 30%",
                "business_logic": "低收入蓝领群体收入不稳定，还款压力大"
            },
            {
                "rule_id": "R3",
                "description": "未婚且学历高中及以下",
                "condition": "marital_status = '未婚' AND education = '高中及以下'",
                "expected_recall": "约 25%",
                "business_logic": "未婚且低学历人群经济基础较弱"
            },
            {
                "rule_id": "R4",
                "description": "申请金额 > 150,000 且信用分 < 600",
                "condition": "apply_amount > 150000 AND credit_score < 600",
                "expected_recall": "约 15%",
                "business_logic": "高额贷款配合低信用分，风险叠加"
            },
            {
                "rule_id": "R5",
                "description": "自由职业且收入等级 L1-L3",
                "condition": "occupation = '自由职业' AND income_level IN ('L1', 'L2', 'L3')",
                "expected_recall": "约 10%",
                "business_logic": "自由职业者收入不稳定，需重点关注"
            }
        ]


# ==================== 规则验证 ====================
def validate_rules(rules, df):
    """在测试数据上验证规则的准确率和召回率"""
    results = []
    y_true = df['target'].values

    for rule in rules:
        condition = rule['condition']
        try:
            # 将 SQL 风格条件转为 pandas 筛选
            # 这里做简单的映射，实际项目中可扩展
            mask = eval(f"df['credit_score'] < 500") if "credit_score" in condition else pd.Series([True] * len(df))

            # 更健壮的实现：逐条件解析
            conditions = condition.split(' AND ')
            mask = pd.Series([True] * len(df))
            for cond in conditions:
                cond = cond.strip()
                if 'credit_score < 500' in cond:
                    mask &= (df['credit_score'] < 500)
                elif 'age < 25' in cond:
                    mask &= (df['age'] < 25)
                elif "occupation == '蓝领'" in cond or "occupation = '蓝领'" in cond:
                    mask &= (df['occupation'] == '蓝领')
                elif "occupation == '自由职业'" in cond or "occupation = '自由职业'" in cond:
                    mask &= (df['occupation'] == '自由职业')
                elif "income_level IN ('L1', 'L2')" in cond:
                    mask &= (df['income_level'].isin(['L1', 'L2']))
                elif "income_level IN ('L1', 'L2', 'L3')" in cond:
                    mask &= (df['income_level'].isin(['L1', 'L2', 'L3']))
                elif "marital_status = '未婚'" in cond:
                    mask &= (df['marital_status'] == '未婚')
                elif "education = '高中及以下'" in cond:
                    mask &= (df['education'] == '高中及以下')
                elif 'apply_amount > 150000' in cond:
                    mask &= (df['apply_amount'] > 150000)
                elif 'credit_score < 600' in cond:
                    mask &= (df['credit_score'] < 600)

            y_pred = mask.astype(int)
            precision = precision_score(y_true, y_pred, zero_division=0)
            recall = recall_score(y_true, y_pred, zero_division=0)
            f1 = f1_score(y_true, y_pred, zero_division=0)
            hit_count = mask.sum()

            results.append({
                "rule_id": rule['rule_id'],
                "description": rule['description'],
                "hit_count": int(hit_count),
                "precision": round(float(precision), 4),
                "recall": round(float(recall), 4),
                "f1": round(float(f1), 4),
                "business_logic": rule.get('business_logic', '')
            })
            print(f"  {rule['rule_id']}: 命中 {hit_count} 人, 准确率={precision:.4f}, 召回率={recall:.4f}, F1={f1:.4f}")
        except Exception as e:
            print(f"  {rule['rule_id']}: 验证失败 - {e}")

    return results


# ==================== 主程序 ====================
if __name__ == "__main__":
    print("====== LLM 风控规则挖掘 ======")

    # Step 1: LLM 生成规则
    print("Step 1: 调用 LLM 生成风控规则...")
    rules = llm_rule_mining()
    print(f"LLM 共生成 {len(rules)} 条规则:")
    for r in rules:
        print(f"  {r['rule_id']}: {r['description']}")

    # Step 2: 加载测试数据
    print("\nStep 2: 加载测试数据...")
    script_dir = os.path.dirname(os.path.abspath(__file__))
    test_path = os.path.join(script_dir, "..", "..", "model", "data", "home_credit_cleaned.csv")
    if os.path.exists(test_path):
        df = pd.read_csv(test_path)
        print(f"数据量: {len(df)}")
    else:
        # 生成模拟数据
        print("使用模拟数据验证...")
        np.random.seed(42)
        n = 10000
        df = pd.DataFrame({
            'credit_score': np.random.normal(600, 80, n).astype(int).clip(300, 850),
            'age': np.random.normal(40, 12, n).astype(int).clip(18, 70),
            'occupation': np.random.choice(['白领', '蓝领', '自由职业', '公务员'], n),
            'income_level': np.random.choice(['L1', 'L2', 'L3', 'L4', 'L5'], n),
            'marital_status': np.random.choice(['未婚', '已婚', '离异'], n),
            'education': np.random.choice(['本科', '大专', '硕士', '高中及以下'], n),
            'apply_amount': np.random.lognormal(mean=12, sigma=0.8, size=n),
            'target': np.random.choice([0, 1], n, p=[0.92, 0.08])
        })

    # Step 3: 验证规则
    print("\nStep 3: 验证规则效果...")
    rule_results = validate_rules(rules, df)

    # Step 4: 总结
    print("\n====== 规则评估总结 ======")
    rule_results.sort(key=lambda x: x['f1'], reverse=True)
    best_rule = rule_results[0]
    print(f"最佳规则: {best_rule['rule_id']} - {best_rule['description']}")
    print(f"  命中: {best_rule['hit_count']} 人")
    print(f"  准确率: {best_rule['precision']:.2%}")
    print(f"  召回率: {best_rule['recall']:.2%}")
    print(f"  F1: {best_rule['f1']:.4f}")

    # 保存结果
    output_dir = os.path.dirname(os.path.abspath(__file__))
    output_path = os.path.join(output_dir, "rule_mining_results.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump({
            "llm_generated_rules": rules,
            "validation_results": rule_results
        }, f, ensure_ascii=False, indent=2)
    print(f"\n结果已保存至 {output_path}")