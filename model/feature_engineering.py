"""
特征工程脚本：读取建模数据，进行缺失值分析、IV值计算、相关性筛选，
并划分训练集/测试集。
"""
import pandas as pd
import numpy as np
import toad
import os
from sklearn.model_selection import train_test_split

# ==================== 配置 ====================
# 数据文件路径
script_dir = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(script_dir, "data", "credit_model_data.csv")
TRAIN_PATH = os.path.join(script_dir, 'data', 'train.csv')
TEST_PATH = os.path.join(script_dir, 'data', 'test.csv')
SELECTED_FEATURES_PATH = os.path.join(script_dir, 'data', 'selected_features.txt')

# 目标列名
TARGET_COL = 'target'

# 特征筛选阈值
IV_THRESHOLD = 0.02       # IV 值低于此阈值的特征将被剔除
CORR_THRESHOLD = 0.7      # 两两特征相关性高于此阈值时，剔除 IV 较低的那个

# 训练集比例
TRAIN_RATIO = 0.7

# 随机种子
SEED = 42

# ==================== 1. 读取数据 ====================
print("=" * 60)
print("读取数据...")

# 指定列名（Hive导出时默认不包含表头）
COLUMN_NAMES = [
    'apply_id', 'user_id', 'apply_amount', 'apply_term', 'apply_purpose',
    'channel', 'result',
    'age', 'gender', 'education', 'marital_status', 'occupation',
    'income_level', 'credit_score',
    'target'
]

# 读取数据：若CSV有表头则自动使用，否则用上面定义的列名覆盖
try:
    df = pd.read_csv(DATA_PATH, sep=',', encoding='utf-8')
    # 如果第一行是数据行（非表头），则列名为默认数字，此时需要手动指定
    if df.columns[0] != COLUMN_NAMES[0]:
        print("检测到CSV无表头，使用预定义列名。")
        df = pd.read_csv(DATA_PATH, sep=',', encoding='utf-8', names=COLUMN_NAMES, header=None)
    else:
        print("CSV包含表头，直接使用。")
except UnicodeDecodeError:
    # 尝试其他编码
    df = pd.read_csv(DATA_PATH, sep=',', encoding='gbk')
    if df.columns[0] != COLUMN_NAMES[0]:
        df = pd.read_csv(DATA_PATH, sep=',', encoding='gbk', names=COLUMN_NAMES, header=None)

print(f"原始数据形状: {df.shape}")
print("前5行预览:")
print(df.head())

# ==================== 2. 数据初步检查 ====================
print("\n" + "=" * 60)
print("缺失值统计:")
missing = df.isnull().sum()
missing_pct = (missing / len(df)) * 100
missing_df = pd.DataFrame({'缺失数量': missing, '缺失比例(%)': missing_pct})
print(missing_df[missing_df['缺失数量'] > 0])

# 若target缺失，删除对应行
if df[TARGET_COL].isnull().sum() > 0:
    print(f"target 缺失 {df[TARGET_COL].isnull().sum()} 行，将删除。")
    df = df.dropna(subset=[TARGET_COL])

# 确保 target 是整数
df[TARGET_COL] = df[TARGET_COL].astype(int)

# 将 apply_id 和 user_id 作为标识列暂时保留，后续建模时不参与特征
id_cols = ['apply_id', 'user_id']

# ==================== 3. IV 值计算 ====================
print("\n" + "=" * 60)
print("计算 IV 值...")

# 特征列（排除标识列和目标列）
exclude_cols = id_cols + [TARGET_COL] + ['result']
feature_cols = [col for col in df.columns if col not in exclude_cols]
# feature_cols = [col for col in df.columns if col not in id_cols + [TARGET_COL]]
X = df[feature_cols]
y = df[TARGET_COL]

# 使用 toad 计算 IV
# detector = toad.detector(X, y)
# iv_df = detector.iv()
iv_df = toad.quality(X, y)['iv'].sort_values(ascending=False)
print("IV 值排名前 15 的特征:")
print(iv_df.head(15))

