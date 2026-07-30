"""
生成项目技术架构图 V3.0 (architecture-v3.png)
新增：Apache Hudi 湖仓一体、LLM 智能治理、StarRocks 实时加速层
"""
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import matplotlib.font_manager as fm
import os

# ==================== 中文字体配置 ====================
def get_chinese_font():
    """自动查找可用的中文字体"""
    chinese_fonts = ['SimHei', 'Microsoft YaHei', 'WenQuanYi Micro Hei',
                     'PingFang SC', 'Noto Sans CJK SC', 'DejaVu Sans']
    for font_name in chinese_fonts:
        for f in fm.fontManager.ttflist:
            if font_name.lower() in f.name.lower():
                return f.name
    return fm.findfont(fm.FontProperties())

chinese_font = get_chinese_font()
print(f"使用字体: {chinese_font}")

plt.rcParams['font.sans-serif'] = [chinese_font, 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

fig, ax = plt.subplots(1, 1, figsize=(20, 14))
ax.set_xlim(0, 20)
ax.set_ylim(0, 14)
ax.axis('off')

# ==================== 颜色定义 ====================
COLORS = {
    'kafka': '#FF6B6B',
    'flink': '#4ECDC4',
    'spark': '#FFD93D',
    'hive': '#6C5CE7',
    'hudi': '#FF9F43',       # 新增：Hudi 橙色
    'starrocks': '#0ABDE3',  # 新增：StarRocks 蓝色
    'bi': '#A8E6CF',
    'model': '#FF8C94',
    'llm': '#B8A9C9',        # 新增：LLM 紫色
    'storage': '#D4A5A5',
    'arrow': '#555555'
}

def add_box(ax, x, y, w, h, text, color, fontsize=9, bold=False):
    """绘制圆角矩形"""
    box = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.1",
                         facecolor=color, edgecolor='white', linewidth=2, alpha=0.9)
    ax.add_patch(box)
    weight = 'bold' if bold else 'normal'
    text_color = 'white' if color not in ['#FFD93D', '#A8E6CF'] else '#333'
    ax.text(x + w/2, y + h/2, text, ha='center', va='center',
            fontsize=fontsize, fontweight=weight, color=text_color)

def add_arrow(ax, x1, y1, x2, y2, style='->', lw=1.5):
    """绘制箭头"""
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle=style, color=COLORS['arrow'],
                                lw=lw, connectionstyle='arc3,rad=0'))

# ==================== 绘制架构图 V3.0 ====================

# 第一层：数据源
add_box(ax, 1, 11.5, 3.5, 1.5, 'Kafka\n(KRaft Mode)\napply_events / txn_events', COLORS['kafka'], bold=True)

# 第二层：实时处理
add_box(ax, 6, 12, 3, 1.3, 'Flink CEP\n实时反欺诈\n(欺诈告警)', COLORS['flink'])
add_box(ax, 6, 10.2, 3, 1.3, 'Spark Streaming\n实时 ETL 入仓\n(写 Parquet)', COLORS['spark'])

# 第三层：湖仓一体
add_box(ax, 11, 12, 3, 1.3, 'Apache Hudi\n湖仓一体存储\nCOW / MOR', COLORS['hudi'], bold=True)
add_box(ax, 11, 10.2, 3, 1.3, 'Hive 离线数仓\nODS→DWD→DWS→ADS\n(批量指标计算)', COLORS['hive'])

# 第四层：OLAP 加速层（新增）
add_box(ax, 15.5, 10.2, 3.5, 1.3, 'StarRocks\n实时加速层\n(物化视图预聚合)', COLORS['starrocks'], bold=True)

# 第五层：存储
add_box(ax, 1, 7, 3.5, 1.2, '存储\nHDFS / MySQL / Redis', COLORS['storage'])

# 第六层：应用层
add_box(ax, 6, 7, 3, 1.2, 'FineBI 看板\n风控监控仪表盘', COLORS['bi'])
add_box(ax, 11, 7, 2.5, 1.2, '风控模型\n评分卡 + XGBoost\nAUC=0.68', COLORS['model'])
add_box(ax, 14.5, 7, 2.5, 1.2, 'LLM 智能治理\nETL 生成 + 质量扫描', COLORS['llm'], bold=True)

# 第七层：告警输出
add_box(ax, 6, 4.5, 3, 1.2, 'Kafka Alert\nfraud_alert', COLORS['kafka'])

# ==================== 绘制数据流箭头 ====================
# Kafka → Flink
add_arrow(ax, 4.5, 12.25, 6, 12.65)
# Kafka → Spark
add_arrow(ax, 4.5, 12.25, 6, 10.85)
# Kafka → Hudi
add_arrow(ax, 4.5, 12.25, 11, 12.65)

# Spark → Hudi
add_arrow(ax, 9, 10.85, 11, 12)

# Hudi ↔ Hive（双向同步）
add_arrow(ax, 12.5, 12, 12.5, 11.5)

# Hive → StarRocks
add_arrow(ax, 14, 10.85, 15.5, 10.85)

# StarRocks → FineBI
add_arrow(ax, 17.25, 10.2, 7.5, 8.2)

# Hive → FineBI
add_arrow(ax, 12.5, 10.2, 7.5, 8.2)

# Hive → 风控模型
add_arrow(ax, 12.5, 10.2, 12.25, 8.2)

# 风控模型 → LLM
add_arrow(ax, 13.5, 7.6, 14.5, 7.6)

# Hive → 存储
add_arrow(ax, 12.5, 10.2, 3.25, 8.2)

# Flink → Alert
add_arrow(ax, 7.5, 12, 7.5, 5.7)

# ==================== 新增模块标注 ====================
ax.text(1, 3.5, '🆕 V3.0 新增：Hudi 湖仓一体 | LLM 智能治理 | StarRocks 实时加速层',
        fontsize=10, color='#FF6B6B', fontweight='bold')

# 图例
ax.text(1, 2.5, '© Risk Data Platform v3.0', fontsize=9, color='gray')

plt.tight_layout()
output_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'images', 'architecture-v3.png')
os.makedirs(os.path.dirname(output_path), exist_ok=True)
plt.savefig(output_path, dpi=200, bbox_inches='tight', facecolor='white')
plt.close()
print(f"架构图已保存至 {output_path}")