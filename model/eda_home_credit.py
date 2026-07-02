"""
Home Credit Default Risk 数据集探索性分析 (EDA)
基于完整 122 列特征进行全面数据探索
"""
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import os
import warnings
warnings.filterwarnings('ignore')

# ==================== 配置 ====================
script_dir = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(script_dir, 'data', 'application_train.csv')
OUTPUT_DIR = os.path.join(script_dir, '..', 'images', 'eda')
os.makedirs(OUTPUT_DIR, exist_ok=True)

# 设置绘图风格
sns.set_style('whitegrid')
plt.rcParams['figure.dpi'] = 100

# ==================== 1. 数据加载 ====================
print("=" * 60)
print("1. 加载数据...")
df = pd.read_csv(DATA_PATH)

# 统一列名为小写，便于处理（实际 CSV 中可能大小写不一致）
df.columns = [c.lower() for c in df.columns]

print(f"总样本数: {len(df)}, 特征数: {len(df.columns)}")
print(f"内存占用: {df.memory_usage(deep=True).sum() / 1024**2:.2f} MB")

# ==================== 2. 数据结构概览 ====================
print("\n" + "=" * 60)
print("2. 数据类型分布...")
dtype_dist = df.dtypes.value_counts()
print(dtype_dist)

# 标识列（唯一标识符）
id_cols = ['sk_id_curr']
# 目标列
target_col = 'target'

# ==================== 3. 目标变量分析 ====================
print("\n" + "=" * 60)
print("3. 目标变量 (TARGET) 分析...")
target_counts = df[target_col].value_counts()
target_pct = df[target_col].value_counts(normalize=True) * 100
print(f"  正常还款 (0): {target_counts[0]} ({target_pct[0]:.2f}%)")
print(f"  逾期 (1):     {target_counts[1]} ({target_pct[1]:.2f}%)")

plt.figure(figsize=(6, 4))
ax = sns.countplot(x=df[target_col], palette=['green', 'red'])
plt.title('Target Distribution (0 = Good, 1 = Bad)')
plt.xlabel('Target')
plt.ylabel('Count')
for p in ax.patches:
    ax.annotate(f'{p.get_height():,}\n({p.get_height()/len(df)*100:.1f}%)',
                (p.get_x() + p.get_width()/2., p.get_height()),
                ha='center', va='bottom')
plt.tight_layout()
plt.savefig(os.path.join(OUTPUT_DIR, 'target_distribution.png'))
plt.close()
print("  图表已保存")

# ==================== 4. 特征分类 ====================
print("\n" + "=" * 60)
print("4. 特征分类...")

# 排除标识列和目标列
feature_cols = [c for c in df.columns if c not in id_cols + [target_col]]

# 数值型特征（int64, float64）
num_cols = df[feature_cols].select_dtypes(include=['int64', 'float64']).columns.tolist()
# 类别型特征（object 或 category）
cat_cols = df[feature_cols].select_dtypes(include=['object', 'category']).columns.tolist()

print(f"  数值型特征: {len(num_cols)} 个")
print(f"  类别型特征: {len(cat_cols)} 个")
print(f"  特征总数（去除标识列）: {len(num_cols) + len(cat_cols)}")

# ==================== 5. 核心数值特征分析 ====================
print("\n" + "=" * 60)
print("5. 核心数值特征分析...")

# 选取业务上最重要的数值特征（匹配国内信贷场景）
key_num_features = [
    'amt_credit',          # 贷款金额
    'amt_income_total',    # 年收入
    'amt_annuity',         # 年金
    'amt_goods_price',     # 商品价格
    'cnt_children',        # 子女数量
    'cnt_fam_members',     # 家庭成员数
    'days_birth',          # 出生天数（转为年龄）
    'days_employed',       # 工作天数
    'days_registration',   # 注册天数
    'ext_source_1',        # 外部信用评分1
    'ext_source_2',        # 外部信用评分2
    'ext_source_3',        # 外部信用评分3
    'own_car_age',         # 车龄
    'region_population_relative', # 地区人口密度
    'obs_30_cnt_social_circle',   # 社交圈观察30天逾期人数
    'def_30_cnt_social_circle',   # 社交圈逾期30天人数
    'obs_60_cnt_social_circle',
    'def_60_cnt_social_circle',
    'days_last_phone_change',     # 上次电话变更天数
]

# 过滤出实际存在的特征
key_num_features = [f for f in key_num_features if f in num_cols]

# 描述统计
print("\n核心数值特征描述统计:")
print(df[key_num_features].describe().round(2))

# 绘制直方图（多子图）
n_rows = (len(key_num_features) + 3) // 4
fig, axes = plt.subplots(n_rows, 4, figsize=(16, n_rows * 3))
axes = axes.flatten()
for i, feat in enumerate(key_num_features):
    ax = axes[i]
    # 过滤极端值
    q99 = df[feat].quantile(0.99)
    data = df[df[feat] <= q99][feat]
    ax.hist(data, bins=30, color='steelblue', edgecolor='white')
    ax.set_title(feat, fontsize=9)
    ax.tick_params(labelsize=7)
# 隐藏多余子图
for j in range(i+1, len(axes)):
    axes[j].set_visible(False)
plt.tight_layout()
plt.savefig(os.path.join(OUTPUT_DIR, 'key_numerical_hist.png'))
plt.close()
print("  直方图已保存")