# 筛选 IV > 阈值
#high_iv_features = iv_df[iv_df['iv'] > IV_THRESHOLD].index.tolist()
high_iv_features = iv_df[iv_df > IV_THRESHOLD].index.tolist()
print(f"\nIV > {IV_THRESHOLD} 的特征数: {len(high_iv_features)}")
print("保留特征:", high_iv_features)

# 提取这些特征
X_selected = X[high_iv_features]

# ==================== 4. 相关性筛选 ====================
print("\n" + "=" * 60)
print("计算特征间相关性，剔除高相关特征...")

# 使用 toad 的 selection.select 函数进行相关性筛选
# 替换原selected_feature_list相关代码
try:
    selected_feature_list, drop_list = toad.selection.select(
        X_selected,y,
        empty=0.9, iv=IV_THRESHOLD,corr=CORR_THRESHOLD,
        return_drop=True
    )
    # 强制转为字符串列表（关键修复）
    selected_feature_list = list(selected_feature_list)
    print(f"最终保留的特征数: {len(selected_feature_list)}")
    print("剔除的特征:", drop_list if drop_list else "无")
except Exception as e:
    # 异常分支也同步修复
    print(f"toad.selection.select 执行失败: {e}")
    print("改为手动计算相关矩阵并剔除高相关特征...")
    corr_matrix = X_selected.corr().abs()
    upper = corr_matrix.where(np.triu(np.ones(corr_matrix.shape), k=1).astype(bool))
    to_drop = [column for column in upper.columns if any(upper[column] > CORR_THRESHOLD)]

    drop_final = []
    for col in to_drop:
        high_corr_cols = list(upper.index[upper[col] > CORR_THRESHOLD])
        # 修复IV值索引取值（原代码iv_df.loc[col, 'iv']错误，iv_df是Series）
        if col in iv_df.index and high_corr_cols[0] in iv_df.index:
            if iv_df[col] < iv_df[high_corr_cols[0]]:  # 原代码iv_df.loc[col, 'iv']改为iv_df[col]
                drop_final.append(col)
    selected_feature_list = [f for f in high_iv_features if f not in drop_final]
    print(f"最终保留的特征数: {len(selected_feature_list)}")
    print("剔除的特征:", drop_final)

# ==================== 5. 数据集划分 ====================
print("\n" + "=" * 60)
print("划分训练集与测试集...")

# 构建最终数据集
final_features = selected_feature_list
X_final = df[final_features]
y_final = df[TARGET_COL]

X_train, X_test, y_train, y_test = train_test_split(
    X_final, y_final,
    test_size=1 - TRAIN_RATIO,
    random_state=SEED,
    stratify=y_final
)

print(f"训练集形状: X_train={X_train.shape}, y_train={y_train.shape}")
print(f"测试集形状: X_test={X_test.shape}, y_test={y_test.shape}")
print(f"训练集目标分布:\n{y_train.value_counts(normalize=True)}")
print(f"测试集目标分布:\n{y_test.value_counts(normalize=True)}")

# ==================== 6. 保存数据 ====================
print("\n" + "=" * 60)
print("保存处理后数据...")

# 保存训练集和测试集（包含标识列以便后续分析，但训练时不使用）

# 修正2：自动创建目标目录（如果不存在）
# 提取训练集路径的目录部分
train_dir = os.path.dirname(TRAIN_PATH)
if not os.path.exists(train_dir):
    os.makedirs(train_dir)
    print(f"创建目录: {train_dir}")

train_full = df.loc[X_train.index].copy()
test_full = df.loc[X_test.index].copy()

train_full.to_csv(TRAIN_PATH, index=False)
test_full.to_csv(TEST_PATH, index=False)
print(f"训练集已保存至: {TRAIN_PATH}")
print(f"测试集已保存至: {TEST_PATH}")
# 保存筛选后的特征列表（同样确保目录存在）
feat_dir = os.path.dirname(SELECTED_FEATURES_PATH)
if not os.path.exists(feat_dir):
    os.makedirs(feat_dir)
# 保存筛选后的特征列表
with open(SELECTED_FEATURES_PATH, 'w') as f:
    f.write('\n'.join(final_features))
print(f"最终特征列表已保存至: {SELECTED_FEATURES_PATH}")

print("\n特征工程完成！")