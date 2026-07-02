"""
Home Credit 数据集字段映射与数据清洗脚本
将 122 个原始特征映射为项目 ODS 层的标准结构
"""
import pandas as pd
import numpy as np
import os
import warnings

from model.eda_home_credit import missing_pct

warnings.filterwarnings('ignore')

# ==================== 配置 ====================
script_dir = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(script_dir, 'data', 'application_train.csv')
OUTPUT_PATH = os.path.join(script_dir, 'data', 'home_credit_cleaned.csv')
MAPPING_REPORT_PATH = os.path.join(script_dir, 'data', 'mapping_report.txt')

# ==================== 1. 加载原始数据 ====================
print("=" * 60)
print("1. 加载数据...")
df = pd.read_csv(DATA_PATH)
# 统一列名为小写
df.columns = [c.lower() for c in df.columns]
print(f"原始数据: {df.shape}")

# ==================== 2. 缺失值处理 ====================
print("\n" + "=" * 60)
print("2. 缺失值处理...")

# 2.1 剔除缺失率 > 70% 的特征
missing_pct = df.isnull().mean()
high_missing_cols = missing_pct[missing_pct > 0.7].index.tolist()
print(f"剔除高缺失特征 ({len(high_missing_cols)} 个): {high_missing_cols[:5]}...")
df.drop(columns=high_missing_cols, inplace=True)

# 2.2 填充中等缺失率 (30%-70%) 的特征
mid_missing_cols = missing_pct[(missing_pct < 0.7) & (missing_pct > 0.3)].index.tolist()
print(f"中缺失率特征 ({len(mid_missing_cols)} 个): 用众数填充")
for col in mid_missing_cols:
    if col in df.columns:
        if df[col].dtype == 'object':
            df[col] = df[col].fillna(df[col].mode()[0] if not df[col].mode().empty else 'Unknown')
        else:
            df[col] = df[col].fillna(df[col].median())
# 2.3 填充低缺失率 (<30%) 的特征
low_missing_cols = missing_pct[(missing_pct < 0.3) & (missing_pct > 0)].index.tolist()
print(f"低缺失率特征 ({len(low_missing_cols)} 个): 数值用中位数，类别用众数填充")
for col in low_missing_cols:
    if col in df.columns:
        if df[col].dtype == 'object':
            df[col] = df[col].fillna(df[col].mode()[0] if not df[col].mode().empty else 'Unknown')
        else:
            df[col] = df[col].fillna(df[col].median())

print(f"处理后剩余特征数: {df.shape[1]}")
# ==================== 3. 创建映射表（核心：122列 → 15列） ====================
print("\n" + "=" * 60)
print("3. 字段映射...")

# 初始化映射后的DataFrame
mapped = pd.DataFrame()
mapped['apply_id'] = df['sk_id_curr']
# --- 用户画像表字段 ---
# 性别
mapped['gender'] = df['code_gender'].map({'M': 'M', 'F': 'F'})

# 年龄 (从天数转换为年)
mapped['age'] = (-df['days_birth'] / 365.25).astype(int)

# 学历映射
edu_map = {
    'Lower secondary': '高中及以下',
    'Secondary / secondary special': '大专',
    'Higher education': '本科',
    'Incomplete higher': '本科',
    'Academic degree': '硕士',
    'Higher education1': '本科',
    'Higher education2': '本科',
    'Unknown': '未知'
}
mapped['education'] = df['name_education_type'].map(edu_map).fillna('未知')

# 婚姻状态映射
family_map = {
    'Married': '已婚',
    'Single / not married': '未婚',
    'Civil marriage': '已婚',
    'Separated': '离异',
    'Widow': '离异',
    'Unknown': '未知'
}
mapped['marital_status'] = df['name_family_status'].map(family_map).fillna('未知')

# 职业类型映射
occ_map = {
    'Laborers': '蓝领',
    'Sales staff': '白领',
    'Core staff': '白领',
    'Managers': '白领',
    'Drivers': '蓝领',
    'High skill tech staff': '白领',
    'Accountants': '白领',
    'Medicine staff': '白领',
    'Security staff': '蓝领',
    'Cooking staff': '蓝领',
    'Cleaning staff': '蓝领',
    'Private service staff': '自由职业',
    'Low-skill Laborers': '蓝领',
    'Waiters/barmen staff': '蓝领',
    'Secretaries': '白领',
    'IT staff': '白领',
    'HR staff': '白领',
    'Realty agents': '白领',
    'Unknown': '未知'
}
mapped['occupation'] = df['occupation_type'].map(occ_map).fillna('未知')

# 收入等级 (基于年收入分段)
income_bins = [0, 50000, 100000, 150000, 200000, float('inf')]
income_labels = ['L1(0-5k)', 'L2(5-10k)', 'L3(10-20k)', 'L4(20k+)', 'L5(40k+)']
# 注意：amt_income_total 单位是美元，这里保留原值
mapped['income_level'] = pd.cut(df['amt_income_total'], bins=income_bins, labels=income_labels)

