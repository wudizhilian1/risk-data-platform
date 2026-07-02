import pandas as pd

import os
script_dir = os.path.dirname(os.path.abspath(__file__))
TRAIN_PATH = os.path.join(script_dir, 'data', 'train.csv')
df = pd.read_csv(TRAIN_PATH)
print(df.shape)
print(df.head())
print(df['target'].value_counts())  # 正样本约 8%
print(df.dtypes)