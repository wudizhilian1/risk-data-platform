import pandas as pd
import numpy as np
from faker import Faker
import random
from datetime import datetime, timedelta
import config as cfg
#初始化
fake = Faker('zh_CN')
random.seed(cfg.SEED)
np.random.seed(cfg.SEED)

# 工具函数
def credit_score_curve(score):
    """
    根据信用分计算通过概率（S型曲线）
    """
    return 1 / (1 + np.exp(-(score - 650) / 100))
def overdue_prob_by_score(score):
    """
    根据信用分计算单期逾期概率
    """
    if score > 700:
        return 0.02
    elif score > 600:
        return 0.05
    elif score > 550:
        return 0.10
    else:
        return 0.15
#用户画像生成
def generate_users(n):
    users = []
    for i in range(1, n + 1):
        uid = f'USR_{i:07d}'
        # 人口统计学分布
        gender = random.choices(['M', 'F'], weights=[0.55, 0.45])[0]
        age = int(np.clip(np.random.normal(35, 10), 18, 65))
        education = random.choices(
            ['高中及以下', '大专', '本科', '硕士', '博士'],
            weights=[0.25, 0.30, 0.35, 0.08, 0.02]
        )[0]
        marital = random.choices(['未婚', '已婚', '离异'], weights=[0.25, 0.65, 0.10])[0]
        occupation = random.choices(
            ['白领', '蓝领', '公务员/事业单位', '自由职业', '退休', '学生'],
            weights=[0.40, 0.25, 0.10, 0.15, 0.05, 0.05]
        )[0]
        income_level = random.choices(
            ['L1(0-5k)', 'L2(5-10k)', 'L3(10-20k)', 'L4(20k+)'],
            weights=[0.20, 0.40, 0.30, 0.10]
        )[0]
        # 信用分：正态分布，区间300-850
        credit_score = int(np.clip(np.random.normal(620, 90), 300, 850))
        users.append({
            'user_id': uid,
            'name': fake.name(),
            'gender': gender,
            'age': age,
            'id_province': fake.province(),
            'id_city': fake.city(),
            'education': education,
            'marital_status': marital,
            'occupation': occupation,
            'income_level': income_level,
            'credit_score': credit_score,
            'reg_time': fake.date_time_between(start_date='-2y', end_date='now')
        })
    return pd.DataFrame(users)
# 贷款申请生成
def generate_applications(users_df, n):
    applications = []
    user_ids = users_df['user_id'].tolist()
    credit_scores = dict(zip(users_df['user_id'], users_df['credit_score']))
    for i in range(1, n + 1):
        app_id = f'APP_{i:08d}'
        uid = random.choice(user_ids)
        score = credit_scores[uid]
        # 申请时间在用户注册之后取一年内随机
        reg_time_series = users_df.loc[users_df['user_id'] == uid]['reg_time']
        reg_time = reg_time_series.iloc[0]  # 取第一个值
        # 处理numpy datetime64转datetime
        if isinstance(reg_time, np.datetime64):
            reg_time = pd.to_datetime(reg_time).to_pydatetime()
        end_date = datetime.now()
        apply_dt = fake.date_time_between(start_date=reg_time, end_date=end_date)
        # 申请金额：500-20000 之间随机，整数
        amount = round(np.random.lognormal(mean=0.9, sigma=0.8))
        amount = max(500, min(200000, amount))
        # 期限
        term = random.choices([3, 6, 12, 24], weights=[0.10, 0.40, 0.35, 0.15])[0]
        purpose = random.choices(
            ['消费', '教育', '医疗', '装修', '旅游', '其他'],
            weights=[0.30, 0.15, 0.10, 0.20, 0.15, 0.10]
        )[0]
        channel = random.choices(['APP', 'H5', 'PC', '线下门店'], weights=[0.55, 0.20, 0.15, 0.10])[0]
        device_id = fake.md5()
        ip = fake.ipv4()
        # 审批结果：基于信用分概率
        pass_prob = credit_score_curve(score)
        result = '通过' if random.random() < pass_prob else '拒绝'
        refuse_reason = ''
        if result == '拒绝':
            reasons_pool = ['收入不足', '信用评分过低', '多头借贷风险', '疑似欺诈', '资料不全']
            refuse_reason = random.choice(reasons_pool)
        applications.append({
            'apply_id': app_id,
            'user_id': uid,
            'apply_time': apply_dt,
            'apply_amount': amount,
            'apply_term': term,
            'apply_purpose': purpose,
            'device_id': device_id,
            'ip_address': ip,
            'channel': channel,
            'result': result,
            'refuse_reason': refuse_reason
        })
    return pd.DataFrame(applications)
