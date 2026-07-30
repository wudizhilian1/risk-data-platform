"""
LLM ETL 代码生成器：根据表结构描述自动生成 Hive DDL
"""
import json
import os
import sys
from datetime import datetime
from openai import OpenAI

# ==================== 配置 ====================
API_KEY = os.getenv("DEEPSEEK_API_KEY", "我的key")
BASE_URL = "https://api.deepseek.com"
MODEL_NAME = "deepseek-chat"

client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

# ==================== Prompt 设计 ====================
SYSTEM_PROMPT = """
你是一位资深大数据开发工程师。根据给定的表结构描述，生成标准的 Hive DDL 语句。
要求：
1. 使用 ORC 存储格式，Snappy 压缩（`STORED AS ORC`，`TBLPROPERTIES ('orc.compress'='SNAPPY')`）。
2. 按日期字段分区（`PARTITIONED BY (dt STRING COMMENT '按日期分区')`）。
3. 所有字段和表都需要有详细的 COMMENT 注释。
4. 数据类型使用 Hive 标准类型（STRING, INT, BIGINT, DECIMAL(18,2), DOUBLE 等）。
5. 如果是借贷或还款相关表，需对金额字段使用 DECIMAL 类型。
6. 只输出 SQL 代码，不要额外解释，代码块用 ```sql ... ``` 包裹。
"""

def generate_ddl(table_name: str, table_comment: str, columns_desc: str) -> str:
    """调用 LLM 生成 Hive DDL"""
    user_prompt = f"""
表名：{table_name}
表注释：{table_comment}
字段列表：
{columns_desc}

请生成建表语句（Hive DDL）。
"""
    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.1,   # 低温度保证输出规范性
            max_tokens=800
        )
        content = response.choices[0].message.content.strip()
        # 提取 ```sql ... ``` 之间的内容
        if "```sql" in content:
            content = content.split("```sql")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()
        return content
    except Exception as e:
        return f"-- 生成失败: {e}\n-- 表名: {table_name}"

# ==================== 测试表定义 ====================
test_tables = [
    # 项目已有表
    {
        "name": "ods_loan_apply",
        "comment": "贷款申请原始数据表（ODS层）",
        "cols": """
apply_id STRING 申请唯一标识,
user_id STRING 关联用户ID,
apply_time STRING 申请时间,
apply_amount DOUBLE 申请金额(元),
apply_term INT 申请期限(月),
apply_purpose STRING 借款目的,
device_id STRING 申请设备ID,
ip_address STRING 申请IP,
channel STRING 进件渠道,
result STRING 审批结果,
refuse_reason STRING 拒绝原因
"""
    },
    {
        "name": "dwd_repayment",
        "comment": "还款记录明细宽表（DWD层-已清洗）",
        "cols": """
repay_id STRING 还款记录唯一ID,
apply_id STRING 关联申请ID,
user_id STRING 关联用户ID,
loan_date STRING 放款日期,
period_no INT 还款期数,
due_date STRING 应还日期,
repay_date STRING 实还日期,
due_amount DECIMAL(18,2) 应还总额,
repay_amount DECIMAL(18,2) 实还总额,
overdue_days INT 逾期天数,
etl_date STRING ETL处理日期,
data_quality INT 数据质量标记(1=正常,0=异常)
"""
    },
    {
        "name": "ads_risk_daily",
        "comment": "风控日报核心指标表（ADS层）",
        "cols": """
total_applies BIGINT 申请总数,
approved BIGINT 通过数,
pass_rate DOUBLE 通过率,
total_approved_amount DECIMAL(18,2) 放款总额,
total_repayments BIGINT 还款记录总数,
overdue_count BIGINT 逾期记录数,
overdue_rate DOUBLE 逾期率,
etl_date STRING ETL处理日期
"""
    },
    # 虚构表（保险业务）
    {
        "name": "dws_insurance_claim",
        "comment": "保险理赔汇总表（DWS层）",
        "cols": """
claim_id STRING 理赔单号,
policy_id STRING 保单号,
user_id STRING 用户ID,
claim_type STRING 理赔类型(医疗/意外/重疾),
claim_amount DECIMAL(18,2) 理赔金额(元),
claim_status STRING 理赔状态(审核中/已赔付/已拒绝),
submit_date STRING 提交日期,
approve_date STRING 审批日期,
etl_date STRING ETL处理日期
"""
    },
    {
        "name": "ads_agent_performance",
        "comment": "代理人业绩表（ADS层）",
        "cols": """
agent_id STRING 代理人ID,
agent_name STRING 代理人姓名,
branch STRING 所属分公司,
total_policies BIGINT 总保单数,
total_premium DECIMAL(18,2) 总保费(元),
new_customers BIGINT 新增客户数,
renewal_rate DOUBLE 续保率,
ranking INT 业绩排名,
etl_date STRING ETL处理日期
"""
    }
]

# ==================== 批量生成 ====================
results = []
print(f"开始生成 {len(test_tables)} 张表的 DDL...")
print("-" * 60)

for i, table in enumerate(test_tables, 1):
    print(f"[{i}/{len(test_tables)}] 生成 {table['name']}...")
    ddl = generate_ddl(table['name'], table['comment'], table['cols'])
    results.append({
        "table_name": table['name'],
        "table_comment": table['comment'],
        "generated_ddl": ddl
    })
    print(ddl[:200] + "..." if len(ddl) > 200 else ddl)
    print("-" * 60)

# ==================== 保存结果 ====================
output_dir = os.path.dirname(os.path.abspath(__file__))
output_path = os.path.join(output_dir, "generated_ddl.json")
with open(output_path, "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)
print(f"生成结果已保存至 {output_path}")

# ==================== 快速评估 ====================
print("\n====== 语法检查 ======")
checks = ["STORED AS ORC", "PARTITIONED BY", "COMMENT", "DECIMAL", "STRING"]
for r in results:
    score = sum(1 for c in checks if c.lower() in r['generated_ddl'].lower())
    print(f"  {r['table_name']}: 规范检查 {score}/{len(checks)} 通过")