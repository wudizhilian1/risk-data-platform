"""
特征工程 V2：基于 Home Credit 真实数据的特征筛选与数据集划分
"""
import pandas as pd
import numpy as np
import toad
import os
from sklearn.model_selection import train_test_split
import warnings

warnings.filterwarnings('ignore')

# ==================== 配置 ====================
script_dir = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(script_dir, 'data', 'home_credit_cleaned.csv')
TRAIN_PATH = os.path.join(script_dir, 'data', 'train_v2.csv')
TEST_PATH = os.path.join(script_dir, 'data', 'test_v2.csv')
SELECTED_FEATURES_PATH = os.path.join(script_dir, 'data', 'selected_features_v2.txt')

TARGET_COL = 'target'
SEED = 42
TRAIN_RATIO = 0.7
IV_THRESHOLD = 0.02
CORR_THRESHOLD = 0.7

# ==================== 1. 读取数据 ====================
print("=" * 60)
print("读取清洗后的数据...")
df = pd.read_csv(DATA_PATH)
print(f"数据形状: {df.shape}")

# ==================== 2. 选取有效特征 ====================
# 排除标识列、无信息列、目标列
exclude_cols = [
    'apply_id', 'user_id', 'reg_time', 'apply_time',
    'device_id', 'ip_address', 'channel', 'result', 'refuse_reason',
    'apply_purpose', 'apply_term', 'id_province', 'id_city',
    'name',  # 可能没有
    TARGET_COL
]
# 只保留实际存在的列
exclude_cols = [c for c in exclude_cols if c in df.columns]
feature_cols = [c for c in df.columns if c not in exclude_cols]
print(f"候选特征 ({len(feature_cols)}): {feature_cols}")

X = df[feature_cols]
y = df[TARGET_COL]
# ==================== 3. IV 值计算 ====================
print("\n计算 IV 值...")
iv_df = toad.quality(X, y)['iv'].sort_values(ascending=False)
print("IV 值排名前 20:")
print(iv_df.head(20))
# 筛选 IV > 阈值
high_iv_features = iv_df[iv_df > IV_THRESHOLD].index.tolist()
print(f"\nIV > {IV_THRESHOLD} 的特征数: {len(high_iv_features)}")
print("保留特征:", high_iv_features)
X_selected = X[high_iv_features]
# ==================== 4. 相关性筛选 ====================
print("\n进行相关性筛选...")
try:
    selected_features, drop_list = toad.selection.select(X_selected, y, empty=0.9, iv=IV_THRESHOLD, corr=CORR_THRESHOLD, return_drop=True)
    selected_features = list(selected_features)
    print(f"最终保留特征数: {len(selected_features)}")
    print("剔除特征:", drop_list if drop_list else "无")
except Exception as e:
    print(f"自动筛选失败: {e}，使用全部 IV 筛选后的特征")
    selected_features = high_iv_features
# ==================== 5. 划分数据集 ====================
print("\n划分训练集/测试集...")
X_final = X[selected_features]
y_final = y

X_train, X_test, y_train, y_test = train_test_split(
    X_final, y_final,
    test_size=1-TRAIN_RATIO,
    random_state=SEED,
    stratify=y_final
)

print(f"训练集: {X_train.shape}, 测试集: {X_test.shape}")
print("训练集目标分布:")
print(y_train.value_counts(normalize=True))

# 保存
train_df = pd.concat([X_train, y_train], axis=1)
test_df = pd.concat([X_test, y_test], axis=1)
train_df.to_csv(TRAIN_PATH, index=False)
test_df.to_csv(TEST_PATH, index=False)

with open(SELECTED_FEATURES_PATH, 'w') as f:
    f.write('\n'.join(selected_features))

print(f"训练集已保存至: {TRAIN_PATH}")
print(f"测试集已保存至: {TEST_PATH}")
print(f"特征列表已保存至: {SELECTED_FEATURES_PATH}")
print("特征工程 V2 完成！")

