"""
LLM 归因分析器：当风控指标出现异常时，自动分析可能原因
"""
import os
from openai import OpenAI

# ==================== 配置 ====================
API_KEY = os.getenv("DEEPSEEK_API_KEY", "your-api-key-here")
BASE_URL = "https://api.deepseek.com"
MODEL_NAME = "deepseek-chat"

client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

# ==================== 异常场景数据 ====================
ANOMALY_SCENARIO = """
风控系统监控到以下异常情况：

正常时期（以2026年6月21日为代表）：
- 申请量：643笔
- 通过率：40.75%
- 逾期率：约6%

异常日期（2026年6月22日）：
- 申请量：656笔（基本持平）
- 通过率：46.19%（较前一日上升5.44个百分点，为近30天最高）
- 逾期率：6.70%（较前一日上升约0.7个百分点，同样为近30天最高）

补充信息：
- 该平台主要渠道为APP（占比57%）、H5（19%）、PC（13%）、线下门店（10%）
- 整体平均通过率约44%，平均逾期率约5.5%
- 风控模型主要依赖信用评分、年龄、收入等特征
- 6月22日为工作日（周三），非节假日

请分析6月22日通过率和逾期率双双飙升的可能原因。
"""

# ==================== Prompt 设计 ====================
SYSTEM_PROMPT = """
你是一位资深金融风控策略专家。当风控指标出现异常时，你需要从多个维度进行归因分析。

分析框架：
1. **渠道维度**：是否有特定渠道的申请量或通过率异常？是否存在渠道套利或流量异常？
2. **客群维度**：申请用户的画像（年龄、收入、信用评分）是否发生偏移？
3. **策略维度**：风控策略是否有调整？阈值是否被放宽？
4. **时间维度**：是否为节假日、月底等特殊时点？
5. **数据维度**：是否存在数据上报延迟、系统故障等技术原因？

输出要求：
- 按可能性从高到低，列出3-5个最可能的原因
- 每个原因需包含：可能性评估（高/中/低）、具体分析逻辑、建议的排查方法
- 最后给出综合结论和优先级建议
- 语言专业、逻辑清晰
"""

def analyze_root_cause():
    """调用 LLM 进行归因分析"""
    print("异常场景：")
    print(ANOMALY_SCENARIO)
    print("=" * 60)

    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"请根据以下异常场景，进行归因分析：\n{ANOMALY_SCENARIO}"}
            ],
            temperature=0.3,
            max_tokens=1200
        )
        report = response.choices[0].message.content.strip()
        return report
    except Exception as e:
        print(f"⚠️ API 调用失败: {e}，降级为 Mock 分析")
        return generate_mock_analysis()

def generate_mock_analysis():
    """Mock 归因分析，用于 API 不可用时的降级"""
    return """
## 风控指标异常归因分析

### 异常概述
2026年6月22日，通过率从前一日的40.75%飙升至46.19%（+5.44个百分点），逾期率同步升至6.70%，出现"通过率和逾期率双升"的典型策略放松信号。

### 归因分析（按可能性排序）

**1. 策略调整或模型更新（可能性：高）**
- 分析：通过率和逾期率同步上升，最可能的原因是风控策略被临时放宽，如降低了信用评分阈值或放松了某条拒绝规则
- 排查方法：检查6月21日-22日是否有策略上线记录，对比前后通过客群的信用评分分布

**2. 特定渠道流量异常（可能性：中高）**
- 分析：如果某个高风险渠道（如H5）在6月22日的申请占比突然增加，可能拉高了整体通过率和逾期率
- 排查方法：按渠道拆分6月22日的数据，检查各渠道的申请量占比和通过率是否异常

**3. 优质客群集中进件（可能性：中）**
- 分析：可能是某个合作方一次性导入了大量优质客户，导致通过率上升
- 排查方法：按渠道和进件批次分析，查看是否有单批次大量进件

**4. 数据上报延迟（可能性：低）**
- 分析：6月21日部分申请延迟到22日报送，导致21日申请量偏低、22日数据偏高
- 排查方法：检查数据上报时间戳，对比前后日期的数据量

### 综合结论
建议优先排查策略变更和渠道流量变化，这两个维度能解释80%以上的"通过率+逾期率双升"现象。
"""

# ==================== 主程序 ====================
if __name__ == "__main__":
    print("开始归因分析...")
    analysis = analyze_root_cause()
    print("\n====== LLM 归因分析结果 ======")
    print(analysis)

    # 保存结果
    output_dir = os.path.dirname(os.path.abspath(__file__))
    output_path = os.path.join(output_dir, "root_cause_analysis.md")
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(analysis)
    print(f"\n分析结果已保存至 {output_path}")