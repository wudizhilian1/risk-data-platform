"""
LLM 数据分析师 Agent V2：多轮对话、可视化建议、SQL 自动纠错
"""
import os
import json
import mysql.connector
from openai import OpenAI

# ==================== 配置 ====================
API_KEY = os.getenv("DEEPSEEK_API_KEY", "your-api-key-here")
BASE_URL = "https://api.deepseek.com"
MODEL_NAME = "deepseek-chat"

client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

DORIS_CONFIG = {
    "host": "127.0.0.1",
    "port": 9030,
    "user": "root",
    "password": "",
    "database": "risk_db"
}

# ==================== Agent Prompt（升级版） ====================
AGENT_SYSTEM_PROMPT = """
你是一个专业的风控数据分析师 Agent。你可以通过查询数据库来回答用户的问题，支持多轮对话。

## 数据库信息
- 数据库名：risk_db
- 风控日报表：ads_risk_daily
  字段：dt(统计日期), total_applies(申请总数), approved(通过数), pass_rate(通过率), overdue_rate(逾期率), total_approved_amount(放款总额)
  **数据时间范围：dt 在 '2026-05-31' 到 '2026-06-30' 之间，禁止使用 CURRENT_DATE() 或 NOW()**
- 渠道对比表：ads_channel_compare
  字段：apply_date(申请日期), channel(渠道), total_applies(申请总数), pass_rate(通过率), apply_share(申请占比), total_approved_amount(放款总额)
  **数据时间范围：apply_date 在 '2026-05-31' 到 '2026-06-30' 之间**

## 工作流程
1. 结合对话历史理解用户问题（特别注意“那上周呢？”等指代词）
2. 将问题转化为 SQL 查询，直接使用明确的日期字符串（如 '2026-06-01'）
3. 执行 SQL 获取数据
4. 基于数据给出专业的分析回答
5. **新增**：如果查询结果适合图表展示，建议使用哪种图表类型

## 输出格式
请以 JSON 格式输出，包含四个字段：
- sql：你需要执行的 SQL 语句（必须使用明确的日期字符串）
- reasoning：你对用户问题的简短理解
- chart_suggestion：如果适合图表展示，建议图表类型（如 "折线图"、"柱状图"、"饼图"、"无"）
- follow_up_questions：1-2 个用户可以继续追问的问题

示例：
用户问："最近一周通过率怎么样？"
你的输出：
{
  "sql": "SELECT dt, pass_rate, total_applies, approved FROM risk_db.ads_risk_daily WHERE dt >= '2026-06-22' AND dt <= '2026-06-28' ORDER BY dt DESC",
  "reasoning": "查询 ads_risk_daily 表 6 月 22-28 日的数据来展示通过率趋势",
  "chart_suggestion": "折线图",
  "follow_up_questions": ["那逾期率呢？", "和上周对比有什么变化？"]
}
"""

# ==================== 对话历史管理 ====================
class ConversationHistory:
    """管理多轮对话的上下文"""
    def __init__(self, max_turns=5):
        self.messages = []
        self.max_turns = max_turns

    def add_user(self, question):
        self.messages.append({"role": "user", "content": question})
        if len(self.messages) > self.max_turns * 2:
            self.messages = self.messages[-self.max_turns * 2:]

    def add_assistant(self, answer):
        self.messages.append({"role": "assistant", "content": answer})

    def get_context(self):
        if len(self.messages) <= 2:
            return ""
        # 返回最近几轮对话作为上下文
        context = "## 对话历史\n"
        for msg in self.messages[:-1]:  # 排除当前用户消息
            role = "用户" if msg["role"] == "user" else "Agent"
            context += f"{role}: {msg['content'][:200]}\n"
        return context

# ==================== Doris 查询 ====================
def query_doris(sql):
    """执行 SQL 查询并返回结果"""
    try:
        conn = mysql.connector.connect(**DORIS_CONFIG)
        cursor = conn.cursor()
        cursor.execute(sql)
        columns = [desc[0] for desc in cursor.description]
        rows = cursor.fetchall()
        conn.close()

        results = []
        for row in rows:
            row_dict = {}
            for i, col in enumerate(columns):
                val = row[i]
                if val is None:
                    row_dict[col] = None
                elif isinstance(val, (int, float)):
                    row_dict[col] = val
                else:
                    row_dict[col] = str(val)
            results.append(row_dict)
        return {"success": True, "data": results[:10], "total_rows": len(rows)}
    except Exception as e:
        return {"success": False, "error": str(e)}