#还款记录生成
def generate_repayments(apply_df, users_df):
    """
    仅对审批通过的申请生成还款计划
    """
    passed = apply_df[apply_df['result'] == '通过'].copy()
    credit_dict = dict(zip(users_df['user_id'], users_df['credit_score']))
    records = []
    r_id = 1
    for _, row in passed.iterrows():
        user_id = row['user_id']
        app_id = row['apply_id']
        term = row['apply_term']
        amount = row['apply_amount']
        apply_time = row['apply_time']
        score = credit_dict.get(user_id, 600)

        # 放款日期为申请日 + 2天（工作日简化）
        loan_date = apply_time + timedelta(days=2)
        # 每期应还本金（简单等额本息，利率5%）
        rate = 0.05 / 12
        monthly_pay = round((amount * rate * (1 + rate) ** term) / ((1 + rate) ** term - 1), 2)
        for period in range(1, term + 1):
            due_date = loan_date + timedelta(days=30 * period)
            #是否逾期
            is_bad = random.random() < overdue_prob_by_score(score)
            if is_bad:
                overdue_days = random.choices(
                    [5, 15, 30, 60, 90],
                    weights=[0.30, 0.30, 0.20, 0.15, 0.05]
                )[0]
                repay_date = due_date + timedelta(days=overdue_days)
                actual_pay = monthly_pay  # 最终还了
            else:
                overdue_days = 0
                repay_date = due_date - timedelta(days=random.randint(0, 3)) #提前或者当天还

                actual_pay = monthly_pay
            records.append({
                'repay_id': f'REP_{r_id:010d}',
                'apply_id': app_id,
                'user_id': user_id,
                'loan_date': loan_date.strftime('%Y-%m-%d'),
                'period_no': period,
                'due_date': due_date.strftime('%Y-%m-%d'),
                'repay_date': repay_date.strftime('%Y-%m-%d'),
                'due_amount': monthly_pay,
                'repay_amount': actual_pay,
                'overdue_days': overdue_days
            })
            r_id += 1
    return pd.DataFrame(records)

#主程序
if __name__ == '__main__':
    print("开始生成用户画像...")
    user_df = generate_users(cfg.USER_COUNT)
    print(f"用户画像生成完成，共 {len(user_df)} 条")
    print("开始生成贷款申请...")
    apply_df = generate_applications(user_df, cfg.APPLY_COUNT)
    print(f"贷款申请生成完成，共 {len(apply_df)} 条")
    # 打印通过率
    pass_rate = (apply_df['result'] == '通过').mean()
    print(f"审批通过率: {pass_rate:.2%}")

    print("开始生成还款记录...")
    repay_df = generate_repayments(apply_df, user_df)
    print(f"还款记录生成完成，共 {len(repay_df)} 条")
    # 计算整体逾期率（是否有逾期天数>0）
    if len(repay_df) > 0:
        bad_rate = (repay_df['overdue_days'] > 0).mean()
        print(f"整体逾期率: {bad_rate:.2%}")

    # 导出CSV
    user_df.to_csv(f'{cfg.OUTPUT_DIR}/user_profile.csv', index=False)
    apply_df.to_csv(f'{cfg.OUTPUT_DIR}/loan_apply.csv', index=False)
    repay_df.to_csv(f'{cfg.OUTPUT_DIR}/repayment.csv', index=False)
    print(f"数据文件已保存至 {cfg.OUTPUT_DIR}")