# 年龄特殊处理
if 'days_birth' in df.columns:
    df['age'] = (-df['days_birth'] / 365.25).astype(int)
    plt.figure(figsize=(8, 4))
    df['age'].hist(bins=30, color='teal', edgecolor='white')
    plt.title('Age Distribution')
    plt.xlabel('Age (years)')
    plt.ylabel('Frequency')
    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, 'age_distribution.png'))
    plt.close()
    print("  年龄分布图已保存")

# 外部信用评分分析
ext_cols = ['ext_source_1', 'ext_source_2', 'ext_source_3']
for col in ext_cols:
    if col in df.columns:
        plt.figure(figsize=(8, 4))
        plt.hist(df[col].dropna(), bins=40, color='coral', edgecolor='white')
        plt.title(f'{col} Distribution')
        plt.xlabel(col)
        plt.ylabel('Frequency')
        plt.tight_layout()
        plt.savefig(os.path.join(OUTPUT_DIR, f'{col}_dist.png'))
        plt.close()
        print(f"  {col} 分布图已保存")

# ==================== 6. 核心类别特征分析 ====================
print("\n" + "=" * 60)
print("6. 核心类别特征分析...")

key_cat_features = [
    'name_contract_type',    # 贷款类型
    'code_gender',           # 性别
    'flag_own_car',          # 有车
    'flag_own_realty',       # 有房产
    'name_type_suite',       # 申请陪同类型
    'name_income_type',      # 收入类型
    'name_education_type',   # 教育水平
    'name_family_status',    # 家庭状态
    'name_housing_type',     # 住房类型
    'occupation_type',       # 职业类型
    'organization_type',     # 组织类型
    'weekday_appr_process_start', # 申请开始星期
    'flag_emp_phone',        # 有工作电话
    'flag_work_phone',       # 有单位电话
    'flag_cont_mobile',      # 有联系手机
    'flag_email',            # 有邮箱
]

key_cat_features = [f for f in key_cat_features if f in cat_cols]

# 各类别特征的频数与逾期率
for feat in key_cat_features:
    if feat not in df.columns:
        continue
    plt.figure(figsize=(12, 5))

    # 左图：频数
    plt.subplot(1, 2, 1)
    order = df[feat].value_counts().index
    sns.countplot(y=df[feat], order=order, palette='viridis')
    plt.title(f'{feat} - Count')
    plt.xlabel('Count')
    plt.ylabel('')

    # 右图：逾期率
    plt.subplot(1, 2, 2)
    bad_rate = df.groupby(feat)[target_col].mean().sort_values(ascending=False)
    bad_rate.plot(kind='barh', color='tomato')
    plt.title(f'{feat} - Bad Rate')
    plt.xlabel('Bad Rate')
    plt.ylabel('')

    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, f'{feat}_analysis.png'))
    plt.close()
print("  核心类别特征图表已保存")

# ==================== 7. 缺失值全面统计 ====================
print("\n" + "=" * 60)
print("7. 缺失值统计...")
missing = df.isnull().sum()
missing_pct = (missing / len(df)) * 100
missing_df = pd.DataFrame({
    'feature': missing.index,
    'missing_count': missing.values,
    'missing_pct': missing_pct.values
})
missing_df = missing_df[missing_df['missing_count'] > 0].sort_values('missing_pct', ascending=False)

print(f"有缺失值的特征数: {len(missing_df)}")
print(f"缺失率最高的 20 个特征:")
print(missing_df.head(20).to_string(index=False))

# 保存缺失值报告
missing_df.to_csv(os.path.join(script_dir, 'data', 'missing_values.csv'), index=False)
print("  缺失值报告已保存至 model/data/missing_values.csv")

# 绘制缺失率分布
plt.figure(figsize=(10, 6))
missing_df['missing_pct'].hist(bins=50, color='purple', edgecolor='white')
plt.title('Missing Value Percentage Distribution')
plt.xlabel('Missing Percentage (%)')
plt.ylabel('Number of Features')
plt.tight_layout()
plt.savefig(os.path.join(OUTPUT_DIR, 'missing_pct_dist.png'))
plt.close()

# ==================== 8. 数值特征与目标的关系（箱线图） ====================
print("\n" + "=" * 60)
print("8. 数值特征与目标关系...")
# 选取少量核心特征展示
plot_cols = ['amt_credit', 'amt_income_total', 'age', 'ext_source_2']
plot_cols = [c for c in plot_cols if c in df.columns]

fig, axes = plt.subplots(2, 2, figsize=(12, 8))
axes = axes.flatten()
for i, col in enumerate(plot_cols):
    # 去除极端值
    q99 = df[col].quantile(0.99)
    tmp = df[df[col] <= q99]
    sns.boxplot(x=target_col, y=col, data=tmp, ax=axes[i], palette='Set2')
    axes[i].set_title(f'{col} by Target')
plt.tight_layout()
plt.savefig(os.path.join(OUTPUT_DIR, 'num_vs_target.png'))
plt.close()
print("  箱线图已保存")

# ==================== 9. EDA 总结 ====================
print("\n" + "=" * 60)
print("9. EDA 总结")
print(f"  总样本数: {len(df):,}")
print(f"  特征总数: {len(df.columns)}")
print(f"  逾期率: {target_pct[1]:.2f}%")
print(f"  有缺失的特征数: {len(missing_df)}")
print(f"  数值型特征: {len(num_cols)}")
print(f"  类别型特征: {len(cat_cols)}")
print(f"  所有图表已保存至: {OUTPUT_DIR}")
print("\nEDA 完成！")