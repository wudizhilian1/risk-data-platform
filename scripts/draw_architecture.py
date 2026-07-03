"""
生成项目技术架构图 (architecture.png) —— 中文正常显示版本
"""
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch
import matplotlib.font_manager as fm
import os

# ==================== 中文字体配置 ====================
# 尝试找到系统支持的中文字体
def get_chinese_font():
    """自动查找可用的中文字体"""
    chinese_fonts = ['SimHei', 'Microsoft YaHei', 'WenQuanYi Micro Hei',
                     'PingFang SC', 'Noto Sans CJK SC', 'DejaVu Sans']
    for font_name in chinese_fonts:
        for f in fm.fontManager.ttflist:
            if font_name.lower() in f.name.lower():
                return f.name
    # 如果都找不到，尝试用系统默认字体
    return fm.findfont(fm.FontProperties())

chinese_font = get_chinese_font()
print(f"使用字体: {chinese_font}")

plt.rcParams['font.sans-serif'] = [chinese_font, 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

fig, ax = plt.subplots(1, 1, figsize=(18, 12))
ax.set_xlim(0, 18)
ax.set_ylim(0, 12)
ax.axis('off')

# 颜色定义
COLORS = {
    'kafka': '#FF6B6B',
    'flink': '#4ECDC4',
    'spark': '#FFD93D',
    'hive': '#6C5CE7',
    'bi': '#A8E6CF',
    'model': '#FF8C94',
    'llm': '#B8A9C9',
    'storage': '#D4A5A5',
    'arrow': '#555555'
}

def add_box(ax, x, y, w, h, text, color, fontsize=11, bold=False):
    """绘制圆角矩形"""
    box = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.1",
                         facecolor=color, edgecolor='white', linewidth=2, alpha=0.9)
    ax.add_patch(box)
    weight = 'bold' if bold else 'normal'
    ax.text(x + w/2, y + h/2, text, ha='center', va='center',
            fontsize=fontsize, fontweight=weight,
            color='white' if color != '#FFD93D' else '#333')

def add_arrow(ax, x1, y1, x2, y2, style='->', lw=1.5):
    """绘制箭头"""
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle=style, color=COLORS['arrow'],
                                lw=lw, connectionstyle='arc3,rad=0'))

# ==================== 绘制架构图 ====================

# 数据源层
add_box(ax, 1, 9.5, 3.5, 1.5, 'Kafka\n(KRaft Mode)\napply_events / txn_events', COLORS['kafka'], bold=True)

# 实时处理层
add_box(ax, 6, 10, 3, 1.5, 'Flink CEP\n实时反欺诈\n(欺诈告警)', COLORS['flink'])
add_box(ax, 6, 8, 3, 1.5, 'Spark Streaming\n实时 ETL 入仓\n(写 Parquet)', COLORS['spark'])

# 离线数仓层
add_box(ax, 11, 9, 5.5, 2.5, 'Hive 离线数仓\nODS → DWD → DWS → ADS\n(批量指标计算)', COLORS['hive'])

# 存储层
add_box(ax, 1, 5, 3.5, 1.2, '存储\nHDFS / MySQL / Redis', COLORS['storage'])

# 可视化层
add_box(ax, 6, 5, 3, 1.2, 'FineBI 看板\n风控监控仪表盘', COLORS['bi'])

# 模型层
add_box(ax, 11, 5, 2.5, 1.2, '风控模型\n评分卡 + XGBoost\nAUC=0.68', COLORS['model'])

# LLM 层
add_box(ax, 14, 5, 2.5, 1.2, 'LLM 应用\n拒绝原因生成器', COLORS['llm'])

# 告警输出
add_box(ax, 6, 2.5, 3, 1.2, 'Kafka Alert\nfraud_alert', COLORS['kafka'])

# ==================== 绘制箭头 ====================
add_arrow(ax, 4.5, 10.25, 6, 10.75)   # Kafka -> Flink
add_arrow(ax, 4.5, 10.25, 6, 8.75)     # Kafka -> Spark
add_arrow(ax, 4.5, 10.25, 11, 10.25)   # Kafka -> Hive 离线
add_arrow(ax, 7.5, 10, 7.5, 3.7)       # Flink -> Alert
add_arrow(ax, 9, 8.75, 11, 10)         # Spark -> Hive
add_arrow(ax, 13.5, 9, 7.5, 6.2)       # Hive -> BI
add_arrow(ax, 14, 9, 12.25, 6.2)       # Hive -> Model
add_arrow(ax, 13.5, 9, 3.25, 6.2)      # Hive -> Storage
add_arrow(ax, 13.5, 5.6, 14, 5.6)      # Model -> LLM

# 图例
ax.text(1, 1, '© Risk Data Platform v2.0', fontsize=9, color='gray')

plt.tight_layout()
plt.savefig('images/architecture.png', dpi=200, bbox_inches='tight', facecolor='white')
plt.close()
print("架构图已保存至 images/architecture.png")