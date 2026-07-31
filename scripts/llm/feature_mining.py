"""
LLM 自动特征工程：让 LLM 根据已有特征建议新的组合特征
并使用 SQL 计算 IV 值验证有效性
"""
import os
import json
import pandas as pd
from openai import OpenAI
import mysql.connector
from sklearn.model_selection import train_test_split
import toad

# ==================== 配置 ====================
API_KEY = os.getenv("DEEPSEEK_API_KEY", "your-api-key-here")
BASE_URL = "https://api.deepseek.com"
MODEL_NAME = "deepseek-chat"

client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

# Doris 连接配置（可直接读历史数据）
DORIS_CONFIG = {
    "host": "127.0.0.1",
    "port": 9030,
    "user": "root",
    "password": "",
    "database": "risk_db"
}

# ==================== 已有特征描述 ====================
EXISTING_FEATURES_DESC = """
已有特征列表（用于风控建模，预测 target 逾期）：
1. credit_score（信用评分，范围300-850，IV=0.32）
2. age（年龄，IV=0.09）
3. apply_amount（申请金额，IV=0.07）
4. education（学历，类别变量，IV=0.04）
5. gender（性别，类别变量，IV=0.04）

以下特征 IV 较低但业务含义明确：
6. income_level（收入等级，L1-L5，IV=0.007）
7. occupation（职业类型，白领/蓝领/自由职业等，IV=0.01）
8. marital_status（婚姻状态，IV=0.01）
9. apply_purpose（借款目的，类别变量，IV=0.002）
10. apply_term（申请期限，3/6/12/24月，IV=0.001）
11. channel（进件渠道，APP/H5/PC/线下门店，IV=0.0002）

请根据以上特征，建议3-5个可能提升风控模型预测能力的新组合特征。
"""

# ==================== Prompt 设计 ====================
SYSTEM_PROMPT = """
你是一位资深风控建模专家，擅长特征工程。

根据给定的已有特征列表及其 IV 值和业务含义，建议 3-5 个新的组合特征。
要求：
1. 每个特征给出名称、计算公式、业务逻辑解释
2. 说明为什么这个组合可能比单独使用原特征更有预测力
3. 特征应具有可解释性，符合金融风控的业务逻辑
4. 输出格式为 JSON 数组，每个元素包含 name, formula, explanation 字段

示例：
{
  "name": "debt_to_income_ratio",
  "formula": "apply_amount / income_amount",
  "explanation": "负债收入比，衡量还款压力"
}
"""

def llm_feature_mining():
    """调用 LLM 生成新特征建议"""
    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"请根据以下特征列表，建议新的组合特征：\n{EXISTING_FEATURES_DESC}"}
            ],
            temperature=0.5,
            max_tokens=800
        )
        content = response.choices[0].message.content.strip()
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()
        features = json.loads(content)
        return features
    except Exception as e:
        print(f"⚠️ API 调用失败: {e}，降级为 Mock 建议")
        return [
            {
                "name": "income_to_loan_ratio",
                "formula": "income_amount / apply_amount",
                "explanation": "收入贷款比，衡量收入覆盖贷款的能力，比值越高风险越低"
            },
            {
                "name": "age_credit_interaction",
                "formula": "age * credit_score / 850",
                "explanation": "年龄与信用分的交互项，年轻且低信用分可能风险更高"
            },
            {
                "name": "credit_score_bucket",
                "formula": "CASE WHEN credit_score < 500 THEN '低' WHEN credit_score < 650 THEN '中' ELSE '高' END",
                "explanation": "信用分分段，捕捉非线性风险关系"
            },
            {
                "name": "is_high_risk_occupation",
                "formula": "CASE WHEN occupation IN ('蓝领','自由职业') THEN 1 ELSE 0 END",
                "explanation": "高风险职业标识，某些职业收入稳定性较差"
            },
            {
                "name": "multi_channel_apply",
                "formula": "COUNT(DISTINCT channel) OVER (PARTITION BY user_id)",
                "explanation": "多渠道申请次数，反映用户急切程度和欺诈风险"
            }
        ]

