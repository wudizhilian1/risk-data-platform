import os

# 数据量
USER_COUNT = 10000        # 用户画像记录数
APPLY_COUNT = 100000      # 贷款申请记录数

# 业务比例
PASS_RATE = 0.35          # 审批通过率
BAD_RATE_TARGET = 0.06    # 整体逾期率目标（实际由还款逻辑控制）

# 数据输出目录
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data')
os.makedirs(OUTPUT_DIR, exist_ok=True)

# 随机种子（保证结果可重现）
SEED = 42

# 时间范围
DATE_START = '2023-01-01'
DATE_END = '2024-06-30'