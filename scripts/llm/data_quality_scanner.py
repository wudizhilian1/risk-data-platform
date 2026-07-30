"""
LLM 数据质量智能扫描器：自动分析缺失值报告，给出分层治理建议
"""
import json
import os
import pandas as pd
from openai import OpenAI

# ==================== 配置 ====================
API_KEY = os.getenv("DEEPSEEK_API_KEY", "我的key")
BASE_URL = "https://api.deepseek.com"
MODEL_NAME = "deepseek-chat"

client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

# 输入文件路径
script_dir = os.path.dirname(os.path.abspath(__file__))
MISSING_CSV = os.path.join(script_dir, "..", "..", "model", "data", "missing_values.csv")

# ==================== Prompt 设计 ====================
SYSTEM_PROMPT = """
你是一位资深数据治理专家，专注于金融风控数据质量管理。
你收到一份缺失值统计报告，包含每个特征的缺失数量和缺失比例。

请按以下结构输出你的治理建议：
1. **高缺失率特征（>70%）**：建议直接剔除，并解释原因。
2. **中等缺失率特征（30%-70%）**：建议用众数（类别变量）或中位数（数值变量）填充，并说明为什么选择这种方法。
3. **低缺失率特征（<30%）**：建议用中位数或模型预测填充，并考虑该特征的业务重要性。
4. **核心业务特征特别说明**：对于风控模型的核心特征（如信用评分、收入、年龄等），即使缺失率较高，也应优先考虑填充而非剔除。
5. **总体评价**：用一段话总结这份数据的整体质量，指出最需要关注的3个问题。

要求：
- 每个建议必须结合具体的特征名称和缺失率。
- 语言专业、简洁，适合直接写入数据质量报告。
"""


def build_user_prompt(missing_df: pd.DataFrame) -> str:
    """将缺失值报告的前 30 条转换为文本输入"""
    top_missing = missing_df.head(30)
    lines = []
    lines.append("以下是数据集的缺失值统计报告（前30个缺失率最高的特征）：")
    lines.append("-" * 60)
    for _, row in top_missing.iterrows():
        lines.append(f"  {row['feature']}: 缺失率 {row['missing_pct']:.2f}% (缺失 {int(row['missing_count'])} 条)")
    lines.append("-" * 60)
    lines.append(f"共有 {len(missing_df)} 个特征存在缺失值。")
    return "\n".join(lines)


# ==================== 调用 LLM ====================
def scan_quality(missing_df: pd.DataFrame) -> str:
    """调用 LLM 分析缺失值并返回治理建议"""
    user_prompt = build_user_prompt(missing_df)

    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.3,
            max_tokens=1500
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        print(f"  ⚠️ API 调用失败: {e}，降级为 Mock 建议")
        return generate_mock_advice(missing_df)


def generate_mock_advice(missing_df: pd.DataFrame) -> str:
    """Mock 降级：返回预设的治理建议"""
    high_missing = missing_df[missing_df['missing_pct'] > 70]
    mid_missing = missing_df[(missing_df['missing_pct'] > 30) & (missing_df['missing_pct'] <= 70)]
    low_missing = missing_df[missing_df['missing_pct'] <= 30]

    advice = f"""
## 数据质量治理建议（Mock 模式）

### 1. 高缺失率特征（>70%）：建议直接剔除
共 {len(high_missing)} 个特征。这些特征缺失过于严重，难以通过填充恢复有效信息。
代表特征：{', '.join(high_missing['feature'].head(5).tolist())} 等。

### 2. 中等缺失率特征（30%-70%）：建议用众数/中位数填充
共 {len(mid_missing)} 个特征。可尝试填充，但需验证填充后的变量是否仍具预测力。
- 类别型变量：用众数填充（如 `own_car_age` 等）
- 数值型变量：用中位数填充

### 3. 低缺失率特征（<30%）：建议用中位数填充
共 {len(low_missing)} 个特征。缺失较少，对整体数据影响不大，可直接用中位数或均值填充。

### 4. 核心特征特别说明
`ext_source_1`、`ext_source_2`、`ext_source_3` 等外部信用评分是风控模型的核心特征，缺失率较低时应优先保留并精确填充。

### 5. 总体评价
数据集整体质量较好，67 个有缺失的特征中大部分集中在房产和建筑相关字段，核心风控特征（信用评分、收入、年龄）无缺失。建议重点关注中高缺失率特征的填充策略，并在建模时验证填充后的 IV 值变化。
"""
    return advice


# ==================== 与人工策略对比 ====================
def compare_with_manual(llm_advice: str) -> dict:
    """简单对比 LLM 建议与 Day 14 人工策略的关键词吻合度"""
    keywords_manual = {
        "高缺失剔除": "剔除",
        "中缺失众数": "众数",
        "低缺失中位数": "中位数",
        "核心特征保留": "信用评分" or "核心",
    }
    matched = {}
    for k, v in keywords_manual.items():
        matched[k] = v in llm_advice
    return matched


# ==================== 主程序 ====================
if __name__ == "__main__":
    print("读取缺失值报告...")
    missing_df = pd.read_csv(MISSING_CSV)
    print(f"共 {len(missing_df)} 个有缺失的特征")

    print("\n调用 LLM 进行分析...")
    advice = scan_quality(missing_df)
    print("\n====== LLM 治理建议 ======")
    print(advice)

    # 对比人工策略
    print("\n====== 与人工策略对比 ======")
    comparison = compare_with_manual(advice)
    for k, v in comparison.items():
        print(f"  {k}: {'✅ 吻合' if v else '⚠️ 差异'}")

    # 保存结果
    output_path = os.path.join(script_dir, "data_quality_report.json")
    result = {
        "input_features": len(missing_df),
        "llm_advice": advice,
        "manual_strategy_comparison": comparison
    }
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"\n报告已保存至 {output_path}")