# ==================== 特征有效性验证 ====================
def validate_features_with_iv(new_features):
    """从 Doris 读取数据，计算 LLM 建议特征的 IV 值"""
    try:
        conn = mysql.connector.connect(**DORIS_CONFIG)
        # 读取用于特征计算的基础数据
        query = """
        SELECT 
            t1.apply_id, t1.user_id, t1.apply_amount, t1.apply_term,
            t1.apply_purpose, t1.channel,
            t2.age, t2.gender, t2.education, t2.marital_status,
            t2.occupation, t2.income_level, t2.credit_score,
            CASE WHEN t1.target = 1 THEN 1 ELSE 0 END as target
        FROM dwd_loan_apply t1
        JOIN dwd_user_profile t2 ON t1.user_id = t2.user_id
        WHERE t1.data_quality = 1
        LIMIT 10000
        """
        df = pd.read_sql(query, conn)
        conn.close()
    except Exception as e:
        print(f"⚠️ 从 Doris 读取数据失败: {e}，使用本地采样数据")
        # 创建一个简单的模拟 DataFrame 用于演示
        import numpy as np
        np.random.seed(42)
        df = pd.DataFrame({
            'apply_id': range(1000),
            'apply_amount': np.random.lognormal(mean=13, sigma=0.8, size=1000),
            'apply_term': np.random.choice([3, 6, 12, 24], 1000),
            'channel': np.random.choice(['APP', 'H5', 'PC', '线下门店'], 1000),
            'age': np.random.normal(40, 10, 1000).astype(int),
            'education': np.random.choice(['本科', '大专', '硕士', '高中及以下'], 1000),
            'occupation': np.random.choice(['白领', '蓝领', '自由职业', '公务员'], 1000),
            'income_level': np.random.choice(['L1', 'L2', 'L3', 'L4', 'L5'], 1000),
            'credit_score': np.random.normal(600, 80, 1000).astype(int).clip(300, 850),
            'target': np.random.choice([0, 1], 1000, p=[0.92, 0.08])
        })

    print(f"数据集大小: {len(df)}")

    # 实现 LLM 建议的特征
    results = []
    for feat in new_features:
        name = feat['name']
        formula = feat['formula']
        print(f"\n计算特征: {name}")

        try:
            # 根据不同特征名进行实现
            if name == 'income_to_loan_ratio' or 'income' in name.lower() and 'loan' in name.lower():
                # 需要收入数值，但数据中是等级，这里做映射
                income_map = {'L1': 25000, 'L2': 75000, 'L3': 125000, 'L4': 175000, 'L5': 250000}
                df['income_amount'] = df['income_level'].map(income_map).fillna(75000)
                df[name] = df['income_amount'] / (df['apply_amount'] + 1)
            elif 'age' in name.lower() and 'credit' in name.lower():
                df[name] = df['age'] * df['credit_score'] / 850
            elif 'credit_score_bucket' in name:
                df[name] = pd.cut(df['credit_score'], bins=[0, 500, 650, 850], labels=['低', '中', '高'])
            elif 'high_risk_occupation' in name or 'risk_occupation' in name.lower():
                df[name] = df['occupation'].isin(['蓝领', '自由职业']).astype(int)
            elif 'multi_channel' in name:
                df[name] = df.groupby('user_id')['channel'].transform('nunique') if 'user_id' in df.columns else 1
            else:
                # 通用处理：尝试用 eval 安全计算（仅限简单表达式）
                print(f"  跳过复杂公式: {formula}")
                continue

            # 计算 IV
            if df[name].nunique() > 1:
                iv_value = toad.quality(df[[name]], df['target'])['iv'].values[0]
                print(f"  IV值: {iv_value:.4f}")
                results.append({
                    "name": name,
                    "formula": formula,
                    "explanation": feat['explanation'],
                    "iv": round(float(iv_value), 4)
                })
            else:
                print(f"  特征唯一值过少，跳过")
        except Exception as e:
            print(f"  计算失败: {e}")

    # 按 IV 排序
    results.sort(key=lambda x: x['iv'], reverse=True)
    return results


# ==================== 主程序 ====================
if __name__ == "__main__":
    print("====== LLM 自动特征工程 ======")

    # Step 1: LLM 生成新特征
    print("Step 1: 调用 LLM 生成新特征建议...")
    new_features = llm_feature_mining()
    print(f"LLM 共建议 {len(new_features)} 个新特征:")
    for f in new_features:
        print(f"  - {f['name']}: {f['formula']}")
        print(f"    {f['explanation']}")

    # Step 2: 验证 IV
    print("\nStep 2: 计算新特征的 IV 值...")
    iv_results = validate_features_with_iv(new_features)
    print("\n====== IV 值排名 ======")
    for r in iv_results:
        print(f"  {r['name']}: IV={r['iv']:.4f} (现有最高 IV: credit_score=0.32)")

    # Step 3: 评估
    print("\nStep 3: 评估与总结")
    high_iv_features = [r for r in iv_results if r['iv'] > 0.02]
    if high_iv_features:
        print(f"✅ 发现 {len(high_iv_features)} 个有效特征 (IV > 0.02):")
        for r in high_iv_features:
            print(f"  {r['name']}: IV={r['iv']:.4f}")
    else:
        print("所有新特征的 IV 均低于 0.02，但仍可作为模型输入的补充信息")

    # 保存结果
    output_dir = os.path.dirname(os.path.abspath(__file__))
    output_path = os.path.join(output_dir, "feature_mining_results.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump({
            "llm_suggested_features": new_features,
            "iv_validation": iv_results
        }, f, ensure_ascii=False, indent=2)
    print(f"\n结果已保存至 {output_path}")