# ==================== Agent 核心逻辑 ====================
def agent_chat(question, history=None):
    """Agent 主流程：理解问题 → 生成 SQL → 查询 → 分析（含自动纠错）"""
    if history is None:
        history = ConversationHistory()

    history.add_user(question)
    print(f"\n用户提问: {question}")
    print("-" * 50)

    # Step 1：让 LLM 理解问题并生成 SQL
    print("Step 1: 理解问题并生成 SQL...")
    context = history.get_context()
    full_prompt = f"{AGENT_SYSTEM_PROMPT}\n{context}"

    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": full_prompt},
                {"role": "user", "content": question}
            ],
            temperature=0.1,
            max_tokens=600
        )
        content = response.choices[0].message.content.strip()

        # 解析 JSON
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()

        agent_output = json.loads(content)
        sql = agent_output.get("sql", "")
        reasoning = agent_output.get("reasoning", "")
        chart = agent_output.get("chart_suggestion", "无")
        follow_ups = agent_output.get("follow_up_questions", [])
        print(f"  Agent 理解: {reasoning}")
        print(f"  生成 SQL: {sql}")
        print(f"  图表建议: {chart}")
        if follow_ups:
            print(f"  可追问: {', '.join(follow_ups[:2])}")
    except Exception as e:
        print(f"  ❌ Agent 理解失败: {e}")
        return None

    # Step 2：执行 SQL（含自动纠错）
    print("\nStep 2: 查询 Doris...")
    result = query_doris(sql)

    # 如果 SQL 报错，尝试让 LLM 修正
    retry_count = 0
    while not result["success"] and retry_count < 2:
        error_msg = result["error"]
        print(f"  ❌ SQL 执行失败: {error_msg}")
        print(f"  第 {retry_count + 1} 次尝试自动修正...")

        fix_prompt = f"""
你之前写的这条 SQL 执行失败了：
```sql
{sql}
错误信息：{error_msg}

请修正这条 SQL 并重新输出。只输出 JSON，格式与之前相同。
"""
        try:
            response = client.chat.completions.create(
                model=MODEL_NAME,
                messages=[
                    {"role": "system", "content": AGENT_SYSTEM_PROMPT},
                    {"role": "user", "content": fix_prompt}
                ],
                temperature=0.1,
                max_tokens=500
            )
            content = response.choices[0].message.content.strip()
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            agent_output = json.loads(content)
            sql = agent_output.get("sql", sql)
            print(f"  修正后 SQL: {sql}")
            result = query_doris(sql)
            retry_count += 1
        except Exception:
            break

    if not result["success"]:
        print(f"  ❌ 自动修正失败: {result['error']}")
        return None

    print(f"  查询结果: {len(result['data'])} 行")
    if result["data"]:
        print(f"  首行示例: {json.dumps(result['data'][0], ensure_ascii=False)}")

    # Step 3：LLM 解读数据
    print("\nStep 3: LLM 分析数据...")
    analysis = analyze_data_with_llm(question, result["data"], chart)

    # 组装完整回答
    full_answer = analysis
    if chart and chart != "无":
        full_answer += f"\n\n📊 建议使用 **{chart}** 来可视化这些数据。"
    if follow_ups:
        full_answer += f"\n\n💡 你可以继续问我：{follow_ups[0]}"

    print("\n====== Agent 回答 ======")
    print(full_answer)
    print("=" * 50)

    history.add_assistant(full_answer)
    return full_answer


def analyze_data_with_llm(question, data, chart_suggestion):
    """让 LLM 根据查询结果进行业务分析"""
    analysis_prompt = f"""
        用户问题：{question}

        查询结果（前 10 行）：
        {json.dumps(data, ensure_ascii=False, indent=2)}

        **重要约束**：
        - 数据中的数值（如 pass_rate 0.4659）代表 46.59%，不要误解为 100%
        - 直接基于数据给出分析结论，不要编造数据中没有的信息
        - 如果查询结果为空，如实告知用户并建议调整查询条件
        - 推荐图表类型：{chart_suggestion}
        - 控制在 150 字以内
        """
    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[{"role": "user", "content": analysis_prompt}],
            temperature=0.1,
            max_tokens=300
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"分析生成失败: {str(e)}"


# ==================== 主程序 ====================
if __name__ == "__main__":
    history = ConversationHistory()

    # 场景 1：单轮日报查询
    print("\n" + "🧪 场景 1：日报查询" + "=" * 40)
    agent_chat("最近一周的通过率怎么样？", history)

    # 场景 2：多轮追问（使用对话历史）
    print("\n" + "🧪 场景 2：多轮追问" + "=" * 40)
    agent_chat("那逾期率呢？", history)

    # 场景 3：再追问趋势对比
    print("\n" + "🧪 场景 3：继续追问趋势" + "=" * 40)
    agent_chat("和上一周对比有什么变化？", history)

    # 场景 4：渠道查询（可视化建议测试）
    print("\n" + "🧪 场景 4：渠道分析" + "=" * 40)
    agent_chat("各渠道的申请占比是多少？", history)