import pandas as pd
import matplotlib.pyplot as plt

# 设置中文字体，避免图表中文乱码（Windows）
plt.rcParams['font.sans-serif'] = ['SimHei']  # 或 ['Microsoft YaHei']
plt.rcParams['axes.unicode_minus'] = False

# 1. 读取小时转化率 CSV
hourly_df = pd.read_csv('hourly_conversion.csv')
print(hourly_df.head())  # 查看数据结构

# 2. 画折线图
plt.figure(figsize=(10, 6))
plt.plot(hourly_df['hour'], hourly_df['conversion_rate'], marker='o', linestyle='-', color='b')
plt.title('每小时浏览→购买转化率')
plt.xlabel('小时 (24h)')
plt.ylabel('转化率 (%)')
plt.grid(True, linestyle='--', alpha=0.6)
plt.xticks(range(0, 24))  # 显示0-23所有小时
plt.tight_layout()
max_row = hourly_df.loc[hourly_df['conversion_rate'].idxmax()]
plt.annotate(f'峰值 {max_row["conversion_rate"]}%',
             xy=(max_row['hour'], max_row['conversion_rate']),
             xytext=(max_row['hour']+1, max_row['conversion_rate']+2),
             arrowprops=dict(facecolor='red', shrink=0.05))

# 保存图片到当前目录
plt.savefig('hourly_conversion.png', dpi=150)
plt.savefig('hourly_conversion.png', dpi=150, bbox_inches='tight')
plt.show()  # 弹出窗口显示图表
# ========== 3. 行为分布饼图 ==========
behavior_df = pd.read_csv('behavior_stats.csv')
# 行为类型映射
behavior_map = {1: '浏览', 2: '收藏', 3: '加购', 4: '购买'}
behavior_df['behavior_name'] = behavior_df['behavior_type'].map(behavior_map)

plt.figure(figsize=(8, 8))
plt.pie(behavior_df['cnt'], labels=behavior_df['behavior_name'], autopct='%1.1f%%', startangle=90)
plt.title('用户行为分布')
plt.axis('equal')
plt.savefig('behavior_pie.png', dpi=150, bbox_inches='tight')
plt.show()

# ========== 4. 购买量 TOP 10 类目条形图 ==========
top_cat_df = pd.read_csv('top_categories.csv')
# 取前10（文件中已经是前10，但确保一下）
top10 = top_cat_df.head(10)

plt.figure(figsize=(12, 6))
plt.bar(top10['item_category'].astype(str), top10['buy_cnt'], color='skyblue')
plt.title('购买量 TOP 10 商品类目')
plt.xlabel('类目 ID')
plt.ylabel('购买次数')
plt.xticks(rotation=45)
plt.grid(axis='y', linestyle='--', alpha=0.7)
plt.tight_layout()
plt.savefig('top_categories.png', dpi=150, bbox_inches='tight')
plt.show()