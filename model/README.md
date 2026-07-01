# 风控评分卡建模

本目录包含从 Hive 数仓中提取数据、特征工程、评分卡训练到机器学习模型对比的完整流程。

## 目录结构

- `feature_engineering.py`：数据读取、IV计算、特征筛选、训练集/测试集划分
- `scorecard_train.py`：使用 Toad 训练评分卡模型（开发中）
- `model_comparison.py`：对比 XGBoost、逻辑回归、随机森林等模型（开发中）
- `data/`：存放中间数据文件
  - `credit_model_data.csv`：从 Hive 导出的原始建模数据
  - `train.csv`、`test.csv`：划分后的训练/测试集
  - `selected_features.txt`：最终入模特征列表

## 数据来源

建模主表通过以下 SQL 从 Hive 数仓中导出（示例）：

```sql
INSERT OVERWRITE LOCAL DIRECTORY '/tmp/model_data'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
SELECT
    a.apply_id, a.user_id, a.apply_amount, a.apply_term, a.apply_purpose,
    a.channel, a.result,
    u.age, u.gender, u.education, u.marital_status, u.occupation,
    u.income_level, u.credit_score,
    CASE WHEN r.overdue_days > 0 THEN 1 ELSE 0 END AS target
FROM dwd_loan_apply a
JOIN dwd_user_profile u ON a.user_id = u.user_id
LEFT JOIN dwd_repayment r ON a.apply_id = r.apply_id AND r.period_no = 1
WHERE a.data_quality = 1 AND u.credit_score IS NOT NULL;