# 信用评分映射 (使用 ext_source_2，它是0-1之间的值)
# 标准化到300-850的区间
if 'ext_source_2' in df.columns:
    score_raw = df['ext_source_2']
    # Min-Max 缩放到 300-850
    score_min = score_raw.min()
    score_max = score_raw.max()
    if score_max > score_min:
        mapped['credit_score'] = 300 + (score_raw - score_min) / (score_max -score_min) * 500
    else:
        mapped['credit_score'] = 600
    mapped['credit_score'] = mapped['credit_score'].astype(int)
else:
    mapped['credit_score'] = 600
# 身份证省份（模拟数据中此字段为空，这里用地区评分近似）
# 没有直接省份信息，使用 region_rating_client 作为地区编码
if 'region_rating_client' in df.columns:
    mapped['id_province'] = df['region_rating_client'].apply(lambda x: f'R{x}' if pd.notna(x) else '未知')
    mapped['id_city'] = mapped['id_province']  # 暂时用同一值
else:
    mapped['id_province'] = '未知'
    mapped['id_city'] = '未知'
# 注册时间（模拟数据原始时间，这里用申请开始时间近似）
# days_birth 的相反数可以理解为距今天数，但不是注册时间。此处用固定时间。
mapped['reg_time'] = '2023-01-01'  # 占位，后续分析不依赖此字段

# --- 贷款申请表字段 ---
# 用户ID (复用 apply_id)
mapped['user_id'] = mapped['apply_id']  # 实际业务中需关联用户表，这里简化

# 申请时间（没有直接字段，用 days_employed 的最大值推算，或用固定时间）
mapped['apply_time'] = '2023-06-15'  # 占位

# 申请金额
mapped['apply_amount'] = df['amt_credit']

# 申请期限（没有直接字段，用贷款类型推测，这里用固定值）
mapped['apply_term'] = 12  # 占位

# 借款目的（没有直接字段）
mapped['apply_purpose'] = '消费'  # 占位

# 设备ID（无，占位）
mapped['device_id'] = 'UNKNOWN'

# IP（无）
mapped['ip_address'] = '0.0.0.0'

# 进件渠道（无）
mapped['channel'] = 'APP'

# 审批结果（train数据均有结果，根据 target 设定，target=0 → 通过，target=1 → 可能通过或拒绝）
# 这里简化：target=0 → 通过，target=1 → 通过（假设银行放款后才逾期）
# 但真正的拒绝样本在完整数据集中，当前训练集只有审批通过的。我们全标记为“通过”
mapped['result'] = '通过'

# 拒绝原因
mapped['refuse_reason'] = ''

# --- 还款记录核心字段（target） ---
mapped['target'] = df['target']

# ==================== 4. 极端值处理 ====================
print("\n" + "=" * 60)
print("4. 极端值处理...")

# 申请金额：截断到 1% 和 99% 分位数
q01 = mapped['apply_amount'].quantile(0.01)
q99 = mapped['apply_amount'].quantile(0.99)
mapped['apply_amount'] = mapped['apply_amount'].clip(q01, q99)

# 年龄截断（18-70）
mapped['age'] = mapped['age'].clip(18, 70)

# 信用分确保在300-850内
mapped['credit_score'] = mapped['credit_score'].clip(300, 850)

print(f"申请金额截断: [{q01:.0f}, {q99:.0f}]")
print(f"年龄截断: [18, 70]")
print(f"信用分截断: [300, 850]")

# ==================== 5. 数据质量验证 ====================
print("\n" + "=" * 60)
print("5. 数据质量验证...")
print(f"清洗后样本量: {len(mapped)}")
print(f"目标分布:\n{mapped['target'].value_counts(normalize=True)}")
print(f"缺失值汇总:\n{mapped.isnull().sum()}")

# 检查是否还有缺失
if mapped.isnull().sum().sum() > 0:
    print("警告：仍有缺失值，将用众数/中位数填充")
    for col in mapped.columns:
        if mapped[col].isnull().any():
            if mapped[col].dtype == 'object':
                mapped[col] = mapped[col].fillna('未知')
            else:
                mapped[col] = mapped[col].fillna(mapped[col].median())

# ==================== 6. 保存清洗数据 ====================
print("\n" + "=" * 60)
print("6. 保存清洗数据...")
mapped.to_csv(OUTPUT_PATH, index=False)
print(f"清洗数据已保存至: {OUTPUT_PATH}")

# 保存字段映射报告
with open(MAPPING_REPORT_PATH, 'w') as f:
    f.write("Home Credit → ODS 字段映射报告\n")
    f.write("=" * 40 + "\n")
    f.write(f"原始特征数: {len(df.columns)}\n")
    f.write(f"映射后特征数: {len(mapped.columns)}\n")
    f.write(f"样本量: {len(mapped)}\n")
    f.write("\n映射详情:\n")
    for col in mapped.columns:
        f.write(f"  {col}: 来源字段见脚本注释\n")

print("字段映射报告已保存")
print("\n数据清洗完成！")




