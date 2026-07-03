"""
LLM 拒绝原因生成器
利用大语言模型，根据用户特征生成合规、友好的拒绝文案。
"""
import pandas as pd
import os
import json
from openai import OpenAI

# ==================== 配置 ====================
# 使用 DeepSeek API（也可换成其他 OpenAI 兼容接口）
API_KEY = os.getenv("DEEPSEEK_API_KEY", "your-api-key-here")
BASE_URL = "https://api.deepseek.com"
MODEL_NAME = "deepseek-chat"

# 输入数据路径
script_dir = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(script_dir, '..', '..', 'model', 'data', 'home_credit_cleaned.csv')
OUTPUT_PATH = os.path.join(script_dir, 'reject_explanations.json')

# 抽样数量
SAMPLE_SIZE = 10

# ==================== 1. 加载数据 ====================
print("加载数据...")
df = pd.read_csv(DATA_PATH)
# 模拟拒绝样本：取 target=1（逾期）的前 N 条作为“本应拒绝但误批”的案例
rejected_sample = df[df['target'] == 1].head(SAMPLE_SIZE)
print(f"选取 {len(rejected_sample)} 条样本")

# ==================== 2. 初始化 LLM 客户端 ====================
client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

# ==================== 3. 定义 Prompt 模板 ====================
SYSTEM_PROMPT = """
你是一位金融风控专家，负责为贷款申请被拒绝的用户撰写礼貌、合规、人性化的通知。
要求：
1. 不能直接透露内部评分或敏感规则（如“因为您的信用分低于600”）。
2. 使用委婉表达，如“综合评估”、“暂时无法满足”。
3. 可以适当鼓励用户改善某些可改变的因素（如收入、工作稳定性）。
4. 字数控制在80-120字。
"""


def build_user_prompt(row):
    """根据用户特征构建提问"""
    features = f"""
    - 年龄：{row.get('age', '未知')}岁
    - 学历：{row.get('education', '未知')}
    - 收入等级：{row.get('income_level', '未知')}
    - 信用评分：{row.get('credit_score', '未知')}（内部参考）
    - 申请金额：{row.get('apply_amount', '未知')}元
    - 职业：{row.get('occupation', '未知')}
    """
    return f"请根据以下用户特征生成一段拒绝原因：{features}"


# ==================== 4. 批量生成 ====================
results = []
for idx, row in rejected_sample.iterrows():
    print(f"生成第 {idx} 条...")
    user_prompt = build_user_prompt(row)
    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.7,
            max_tokens=200
        )
        explanation = response.choices[0].message.content.strip()
    except Exception as e:
        print(f"  调用失败: {e}")
        explanation = "尊敬的客户，因综合评分不足，您的本次申请暂未通过。请您保持良好的信用记录，欢迎后续再次尝试。"

    results.append({
        "apply_id": row.get('apply_id', str(idx)),
        "features": {
            "age": row.get('age'),
            "education": row.get('education'),
            "income_level": row.get('income_level'),
            "credit_score": row.get('credit_score'),
            "apply_amount": row.get('apply_amount'),
            "occupation": row.get('occupation')
        },
        "explanation": explanation
    })
    print(f"  → {explanation[:50]}...")

# ==================== 5. 保存结果 ====================
with open(OUTPUT_PATH, 'w', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=2)
print(f"\n结果已保存至 {OUTPUT_PATH}")

# 打印预览
print("\n====== 生成结果预览 ======")
for r in results[:2]:
    print(f"\n用户ID: {r['apply_id']}")
    print(f"特征: 年龄{r['features']['age']}, {r['features']['education']}, 收入{r['features']['income_level']}")
    print(f"拒绝原因: {r['explanation']}")