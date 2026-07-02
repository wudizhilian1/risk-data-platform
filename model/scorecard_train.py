import pandas as pd
import numpy as np
import os
import joblib
import toad
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, classification_report
from scipy.stats import ks_2samp

# ==================== 配置 ====================
script_dir = os.path.dirname(os.path.abspath(__file__))
TRAIN_PATH = os.path.join(script_dir, 'data', 'train.csv')
TEST_PATH = os.path.join(script_dir, 'data', 'test.csv')
MODEL_PATH = os.path.join(script_dir, 'scorecard.pkl')
REPORT_PATH = os.path.join(script_dir, '..', 'docs', '模型评估报告.md')

TARGET_COL = 'target'
FEATURE = 'credit_score'  # 单特征建模
SEED = 42

# 评分卡参数
BASE_SCORE = 600
BASE_ODDS = 50   # 好坏比
PDO = 20
RATE = 2

# ==================== 1. 加载数据 ====================
print("加载数据...")
train = pd.read_csv(TRAIN_PATH)
test = pd.read_csv(TEST_PATH)

# 确保只使用特征和目标
X_train = train[[FEATURE]].copy()
y_train = train[TARGET_COL].copy()
X_test = test[[FEATURE]].copy()
y_test = test[TARGET_COL].copy()

print(f"训练集: {X_train.shape}, 测试集: {X_test.shape}")

# ==================== 2. 分箱 ====================
print("\n进行分箱...")
# 初始化 Combiner，对数值特征自动分箱
combiner = toad.transform.Combiner()
combiner.fit(X_train, y_train, method = 'chi', min_samples = 0.05, n_bins = None)
# 查看分箱边界
print("分箱边界:")
print(combiner.export())

# 转换训练集和测试集
X_train_binned = combiner.transform(X_train)
X_test_binned = combiner.transform(X_test)

# ==================== 3. WOE 转换 ====================
print("\n进行 WOE 转换...")
transformer = toad.transform.WOETransformer()
transformer.fit(X_train_binned, y_train)

X_train_woe = transformer.transform(X_train_binned)
X_test_woe = transformer.transform(X_test_binned)

print("WOE 值映射:")
for col in X_train_woe.columns:
    print(f"  {col}:")
    # 获取该特征每个bin的WOE值
    bins = transformer.export()[col]
    for bin_label ,woe_val in bins.items():
        print(f"    {bin_label}: {woe_val:.4f}")
# ==================== 4. 训练逻辑回归 ====================
print("\n训练逻辑回归模型...")
lr = LogisticRegression(C=0.1, penalty='l2', solver='liblinear', random_state=SEED)
lr.fit(X_train, y_train)

#预测数据
y_pred_proba = lr.predict_proba(X_test_woe)[:,1]
# ==================== 5. 建立评分卡 ====================
print("\n构建评分卡...")
scorecard = toad.scorecard.ScoreCard(
    combiner=combiner,
    transer=transformer,
    C=0.1,
    base_score=BASE_SCORE,
    base_odds=BASE_ODDS,
    pdo=PDO,
    rate=RATE,
    random_state=SEED
)
scorecard.fit(X_train, y_train)
# 生成评分卡表
print("\n评分卡详细表:")
score_table = scorecard.export(to_frame=True)
print(score_table)

# 预测分数
scores = scorecard.predict(X_test)
print(f"评分范围: {scores.min():.2f} ~ {scores.max():.2f}")
print(f"评分均值: {scores.mean():.2f}")

# ==================== 6. 模型评估 ====================
print("\n模型评估:")
auc = roc_auc_score(y_test, y_pred_proba)
print(f"AUC: {auc:.4f}")

#ks
ks_stat , p_value = ks_2samp(y_pred_proba[y_test == 0], y_pred_proba[y_test == 1])
print(f"KS: {ks_stat:.4f}")

# 按评分分层查看坏账率
df_test = test.copy()
df_test['score'] = scores
score_bins = [300, 550, 600, 650, 700, 850]
labels = ['300-550', '550-600', '600-650', '650-700', '700-850']
df_test['score_bin'] = pd.cut(df_test['score'], bins=score_bins, labels=labels, right=False)
print(df_test.groupby('score_bin', observed=False)[TARGET_COL].agg(['count', 'sum', 'mean']))

# ==================== 7. 保存模型 ====================
print(f"\n保存模型到 {MODEL_PATH}")
joblib.dump(scorecard, MODEL_PATH)

print("评分卡训练完成。")