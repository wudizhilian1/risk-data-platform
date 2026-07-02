"""
评分卡训练 V2：基于多特征真实数据的评分卡建模
"""
import pandas as pd
import numpy as np
import os
import joblib
import toad
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from scipy.stats import ks_2samp
import warnings
warnings.filterwarnings('ignore')

script_dir = os.path.dirname(os.path.abspath(__file__))
TRAIN_PATH = os.path.join(script_dir, 'data', 'train_v2.csv')
TEST_PATH = os.path.join(script_dir, 'data', 'test_v2.csv')
MODEL_PATH = os.path.join(script_dir, 'scorecard_v2.pkl')
TARGET_COL = 'target'
SEED = 42
BASE_SCORE = 600
BASE_ODDS = 50
PDO = 20
RATE = 2

print("加载数据...")
train = pd.read_csv(TRAIN_PATH)
test = pd.read_csv(TEST_PATH)
feature_cols = [c for c in train.columns if c != TARGET_COL]
X_train = train[feature_cols]
y_train = train[TARGET_COL]
X_test = test[feature_cols]
y_test = test[TARGET_COL]
print(f"特征数: {len(feature_cols)}，训练集: {X_train.shape}")

# 分箱
print("\n分箱...")
combiner = toad.transform.Combiner()
combiner.fit(X_train, y_train, method='chi', min_samples=0.05)
print("分箱边界:")
print(combiner.export())

# WOE 转换
X_train_binned = combiner.transform(X_train)
X_test_binned = combiner.transform(X_test)
transformer = toad.transform.WOETransformer()
transformer.fit(X_train_binned, y_train)
X_train_woe = transformer.transform(X_train_binned)
X_test_woe = transformer.transform(X_test_binned)

# 逻辑回归
lr = LogisticRegression(C=0.1, penalty='l2', solver='liblinear', random_state=SEED)
lr.fit(X_train_woe, y_train)
y_pred_proba = lr.predict_proba(X_test_woe)[:, 1]

# 评分卡
scorecard = toad.scorecard.ScoreCard(
    combiner=combiner, transer=transformer,
    C=0.1, base_score=BASE_SCORE, base_odds=BASE_ODDS,
    pdo=PDO, rate=RATE, random_state=SEED
)
# scorecard.fit(X_train, y_train)
scorecard.fit(X_train_woe, y_train)
# 模型评估
auc = roc_auc_score(y_test, y_pred_proba)
ks_stat, _ = ks_2samp(y_pred_proba[y_test == 0], y_pred_proba[y_test == 1])
print(f"\n评分卡模型评估: AUC={auc:.4f}, KS={ks_stat:.4f}")

# 保存
joblib.dump(scorecard, MODEL_PATH)
print(f"模型已保存至: {MODEL_PATH}")
print("评分卡训练完成！")