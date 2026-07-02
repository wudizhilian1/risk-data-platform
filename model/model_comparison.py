"""
机器学习模型对比脚本：对比逻辑回归、决策树、随机森林、XGBoost。
"""
import pandas as pd
import numpy as np
import os
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier
from sklearn.metrics import roc_auc_score, f1_score, accuracy_score
from scipy.stats import ks_2samp
import warnings
warnings.filterwarnings('ignore')

# ==================== 配置 ====================
script_dir = os.path.dirname(os.path.abspath(__file__))
# TRAIN_PATH = os.path.join(script_dir, 'data', 'train.csv')
# TEST_PATH = os.path.join(script_dir, 'data', 'test.csv')
TRAIN_PATH = os.path.join(script_dir, 'data', 'train_v2.csv')
TEST_PATH = os.path.join(script_dir, 'data', 'test_v2.csv')
TARGET_COL = 'target'
SEED = 42

# 排除列
EXCLUDE_COLS = ['apply_id', 'user_id', 'result', TARGET_COL]

# ==================== 1. 加载数据 ====================
print("加载数据...")
train = pd.read_csv(TRAIN_PATH)
test = pd.read_csv(TEST_PATH)

# 使用全部特征（除排除列外）
feature_cols = [col for col in train.columns if col not in EXCLUDE_COLS]

print(f"使用的特征（{len(feature_cols)}个）: {feature_cols}")

X_train = train[feature_cols]
y_train = train[TARGET_COL]
X_test = test[feature_cols]
y_test = test[TARGET_COL]

# 对于非数值特征进行 one-hot 编码（树模型可以处理，逻辑回归需要哑变量）
# 简单处理：对类别型特征做 label encoding 或 one-hot，这里为了简单，使用 one-hot
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline

# 区分类别和数值列
cat_cols = X_train.select_dtypes(['object']).columns.tolist()
num_cols = [c for c in X_train.columns if c not in cat_cols]

preprocessor = ColumnTransformer([
    ('num', 'passthrough', num_cols),
    ('cat', OneHotEncoder(handle_unknown='ignore'), cat_cols)
])
#定义模型
model = {
    'Logistic Regression': LogisticRegression(max_iter=1000, random_state=SEED),
    'Decision Tree': DecisionTreeClassifier(random_state=SEED, max_depth=5),
    'Random Forest': RandomForestClassifier(n_estimators=100 ,random_state=SEED),
    #'XGBoost': XGBClassifier(n_estimators=100 ,random_state=SEED, eval_metric='logloss')
    'XGBoost': XGBClassifier(
        n_estimators=100,
        random_state=SEED,
        eval_metric='logloss',
        scale_pos_weight=11  # 正负样本比例 = 282686/24825 ≈ 11.4
    )
}
# ==================== 2. 训练与评估 ====================
results = []
for name, model in model.items():
    print(f"\n训练 {name}...")
    # 对逻辑回归，需要进行预处理；树模型可以不用one-hot，但这里统一处理
    if name == 'Logistic Regression':
    # 需添加标准化，但简单起见，直接对 one-hot 后数据训练
        pipe = Pipeline([
            ('prep', preprocessor),
            ('clf', model)
        ])
        pipe.fit(X_train, y_train)
    # 这里拿到的是一系列 0.3x 的概率值
        y_pred_proba = pipe.predict_proba(X_test)[:, 1]
    # 这里 sklearn 内部用 0.5 一刀切，导致全部判为 0
    #     y_pred = pipe.predict(X_test)
        threshold = 0.15
        y_pred = (y_pred_proba >= threshold).astype(int)
    else:
        # 树模型需要编码吗？XGBoost 需要数值特征，所以也进行 one-hot
        # 但决策树等可以处理类别特征？这里为了统一，同样使用 pipeline
        pipe = Pipeline([
            ('prep', preprocessor),
            ('clf', model)
        ])
        pipe.fit(X_train, y_train)
        y_pred_proba = pipe.predict_proba(X_test)[:, 1]
        y_pred = pipe.predict(X_test)
    auc = roc_auc_score(y_test, y_pred_proba)
    ks_stat, _ = ks_2samp(y_pred_proba[y_test == 0], y_pred_proba[y_test == 1])
    f1 = f1_score(y_test, y_pred)
    acc = accuracy_score(y_test, y_pred)

    results.append({
        'Model': name,
        'AUC': auc,
        'KS': ks_stat,
        'F1': f1,
        'Accuracy': acc
    })
    print(f"  AUC: {auc:.4f}, KS: {ks_stat:.4f}, F1: {f1:.4f}, Acc: {acc:.4f}")
# ==================== 3. 输出对比表 ====================
print("\n====== 模型对比汇总 ======")
results_df = pd.DataFrame(results)
print(results_df.to_string(index=False))

# 保存结果
results_df.to_csv(os.path.join(script_dir, 'data', 'model_comparison.csv'), index=False)
print("结果已保存至 model/data/model_comparison.csv")
